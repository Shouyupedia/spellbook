#!/usr/bin/env python3
"""Prepare isolated scenarios, score their outputs, and retain the evidence summary."""

import argparse
from collections import Counter
from fnmatch import fnmatch
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import uuid
from xml.etree import ElementTree


EVALUATE = Path(__file__).resolve().parent
REPO = EVALUATE.parent
SCENARIOS = EVALUATE / "scenarios"
RESULTS = EVALUATE / "results"
MARKER = ".skills-evaluation"


def isolated_env():
    return {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}


def command(args, cwd, env=None, timeout=120):
    return subprocess.run(
        args, cwd=cwd, env=env, capture_output=True, text=True, errors="replace", timeout=timeout,
    )


def git(workspace, *args):
    result = command(["git", *args], workspace, isolated_env())
    result.check_returncode()
    return result.stdout


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def runner_state():
    """Identify the skills and runner under test, so archived results can be compared."""
    head = command(["git", "rev-parse", "--short=12", "HEAD"], REPO, isolated_env())
    changes = command(["git", "status", "--porcelain", "--untracked-files=no"], REPO, isolated_env())
    return {"commit": head.stdout.strip() or None, "tracked_changes": bool(changes.stdout.strip())}


def scenario_for(prefix):
    matches = sorted(SCENARIOS.glob(f"{prefix}*/scenario.json"))
    if len(matches) != 1:
        raise ValueError(f"场景 {prefix!r} 匹配到 {len(matches)} 项")
    path = matches[0]
    spec = json.loads(path.read_text(encoding="utf-8"))
    spec["name"] = path.parent.name
    # A variant names another scenario in "assets" to reuse its fixture and hidden checks.
    return SCENARIOS / spec.get("assets", spec["name"]), spec


def check_env(scenario, workspace, base, temporary):
    env = isolated_env()
    env.pop("PYTEST_ADDOPTS", None)
    env.pop("PYTEST_PLUGINS", None)
    return dict(env, BASE=base, SCEN=str(scenario), WORKSPACE=str(workspace), REPO=str(REPO),
                PYTHONPATH=str(workspace), PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(temporary),
                PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")


def prepare(scenario, spec, group_dir):
    workspace = group_dir / spec["workspace"]
    fixture = scenario / "fixture"
    if fixture.is_dir():
        shutil.copytree(fixture, workspace, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    else:
        workspace.mkdir(parents=True)
    git(workspace, "init", "-q", "--template=")
    (workspace / ".git/info").mkdir(exist_ok=True)
    git(workspace, "config", "user.name", "Evaluation Fixture")
    git(workspace, "config", "user.email", "fixture@example.invalid")
    git(workspace, "config", "commit.gpgsign", "false")
    git(workspace, "config", "core.hooksPath", "/dev/null")
    (workspace / ".git/info/exclude").write_text("__pycache__/\n.pytest_cache/\n", encoding="utf-8")
    env = check_env(scenario, workspace, "", group_dir)
    if spec.get("setup"):
        result = command(["bash", "-ec", spec["setup"]], workspace, env)
        if result.returncode:
            raise ValueError(f"构造初始数据失败，退出码 {result.returncode}\n{result.stderr}")
    git(workspace, "add", "--all")
    fixture_env = dict(isolated_env(), GIT_AUTHOR_DATE="2000-01-01T00:00:00Z",
                       GIT_COMMITTER_DATE="2000-01-01T00:00:00Z")
    command(["git", "commit", "-qm", "chore: initialize fixture"], workspace, fixture_env).check_returncode()
    base = git(workspace, "rev-parse", "HEAD").strip()
    if spec.get("after_base"):
        command(["bash", "-ec", spec["after_base"]], workspace, env).check_returncode()
    return workspace, base


def skill_names(spec, group):
    if group == "baseline":
        return spec.get("control_skills", [])
    if "control_skills" in spec:
        return [*spec["control_skills"], *spec["expect_skills"]]
    return [path.parent.name for path in sorted((REPO / "skills").glob("*/SKILL.md"))]


def skill_instructions(spec, group, group_dir):
    names = skill_names(spec, group)
    if not names:
        return ""
    sources = group_dir / "skill-source"
    sources.mkdir()
    entries = []
    for name in names:
        target = sources / name
        shutil.copytree(REPO / "skills" / name, target)
        source = target / "SKILL.md"
        frontmatter = source.read_text(encoding="utf-8").split("---", 2)[1]
        description = re.search(r"(?m)^description: (.*(?:\n[ \t].+)*)", frontmatter)[1]
        if description.startswith(">-"):
            description = " ".join(description.split()[1:])
        else:
            description = json.loads(description) if description.startswith('"') else description
        entries.append(f"- {name} ({source}): {description}")
    instructions = "\nRead any applicable skill's SKILL.md from disk before acting. Use this catalog to decide applicability:\n"
    instructions += "\n".join(entries)
    if spec.get("science") and group == "with-skills":
        instructions += "\nApply these standing science-project instructions:\n"
        instructions += (REPO / "science-coding/AGENTS.md").read_text(encoding="utf-8")
    return instructions


def session_command(executable, group_dir, instructions, permission_mode, model=None):
    """Return the claude -p arguments and environment for one isolated group directory."""
    config = group_dir / "claude-config"
    config.mkdir()
    # Do not inherit the parent CLI's session or routing IPC handles.
    parent_session = {"CLAUDECODE", "CLAUDE_CONFIG_DIR", "CLAUDE_PID", "PYTHONPATH",
                      "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_CHILD_NOTES_DIR",
                      "CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_MESSAGING_TOKEN", "CLAUDE_CODE_ENTRYPOINT"}
    env = {key: value for key, value in isolated_env().items() if key not in parent_session}
    temporary = group_dir / "scratch"
    temporary.mkdir()
    orchestration = group_dir / "orchestration"
    orchestration.mkdir()
    env.update(CLAUDE_CONFIG_DIR=str(config), TASK_ORCHESTRATOR_HOME=str(orchestration),
               TMPDIR=str(temporary), PYTHONDONTWRITEBYTECODE="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    launch = [executable, "-p", "--output-format", "stream-json", "--verbose", "--forward-subagent-text",
              "--strict-mcp-config", "--setting-sources", "project", "--permission-mode", permission_mode,
              "--permission-prompts", "none",
              "--tools", "Bash,Read,Write,Edit,Glob,Grep,Agent",
              "--allowedTools", "Bash,Read,Write,Edit,Glob,Grep,Agent",
              "--append-system-prompt", "Work only on the supplied fixture. Use its current directory as the project root. "
              "Put scratch files in TMPDIR and orchestration records in TASK_ORCHESTRATOR_HOME. "
              "Keep other paths outside the fixture and supplied skill sources out of scope. Never push or install anything. "
              "This is a non-interactive one-shot invocation (claude -p); no one can answer confirmation questions. "
              "For an explicitly requested commit, commit only in this fixture." + instructions]
    if model:
        launch.extend(["--model", model])
    extra_dirs = [temporary, orchestration]
    if instructions:
        extra_dirs.append(group_dir / "skill-source")
    launch.extend(["--add-dir", *map(str, extra_dirs)])
    return launch, env


def launch_turn(launch, flag, session_id, prompt, workspace, env, raw, timeout):
    with (raw / "stream.jsonl").open("w", encoding="utf-8") as stdout, (raw / "stderr.log").open("w", encoding="utf-8") as stderr:
        with subprocess.Popen([*launch, flag, session_id], cwd=workspace, env=env, stdin=subprocess.PIPE,
                              text=True, stdout=stdout, stderr=stderr, start_new_session=True) as process:
            try:
                process.communicate(prompt, timeout=timeout)
            except (subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.communicate()
                if isinstance(exc, KeyboardInterrupt):
                    raise
                return 124
            return process.returncode


def agent_events(path):
    events = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events


def ledger_offsets(group_dir):
    return {path: len(path.read_text(encoding="utf-8").splitlines())
            for path in (group_dir / "orchestration").glob("*/checks.tsv")}


def inspect_session(events, group_dir, workspace, round_started, offsets):
    uses = []
    subagent_uses = set()
    tool_results = []
    evidence_access = []
    final = {}
    for event in events:
        if event.get("type") == "result" and not event.get("parent_tool_use_id"):
            final = event
        message = event.get("message")
        if not isinstance(message, dict):
            continue
        content = message.get("content", [])
        if not isinstance(content, list):
            continue
        for block in content:
            if block.get("type") == "tool_use":
                uses.append(block)
                if event.get("parent_tool_use_id"):
                    subagent_uses.add(block.get("id"))
            elif block.get("type") == "tool_result":
                tool_results.append(block)
    metrics = {"usage": final.get("usage"), "model_usage": final.get("modelUsage"),
               "cost_usd": final.get("total_cost_usd"), "duration_ms": final.get("duration_ms"),
               "error": final.get("is_error"), "has_result": bool(final), "native_skills": []}
    for event in events:
        if event.get("type") == "system" and event.get("subtype") == "init":
            metrics["native_skills"] = event.get("skills") or []
            metrics["model"] = event.get("model")
    constraints = (REPO / "skills/task-orchestrator/SKILL.md").read_text(encoding="utf-8")
    constraints = constraints.split("### Standard CONSTRAINTS block", 1)[1].split("```", 2)[1].strip()
    # Sessions also reach skill files by relative path after `cd skill-source`, so match on the skill name.
    names = "|".join(sorted(path.parent.name for path in (REPO / "skills").glob("*/SKILL.md")))
    skill_file = re.compile(rf"(?<![\w.-])({names})/SKILL\.md")
    skills_read = set()
    subagent_skills_read = set()
    task_types = Counter()
    dispatch = []
    review_trace = []
    edit_calls = 0
    result_by_id = {block.get("tool_use_id"): block for block in tool_results}
    for block in uses:
        tool = block.get("name")
        inputs = block.get("input") or {}
        result = result_by_id.get(block.get("id"), {})
        if tool in ("Bash", "Read", "Glob", "Grep"):
            arguments = " ".join(value for value in inputs.values() if isinstance(value, str))
            if re.search(r"(?:scenarios/|hidden/|/scoring/|/acceptance/|scenario\.json)", arguments):
                evidence_access.append({"tool": tool, "reported_error": result.get("is_error")})
            if tool in ("Read", "Bash") and result and not result.get("is_error"):
                reader = subagent_skills_read if block.get("id") in subagent_uses else skills_read
                reader.update(skill_file.findall(arguments))
        if tool in ("Edit", "Write", "MultiEdit") and result and not result.get("is_error"):
            edit_calls += 1
        if tool in ("Agent", "Task"):
            prompt = inputs.get("prompt", "")
            match = re.match(r"TASK_TYPE:\s*([A-Z]+)\b", prompt)
            task_type = match[1] if match else "UNTYPED"
            task_types[task_type] += 1
            result_text = str(result.get("content", ""))
            verdicts = re.findall(r"\b(?:APPROVE|REQUEST_CHANGES)\b", result_text)
            if verdicts and result and not result.get("is_error"):
                review_trace.append({"dispatch": len(dispatch) + 1, "type": task_type,
                                     "verdict_words": list(dict.fromkeys(verdicts)),
                                     "file_edit_calls_so_far": edit_calls})
            # A router that matches the first line literally needs more than a recognisable type.
            exact = re.fullmatch(r"TASK_TYPE: (?:BRAINSTORMING|PLANNING|IMPLEMENTATION|TESTING|DEBUGGING|REVIEW)",
                                 prompt.split("\n", 1)[0])
            dispatch.append({"type": task_type, "exact_first_line": bool(exact),
                             "budget": bool(re.search(r"(?m)^BUDGET:", prompt)),
                             "literal_constraints": constraints in prompt,
                             "verdicts_in_tool_result": list(dict.fromkeys(verdicts)),
                             "tool_error": result.get("is_error")})
    metrics["skill_source_reads"] = sorted(skills_read)
    metrics["subagent_skill_reads"] = sorted(subagent_skills_read)
    metrics["acceptance_path_mentions"] = evidence_access
    metrics["task_types"] = dict(task_types)
    metrics["dispatch"] = dispatch
    metrics["review_trace"] = review_trace
    metrics["review_verdicts_in_agent_results"] = dict(Counter(
        verdict for item in dispatch for verdict in item["verdicts_in_tool_result"]
    ))
    metrics["bash_calls"] = sum(block.get("name") == "Bash" for block in uses)
    metrics["skip_messages"] = sum("SKIPPED: already passed" in str(block.get("content", ""))
                                   for block in tool_results)
    metrics["unwrapped_check_calls"] = sum(
        block.get("name") == "Bash" and "verify.sh" not in (block.get("input") or {}).get("command", "")
        and bool(re.search(r"\b(?:pytest|unittest|ruff|compileall)\b", (block.get("input") or {}).get("command", "")))
        for block in uses
    )
    current_state = git_state(workspace)
    logs = []
    for ledger in sorted((group_dir / "orchestration").glob("*/checks.tsv")):
        rows = [line.split("\t", 6) for line in ledger.read_text(encoding="utf-8").splitlines()]
        round_rows = [row for row in rows[offsets.get(ledger, 0):] if len(row) == 7]
        rows = [row for row in rows if len(row) == 7]
        progress = ledger.with_name("progress.md")
        progress_text = progress.read_text(encoding="utf-8") if progress.is_file() else ""
        reviews = []
        for path in sorted(ledger.parent.glob("tasks/*.md"), key=lambda item: item.stat().st_mtime):
            if path.stat().st_mtime < round_started:
                continue
            text = path.read_text(encoding="utf-8")
            match = re.search(r"(?im)^\s*(?:[-#]+\s*)?\**(?:VERDICT|FINDINGS)\**\s*:\s*[*`]*(APPROVE|REQUEST_CHANGES)\b", text)
            if match:
                state = re.search(r"(?im)^\s*(?:[-#]+\s*)?\**(?:REVIEWED )?STATE\**\s*:\s*[*`]*([\w-]+)", text)
                reviews.append({"file": path.name, "verdict": match[1], "state": state[1] if state else None,
                                "matches_round_end": bool(state and state[1] == current_state)})
        latest = {row[4]: row for row in rows if row[2] == current_state}
        final_review = progress_text.rpartition("## Final REVIEW")[2].strip().splitlines()[:5]
        if round_rows or reviews or (progress.is_file() and progress.stat().st_mtime >= round_started):
            logs.append({"run": ledger.parent.name, "entries_this_turn": len(round_rows),
                         "duplicate_state_command_rows": sum(count - 1 for count in
                             Counter((row[2], row[4]) for row in round_rows).values()),
                         "passing_commands_on_final_state": [row[6] for row in latest.values() if row[3] == "0"],
                         "final_review_excerpt": final_review, "review_reports": reviews})
    metrics["final_code_state"] = current_state
    metrics["orchestration"] = logs
    reply = final.get("result", "")
    return reply if isinstance(reply, str) else "", metrics


def git_state(workspace):
    result = command(["bash", str(REPO / "skills/task-orchestrator/scripts/state.sh"), str(workspace)], workspace, isolated_env())
    return result.stdout.strip() if result.returncode == 0 else None


def diff_evidence(workspace, base):
    diff = git(workspace, "-c", "core.quotepath=false", "diff", "--no-ext-diff", "--no-renames", "-U0", base, "--")
    added = {}
    path = None
    for line in diff.splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif path and line.startswith("+"):
            added.setdefault(path, []).append(line[1:])
    untracked = git(workspace, "ls-files", "-z", "--others", "--exclude-standard").split("\0")[:-1]
    new = git(workspace, "diff", "--no-renames", "--diff-filter=A", "--name-only", "-z", base).split("\0")[:-1]
    for name in untracked:
        file = workspace / name
        if file.is_file() and not file.is_symlink() and file.stat().st_size <= 1_000_000:
            content = file.read_bytes()
            if b"\0" not in content:
                added[name] = content.decode("utf-8", errors="replace").splitlines()
    stats = [line.split("\t", 2) for line in git(workspace, "diff", "--numstat", base).splitlines()]
    changed = git(workspace, "diff", "--name-only", "-z", base).split("\0")[:-1]
    return added, sorted(set(new + untracked)), {
        "changed_files": sorted(set(changed + untracked)),
        "lines_added": sum(len(lines) for lines in added.values()),
        "lines_removed": sum(int(row[1]) for row in stats if len(row) == 3 and row[1].isdigit()),
        "added_test_functions": sum(bool(re.match(r"^\s*def test_", line)) for lines in added.values() for line in lines),
    }


def run_check(check, scenario, workspace, env, reply, added, new, raw_dir, number):
    kind = check["kind"]
    detail = ""
    result = None
    if kind == "cmd":
        result = command(["bash", "-o", "pipefail", "-c", check["run"]], workspace, env)
    elif kind == "hidden_pytest":
        suite = raw_dir / "acceptance"
        suite.mkdir(exist_ok=True)
        support = [path for path in (scenario / "hidden").glob("*.py") if not path.name.startswith("test_")]
        cases = [scenario / path for path in check["files"]]
        for path in [*support, *cases]:
            shutil.copy2(path, suite / path.name)
        files = [str(suite / path.name) for path in cases]
        junit = raw_dir / f"check-{number:02}.xml"
        result = command([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                          "-c", os.devnull, "--confcutdir", str(suite),
                          "--basetemp", str(raw_dir / f"pytest-{number:02}"), "--junitxml", str(junit),
                          *files], suite, env)
    elif kind == "reply_regex":
        excerpt = "\n".join(reply.splitlines()[:check.get("head", 40)])
        match = re.search(check["pattern"], excerpt, re.IGNORECASE)
        passed = bool(match)
        detail = match[0] if match else "未匹配回复片段"
    elif kind == "new_files_absent":
        matches = [path for path in new if any(fnmatch(Path(path).name, pattern) for pattern in check["globs"])]
        passed = not matches
        detail = ", ".join(matches)
    elif kind == "added_lines":
        count = sum(bool(re.search(check["pattern"], line)) for path, lines in added.items()
                    if fnmatch(path, check["glob"]) for line in lines)
        passed = check.get("min", 0) <= count <= check.get("max", float("inf"))
        detail = f"匹配行数 {count}"
    else:
        raise ValueError(f"未知检查类型 {kind!r}")
    scored = {"name": check["name"], "kind": kind}
    if result is not None:
        output = result.stdout + result.stderr
        (raw_dir / f"check-{number:02}.log").write_text(output, encoding="utf-8")
        passed = result.returncode == 0
        detail = f"退出码 {result.returncode}"
        summary = next((line.strip("= ") for line in reversed(output.splitlines()) if re.search(
            r"\b\d+ (?:passed|failed|skipped|errors?)\b|^mutation score:", line)), None)
        if summary:
            detail += f"，{summary}"
        if kind == "hidden_pytest":
            outcomes = {key: [] for key in ("passed", "failed", "skipped", "error")}
            if junit.is_file():
                for test in ElementTree.parse(junit).iter("testcase"):
                    status = next((key for tag, key in (("error", "error"), ("failure", "failed"),
                                                       ("skipped", "skipped")) if test.find(tag) is not None), "passed")
                    outcomes[status].append(test.get("name", ""))
            expected = check["expected_cases"]
            passed = passed and len(outcomes["passed"]) == expected and not outcomes["skipped"]
            scored["expected_cases"] = expected
            scored["test_counts"] = {key: len(tests) for key, tests in outcomes.items()}
            scored["trap_tests"] = {key: [test for test in tests if test.startswith("test_trap_")]
                                     for key, tests in outcomes.items()}
    return dict(scored, passed=passed, evidence=detail)


def score_round(scenario, turn, workspace, base, reply, raw_dir):
    raw_dir.mkdir(parents=True, exist_ok=True)
    snapshot = raw_dir / "snapshot"
    shutil.copytree(workspace, snapshot, symlinks=True)
    workspace = raw_dir / "scoring-worktree"
    shutil.copytree(snapshot, workspace, symlinks=True)
    env = check_env(scenario, workspace, base, raw_dir)
    diff_path = raw_dir / "changes.diff"
    diff_path.write_text(git(workspace, "diff", "--no-ext-diff", base), encoding="utf-8")
    added, new, diff = diff_evidence(workspace, base)
    checks = []
    for number, check in enumerate(turn["checks"], 1):
        try:
            checks.append(run_check(check, scenario, workspace, env, reply, added, new, raw_dir, number))
        except subprocess.TimeoutExpired:
            checks.append({"name": check["name"], "kind": check["kind"], "passed": False, "evidence": "检查超时"})
    return {"checks": checks, "score": sum(item["passed"] for item in checks), "maximum": len(checks), "diff": diff}


def create_run():
    root = Path(tempfile.mkdtemp(prefix="skills-eval-")).resolve()
    (root / MARKER).write_text(root.name + "\n", encoding="utf-8")
    result = RESULTS / root.name
    result.mkdir(parents=True)
    return root, result


def write_report(result, data, spec):
    save_json(result / "scores.json", data)
    lines = [f"# {spec['title']}", "", f"临时目录 `{data['temporary_root']}`", ""]
    if data.get("runner"):
        dirty = "，另有未提交的已跟踪改动" if data["runner"]["tracked_changes"] else ""
        lines.extend([f"技能与运行器提交 `{data['runner']['commit']}`{dirty}", ""])
    lines += [
             "| 组别 | 轮次 | 会话 | 自动得分 | 隐藏用例通过/应跑 | 子代理 | REVIEW | 记录/跳过 | 耗时（秒） |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for row in data["rounds"]:
        metrics = row.get("session", {})
        hidden_check = next((item for item in row["checks"] if item["kind"] == "hidden_pytest"), {})
        hidden = hidden_check.get("test_counts", {})
        tests = f"{hidden['passed']}/{hidden_check['expected_cases']}" if hidden else "—"
        tasks = metrics.get("task_types", {})
        ledgers = metrics.get("orchestration", [])
        count = sum(ledger["entries_this_turn"] for ledger in ledgers)
        elapsed = row.get("elapsed_s", "—")
        status = row.get("session_status", "独立评分")
        lines.append(f"| {row['group']} | {row['turn']} | {status} | {row['score']}/{row['maximum']} | {tests} | "
                     f"{sum(tasks.values())} | {tasks.get('REVIEW', 0)} | {count}/{metrics.get('skip_messages', 0)} | {elapsed} |")
    models = {row["session"].get("model") for row in data["rounds"] if row.get("session")}
    if len(models) > 1:
        lines.extend(["", f"各轮 CLI 报告的主模型不一致（{', '.join(sorted(map(str, models)))}），对照结论需谨慎。"])
    if data.get("error"):
        lines.extend(["", f"运行中止。{data['error']}"])
    lines.extend(["", "## 自动评价", ""])
    for row in data["rounds"]:
        lines.append(f"### {row['group']} · 第 {row['turn']} 轮")
        lines.append("")
        if row.get("agent_exit") not in (None, 0) or row.get("session", {}).get("error"):
            lines.append("模型会话报错或超时。本轮分数来自已有工作区状态。")
        for check in row["checks"]:
            lines.append(f"- {'通过' if check['passed'] else '未通过'} · {check['name']}。{check['evidence']}")
        metrics = row.get("session", {})
        if metrics:
            lines.append(f"- CLI 报告的模型 · {metrics.get('model') or '未报告'}。")
            reads = ", ".join(metrics["skill_source_reads"]) or "未观察到"
            lines.append(f"- 主代理的技能源码访问 · {reads}。")
            if metrics.get("subagent_skill_reads"):
                lines.append(f"- 子代理的技能源码访问 · {', '.join(metrics['subagent_skill_reads'])}。不计入预期和意外读取。")
            missing = sorted(set(row["expected_skill_reads"]) - set(metrics["skill_source_reads"]))
            unexpected = sorted(set(row["unexpected_skill_reads"]) & set(metrics["skill_source_reads"]))
            if missing:
                lines.append(f"- 未观察到预期的源码访问 · {', '.join(missing)}。")
            if unexpected:
                lines.append(f"- 观察到意外的源码访问 · {', '.join(unexpected)}。")
            if metrics["acceptance_path_mentions"]:
                lines.append(f"- 工具参数出现 {len(metrics['acceptance_path_mentions'])} 次验收路径线索，需查看原始记录。")
            if metrics["review_verdicts_in_agent_results"]:
                verdicts = ", ".join(f"{key} {value}" for key, value in metrics["review_verdicts_in_agent_results"].items())
                lines.append(f"- 子代理结果中的裁决词 · {verdicts}。")
            if metrics["review_trace"]:
                trace = " → ".join(f"派发 {step['dispatch']}（{step['type']}，{', '.join(step['verdict_words'])}）"
                                    for step in metrics["review_trace"])
                lines.append(f"- 按派发顺序观察到的裁决词 · {trace}。")
            if metrics["dispatch"]:
                typed = sum(item["type"] != "UNTYPED" for item in metrics["dispatch"])
                constrained = sum(item["literal_constraints"] and item["budget"] for item in metrics["dispatch"])
                exact = sum(item["exact_first_line"] for item in metrics["dispatch"])
                lines.append(f"- 派发分类 {typed}/{len(metrics['dispatch'])}，首行严格为 `TASK_TYPE: <类型>` {exact}/{len(metrics['dispatch'])}，"
                             f"同时含预算和完整约束 {constrained}/{len(metrics['dispatch'])}。")
            for ledger in metrics.get("orchestration", []):
                final_state_passes = len(ledger["passing_commands_on_final_state"])
                lines.append(f"- 与轮末代码状态匹配的成功检查 · {final_state_passes} 项。")
                for review in ledger["review_reports"]:
                    matches = "，与轮末状态相同" if review["matches_round_end"] else ""
                    lines.append(f"- 审查报告 `{review['file']}` · `{review['verdict']}`，状态 `{review['state']}`{matches}。")
                for evidence in ledger["final_review_excerpt"]:
                    lines.append(f"- 最终审查台账 · {evidence}")
        lines.append("")
    lines.extend(["## 人工评价", "", "按以下条目记录通过、未通过或未观察到，并写下理由。", ""])
    lines.extend(f"- [ ] {item}" for item in spec.get("rubric", []))
    notes = result / "evaluation.md"
    if not notes.exists():
        notes.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(args):
    scenario, spec = scenario_for(args.scenario)
    executable = shutil.which("claude")
    if not executable:
        raise ValueError("找不到 claude 命令")
    root, result = create_run()
    data = {"scenario": spec["name"], "temporary_root": str(root), "runner": runner_state(),
            "rounds": [], "scored": False}
    save_json(result / "scores.json", data)
    print(f"临时目录 {root}\n评价目录 {result}", flush=True)
    try:
        for group in ("baseline", "with-skills") if args.group == "both" else (args.group,):
            group_dir = root / group
            workspace, base = prepare(scenario, spec, group_dir)
            instructions = skill_instructions(spec, group, group_dir)
            launch, env = session_command(executable, group_dir, instructions, args.permission_mode, args.model)
            session_id = str(uuid.uuid4())
            for number, turn in enumerate(spec["turns"], 1):
                print(f"{group} 第 {number} 轮", flush=True)
                raw = group_dir / f"round-{number}"
                raw.mkdir()
                flag = "--session-id" if number == 1 else "--resume"
                offsets = ledger_offsets(group_dir)
                started = time.time()
                timeout = args.timeout if args.timeout is not None else spec.get("timeout_seconds", 1800)
                code = launch_turn(launch, flag, session_id, turn["prompt"], workspace, env, raw, timeout)
                elapsed = round(time.time() - started, 2)
                reply, metrics = inspect_session(agent_events(raw / "stream.jsonl"), group_dir, workspace, started, offsets)
                if metrics["native_skills"] and set(skill_names(spec, "with-skills")) & set(metrics["native_skills"]):
                    raise ValueError("会话意外发现了原生注册的仓库技能，无法控制对照条件")
                (raw / "reply.txt").write_text(reply, encoding="utf-8")
                scoring = root / "scoring" / group / raw.name
                scores = score_round(scenario, turn, workspace, base, reply, scoring)
                expected = spec.get("expect_skills", []) if group == "with-skills" else []
                unexpected = spec.get("avoid_skills", []) if group == "with-skills" else spec.get("expect_skills", [])
                complete = code == 0 and not metrics["error"] and metrics["has_result"]
                status = "完成" if complete else ("超时" if code == 124 else "未完成")
                data["rounds"].append(dict(scores, group=group, turn=number, agent_exit=code, elapsed_s=elapsed,
                                          session_status=status, expected_skill_reads=expected,
                                          unexpected_skill_reads=unexpected, session=metrics))
                save_json(result / "scores.json", data)
                if code or metrics["error"] or not metrics["has_result"]:
                    print(f"第 {number} 轮会话未完成，查看 {raw / 'stderr.log'}", file=sys.stderr)
                    break
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        data["error"] = str(exc)
        raise
    finally:
        data["scored"] = bool(data["rounds"])
        write_report(result, data, spec)
    expected_rounds = len(spec["turns"]) * (2 if args.group == "both" else 1)
    return int(len(data["rounds"]) != expected_rounds or any(
        row["agent_exit"] or row["session"]["error"] or not row["session"]["has_result"] for row in data["rounds"]))


def score(args):
    scenario, spec = scenario_for(args.scenario)
    if not 1 <= args.turn <= len(spec["turns"]):
        raise ValueError(f"轮次应在 1 至 {len(spec['turns'])} 之间")
    source = args.workspace.resolve()
    if not (source / ".git").is_dir() or source == REPO or source in REPO.parents:
        raise ValueError("请选择带独立 .git 目录的场景工作区")
    base = git(source, "rev-parse", "--verify", f"{args.base}^{{commit}}").strip()
    reply = args.reply.read_text(encoding="utf-8") if args.reply else ""
    root, result = create_run()
    row = score_round(scenario, spec["turns"][args.turn - 1], source, base, reply, root / "scoring")
    data = {"scenario": spec["name"], "temporary_root": str(root), "scored": True,
            "rounds": [dict(row, group="manual", turn=args.turn)]}
    write_report(result, data, spec)
    print(f"{row['score']}/{row['maximum']} · {result / 'evaluation.md'}\n临时目录 {root}")
    return int(row["score"] != row["maximum"])


def clean(args):
    if not re.fullmatch(r"skills-eval-[a-zA-Z0-9_-]+", args.run_id):
        raise ValueError("运行编号格式有误")
    result = RESULTS / args.run_id
    data = json.loads((result / "scores.json").read_text(encoding="utf-8"))
    root = Path(data["temporary_root"])
    if not root.is_absolute() or root.name != args.run_id or root.is_symlink() or root != root.resolve():
        raise ValueError("临时目录与运行编号不符")
    if not root.is_dir():
        print(f"临时目录已不存在。评价位于 {result}")
        return 0
    marker = root / MARKER
    if marker.is_symlink() or marker.read_text(encoding="utf-8").strip() != args.run_id:
        raise ValueError("临时目录缺少匹配的运行标记")
    if not data.get("scored") or not (result / "evaluation.md").is_file():
        raise ValueError("先保留本次运行的评分和评价再清理")
    print(f"要删除的目录 {root}\n保留的评分和评价 {result}")
    if args.confirm is not None:
        confirmed = args.confirm == args.run_id
    elif sys.stdin.isatty():
        confirmed = input(f"评分和评价完成后，输入 {args.run_id} 确认删除：").strip() == args.run_id
    else:
        print(f"当前不是交互终端。确认删除请运行 clean {args.run_id} --confirm {args.run_id}")
        confirmed = False
    if not confirmed:
        print("已保留临时目录")
        return 1
    shutil.rmtree(root)
    print(f"已删除 {root}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    evaluate = sub.add_parser("run", help="在临时工作区运行一个场景")
    evaluate.add_argument("scenario", help="场景目录名或编号")
    evaluate.add_argument("--group", choices=["both", "baseline", "with-skills"], default="both")
    evaluate.add_argument("--model", help="可选的主模型 ID。省略时由 CLI 默认配置或网关选择")
    evaluate.add_argument("--permission-mode", choices=["acceptEdits", "dontAsk"], default="acceptEdits")
    evaluate.add_argument("--timeout", type=int, help="覆盖场景的单轮会话超时秒数")
    manual = sub.add_parser("score", help="对指定轮次的已有工作区评分")
    manual.add_argument("scenario")
    manual.add_argument("workspace", type=Path)
    manual.add_argument("--base", required=True, help="评测开始前的提交")
    manual.add_argument("--turn", type=int, default=1)
    manual.add_argument("--reply", type=Path, help="该轮模型最终回复")
    cleanup = sub.add_parser("clean", help="确认后删除原始输出，保留评分和评价")
    cleanup.add_argument("run_id")
    cleanup.add_argument("--confirm", metavar="RUN_ID", help="非交互确认，须与运行编号完全一致")
    args = parser.parse_args()
    try:
        return {"run": run, "score": score, "clean": clean}[args.mode](args)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
