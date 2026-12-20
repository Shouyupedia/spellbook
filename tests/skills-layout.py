#!/usr/bin/env python3
"""Checks the layout rules of AGENTS.md on every skill in skills/.

For each skill: the directory name equals `name`, the description fits the
1024-character limit, SKILL.md fits its size limit, marketplace.json and the
table in README.md list it, and every relative link in its Markdown files
resolves. The three settings of an
explicit-invocation skill agree, and README.md names it in its
explicit-invocation section. A section cited by its quoted heading exists, in
these forms:

  "<heading>" in `SKILL.md`          the skill's own SKILL.md
  "<heading>" in `<skill>`           that skill's SKILL.md
  "<heading>" in [text](file.md)     the linked file
  <skill>'s "<heading>"              that skill's SKILL.md
  `"<heading>"` inside a SKILL.md    the same file

A bold label that opens a list item and ends with a period or a colon, such as
`- **Worktree fingerprint.**`, counts as a heading. No document cites a section
by its number.

Usage: python3 tests/skills-layout.py
Prints one ok or FAIL line per check, and exits 1 if any check failed.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
# The README.md section that names the explicit-invocation skills.
EXPLICIT_SECTION = "### 显式调用"
# After a conversation compaction, Claude Code keeps only the first 5,000 tokens
# of an invoked skill. 16,000 bytes is about 5,000 tokens at 3.2 bytes per token,
# a low estimate for English prose with code.
SKILL_MD_LIMIT = 16000

failed = False


def check(name, actual, expected):
    global failed
    if actual == expected:
        print(f"ok   {name}")
    else:
        print(f"FAIL {name}: expected [{expected}], got [{actual}]")
        failed = True


def frontmatter(text):
    """Return the top-level `key: value` pairs of a SKILL.md's frontmatter."""
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    fields = {}
    for line in (match.group(1) if match else "").splitlines():
        key, sep, value = line.partition(":")
        if sep and not key.startswith(" "):
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] == '"':
                value = value[1:-1]
            fields[key] = value
    return fields


def prose(text):
    """Return text without fenced code blocks, whose links and quotes are examples."""
    return re.sub(r"^ *```.*?^ *```", "", text, flags=re.S | re.M)


def headings(path):
    """Return the headings of a Markdown file and the bold labels, ending in . or :, that open its list items."""
    text = prose(path.read_text(encoding="utf-8"))
    found = {m.group(1).strip() for m in re.finditer(r"^#+ +(.+)$", text, re.M)}
    found |= {m.group(1) for m in re.finditer(r"^ *(?:[-*]|\d+\.) +\*\*([^*]+)[.:]\*\*", text, re.M)}
    return found


def broken_links(md):
    """Return the relative link targets in a Markdown file that do not exist, and the count checked."""
    text = re.sub(r"`[^`\n]*`", "", prose(md.read_text(encoding="utf-8")))
    broken, count = [], 0
    for match in re.finditer(r"\]\(([^)\s]+)[^)]*\)", text):
        target = match.group(1).split("#")[0]
        if not target or "://" in target or target.startswith("mailto:"):
            continue
        count += 1
        if not (md.parent / target).exists():
            broken.append(f"{md.relative_to(ROOT)}->{target}")
    return broken, count


def cited_sections(md, skill, names):
    """Yield (heading, file that must hold it) for each section a Markdown file cites."""
    text = prose(md.read_text(encoding="utf-8"))
    for match in re.finditer(r'"([^"\n]+)"`? in `([^`\n]+)`', text):
        where = match.group(2)
        if where == "SKILL.md":
            yield match.group(1), skill / "SKILL.md"
        elif where in names:
            yield match.group(1), SKILLS / where / "SKILL.md"
    for match in re.finditer(r'"([^"\n]+)"`? in \[[^\]]*\]\(([^)#\s]+\.md)[^)]*\)', text):
        yield match.group(1), md.parent / match.group(2)
    for match in re.finditer(r"([a-z0-9-]+)'s \"([^\"\n]+)\"", text):
        if match.group(1) in names:
            yield match.group(2), SKILLS / match.group(1) / "SKILL.md"
    if md.name == "SKILL.md":
        for match in re.finditer(r'`"([^"`\n]+)"`', text):
            yield match.group(1), md


def main():
    skills = sorted(p.parent for p in SKILLS.glob("*/SKILL.md"))
    names = {skill.name for skill in skills}
    check("skills found", bool(skills), True)

    marketplace = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    listed = sorted(Path(entry).name for plugin in marketplace["plugins"] for entry in plugin["skills"])
    check("marketplace.json lists exactly the skills in skills/", listed, sorted(names))

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = re.search(rf"^{re.escape(EXPLICIT_SECTION)}\n(.*?)(?=^#{{1,3}} |\Z)", readme, re.S | re.M)
    explicit_readme = section.group(1) if section else ""
    check(f"README.md has the section {EXPLICIT_SECTION}", bool(section), True)

    links = citations = 0
    for skill in skills:
        name = skill.name
        fields = frontmatter((skill / "SKILL.md").read_text(encoding="utf-8"))
        description = fields.get("description", "")
        check(f"{name}: name equals the directory name", fields.get("name"), name)
        check(f"{name}: description holds 1 to 1024 characters", 1 <= len(description) <= 1024, True)
        size = len((skill / "SKILL.md").read_bytes())
        check(f"{name}: SKILL.md holds at most {SKILL_MD_LIMIT} bytes", size if size > SKILL_MD_LIMIT else "fits", "fits")
        check(f"{name}: README.md lists the skill", f"(skills/{name}/SKILL.md)" in readme, True)

        policy = skill / "agents" / "openai.yaml"
        explicit = {
            "disable-model-invocation: true": fields.get("disable-model-invocation") == "true",
            "description starts with Explicit invocation only": description.startswith("Explicit invocation only"),
            "agents/openai.yaml disables implicit invocation":
                policy.is_file() and "allow_implicit_invocation: false" in policy.read_text(encoding="utf-8"),
            "named in README.md's explicit-invocation section": f"`{name}`" in explicit_readme,
        }
        agree = len(set(explicit.values())) == 1
        check(f"{name}: explicit-invocation settings agree",
              "agree" if agree else ", ".join(f"{k}={v}" for k, v in explicit.items()), "agree")

        broken, missing = [], []
        for md in sorted(skill.rglob("*.md")):
            found, count = broken_links(md)
            broken += found
            links += count
            for heading, target in cited_sections(md, skill, names):
                citations += 1
                if not target.is_file() or heading not in headings(target):
                    missing.append(f'{md.relative_to(ROOT)}: "{heading}" in {target.relative_to(ROOT)}')
        check(f"{name}: relative links resolve", broken, [])
        check(f"{name}: cited sections exist", missing, [])

    # Guards against patterns that match nothing.
    check("link check found links", links > 0, True)
    check("section check found citations", citations > 0, True)

    # docs/archive/ holds old notes that are no longer updated.
    numbered = []
    for base in (SKILLS, ROOT / "science-coding", ROOT / "docs", ROOT / "README.md"):
        for md in ([base] if base.is_file() else sorted(base.rglob("*.md"))):
            if "archive" in md.parts:
                continue
            for number, line in enumerate(md.read_text(encoding="utf-8").splitlines(), 1):
                if re.search(r"§ ?[0-9]+|[Ss]ection [0-9]+", line):
                    numbered.append(f"{md.relative_to(ROOT)}:{number}")
    check("no section cited by its number", numbered, [])
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
