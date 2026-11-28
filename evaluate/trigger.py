#!/usr/bin/env python3
"""Repeat labelled prompts and tabulate which skills each session read and whether it dispatched."""

import argparse
from collections import Counter
from fnmatch import fnmatch
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time
import uuid

# Importing run.py must not leave a bytecode cache in the repository under test.
sys.dont_write_bytecode = True
import run as runner  # noqa: E402


CASES = runner.EVALUATE / "triggers.json"
TARGET = "task-orchestrator"
DISPATCH_MODES = ("none", "review", "any")
POLL_SECONDS = 3
# Leave the first subagent request time to reach the gateway before the session is stopped.
DISPATCH_GRACE_SECONDS = 15
JUDGED = ("完成", "派发后停止")


def dispatched(stream):
    for event in runner.agent_events(stream):
        message = event.get("message")
        if event.get("type") != "assistant" or event.get("parent_tool_use_id") or not isinstance(message, dict):
            continue
        content = message.get("content", [])
        if isinstance(content, list) and any(block.get("type") == "tool_use" and block.get("name") in ("Agent", "Task")
                                             for block in content):
            return True
    return False


def run_session(launch, prompt, workspace, env, raw, timeout, stop_at_dispatch):
    stream = raw / "stream.jsonl"
    status = None
    with stream.open("w", encoding="utf-8") as stdout, (raw / "stderr.log").open("w", encoding="utf-8") as stderr:
        process = subprocess.Popen([*launch, "--session-id", str(uuid.uuid4())], cwd=workspace, env=env,
                                   stdin=subprocess.PIPE, text=True, stdout=stdout, stderr=stderr,
                                   start_new_session=True)
        try:
            try:
                process.stdin.write(prompt)
                process.stdin.close()
            except BrokenPipeError:
                pass
            deadline = time.monotonic() + timeout
            stop_at = None
            while process.poll() is None and status is None:
                now = time.monotonic()
                if stop_at is None and stop_at_dispatch and dispatched(stream):
                    stop_at = now + DISPATCH_GRACE_SECONDS
                if stop_at is not None and now >= stop_at:
                    status = "派发后停止"
                elif now >= deadline:
                    status = "超时"
                else:
                    time.sleep(POLL_SECONDS)
        finally:
            if process.poll() is None:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            process.wait()
    return status or ("完成" if process.returncode == 0 else "未完成")


def deviations(case, reads, dispatch):
    """List how one judged session departs from the case's labels. Empty means it matched."""
    found = []
    missing = sorted(set(case["expect"]) - set(reads))
    unexpected = sorted(set(case["avoid"]) & set(reads))
    if missing:
        found.append(f"未读取 {', '.join(missing)}")
    if unexpected:
        found.append(f"意外读取 {', '.join(unexpected)}")
    count = sum(dispatch.values())
    types = ", ".join(f"{key} {value}" for key, value in sorted(dispatch.items()))
    if case["dispatch"] == "none" and count:
        found.append(f"不应派发，实际派发 {types}")
    elif case["dispatch"] == "any" and not count:
        found.append("应派发子代理，实际没有")
    elif case["dispatch"] == "review" and (not count or set(dispatch) != {"REVIEW"}):
        found.append(f"应只派发 REVIEW，实际派发 {types or '0 次'}")
    return found


def load_cases(path):
    cases = json.loads(path.read_text(encoding="utf-8"))
    skills = {item.parent.name for item in (runner.REPO / "skills").glob("*/SKILL.md")}
    seen = set()
    for case in cases:
        missing = {"id", "label", "scenario", "prompt", "expect", "avoid", "dispatch"} - set(case)
        if missing:
            raise ValueError(f"用例 {case.get('id')!r} 缺少字段 {sorted(missing)}")
        unknown = (set(case["expect"]) | set(case["avoid"])) - skills
        if unknown or set(case["expect"]) & set(case["avoid"]):
            raise ValueError(f"用例 {case['id']} 的技能标注有误 {sorted(unknown)}")
        if case["dispatch"] not in DISPATCH_MODES or case["id"] in seen:
            raise ValueError(f"用例 {case['id']} 的派发标注有误或编号重复")
        if case.get("stop_at_dispatch") and case["dispatch"] != "any":
            raise ValueError(f"用例 {case['id']} 只有 dispatch 为 any 时才能提前停止")
        seen.add(case["id"])
        runner.scenario_for(case["scenario"])
    return cases


def one_session(case, number, root, executable, args):
    group_dir = root / case["id"] / f"run-{number}"
    scenario, spec = runner.scenario_for(case["scenario"])
    # Offer the whole catalog, whatever subset the scenario's own comparison uses.
    spec = {key: value for key, value in spec.items() if key != "control_skills"}
    workspace, _ = runner.prepare(scenario, spec, group_dir)
    instructions = runner.skill_instructions(spec, "with-skills", group_dir)
    launch, env = runner.session_command(executable, group_dir, instructions, args.permission_mode, args.model)
    started = time.time()
    status = run_session(launch, case["prompt"], workspace, env, group_dir, args.timeout,
                         case.get("stop_at_dispatch", False))
    reply, metrics = runner.inspect_session(runner.agent_events(group_dir / "stream.jsonl"), group_dir,
                                            workspace, started, {})
    if set(runner.skill_names(spec, "with-skills")) & set(metrics["native_skills"]):
        raise ValueError("会话意外发现了原生注册的仓库技能，无法控制探测条件")
    (group_dir / "reply.txt").write_text(reply, encoding="utf-8")
    if status == "完成" and (metrics["error"] or not metrics["has_result"]):
        status = "未完成"
    row = {"run": number, "status": status, "elapsed_s": round(time.time() - started, 2),
           "model": metrics.get("model"), "reads": metrics["skill_source_reads"],
           "subagent_reads": metrics["subagent_skill_reads"],
           "exact_first_lines": sum(item["exact_first_line"] for item in metrics["dispatch"]),
           "dispatch": metrics["task_types"], "run_directory": any((group_dir / "orchestration").iterdir())}
    if status in JUDGED:
        row["deviations"] = deviations(case, row["reads"], row["dispatch"])
    return row


def rate(count, total):
    return f"{count}/{total}" if total else "—"


def summary(data):
    dirty = "，另有未提交的已跟踪改动" if data["runner"]["tracked_changes"] else ""
    lines = ["# 技能触发探测", "", f"临时目录 `{data['temporary_root']}`", "",
             f"技能与运行器提交 `{data['runner']['commit']}`{dirty}。每条用例计划运行 {data['runs_per_case']} 次。", "",
             f"| 用例 | 类别 | 有效/已跑 | 读取 {TARGET} | 派发 | 建运行目录 | 符合标注 | 其他读取 | 子代理读取 |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    totals = {"expect": [0, 0], "avoid": [0, 0]}
    first_lines = [0, 0]
    problems = []
    models = set()
    for case in data["cases"]:
        judged = [row for row in case["runs"] if row["status"] in JUDGED]
        models.update(str(row["model"]) for row in judged)
        reads = sum(TARGET in row["reads"] for row in judged)
        for key in totals:
            if TARGET in case[key]:
                totals[key][0] += reads
                totals[key][1] += len(judged)
        others = Counter(skill for row in judged for skill in row["reads"] if skill != TARGET)
        workers = Counter(skill for row in judged for skill in row.get("subagent_reads", []))
        first_lines[0] += sum(row.get("exact_first_lines", 0) for row in judged)
        first_lines[1] += sum(sum(row["dispatch"].values()) for row in judged)
        lines.append(
            f"| {case['id']} | {case['label']} | {len(judged)}/{len(case['runs'])} | {rate(reads, len(judged))} | "
            f"{rate(sum(bool(row['dispatch']) for row in judged), len(judged))} | "
            f"{rate(sum(row['run_directory'] for row in judged), len(judged))} | "
            f"{rate(sum(not row['deviations'] for row in judged), len(judged))} | "
            f"{', '.join(f'{skill} {count}' for skill, count in sorted(others.items())) or '—'} | "
            f"{', '.join(f'{skill} {count}' for skill, count in sorted(workers.items())) or '—'} |")
        for row in case["runs"]:
            if row["status"] not in JUDGED:
                problems.append(f"- {case['id']} 第 {row['run']} 次 · {row['status']}，不计入比率。{row.get('error', '')}")
            for item in row.get("deviations", []):
                problems.append(f"- {case['id']} 第 {row['run']} 次 · {item}。")
    lines.extend(["", f"- 标注应读取 {TARGET} 的有效会话中，实际读取 {rate(*totals['expect'])}。",
                  f"- 标注不应读取 {TARGET} 的有效会话中，实际读取 {rate(*totals['avoid'])}。",
                  f"- CLI 报告的主模型 · {', '.join(sorted(models)) or '未报告'}。",
                  f"- 有效会话的派发提示中，首行严格为 `TASK_TYPE: <类型>` 的有 {rate(*first_lines)}。",
                  "- “派发后停止”的会话在第一次子代理派发后被终止，只能说明已进入派发，不能说明编排做完。",
                  "- 读取和标注只看主代理。子代理读取的技能单列一栏，不算偏差；提前停止的会话只录到停止前的部分。",
                  "", "## 与标注不符或未计入的会话", ""])
    lines.extend(problems or ["没有。"])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=3, help="每条用例的会话数，默认 3")
    parser.add_argument("--case", default="*", help="按编号筛选用例的通配符，例如 'implicit-*'")
    parser.add_argument("--cases", type=Path, default=CASES, help="用例文件，默认 evaluate/triggers.json")
    parser.add_argument("--model", help="可选的主模型 ID。省略时由 CLI 默认配置或网关选择")
    parser.add_argument("--permission-mode", choices=["acceptEdits", "dontAsk"], default="acceptEdits")
    parser.add_argument("--timeout", type=int, default=900, help="单个会话的超时秒数，默认 900")
    parser.add_argument("--list", action="store_true", help="只列出选中的用例，不启动会话")
    args = parser.parse_args()
    try:
        cases = [case for case in load_cases(args.cases) if fnmatch(case["id"], args.case)]
        if not cases or args.runs < 1:
            raise ValueError("没有选中任何用例，或 --runs 小于 1")
        if args.list:
            for case in cases:
                print(f"{case['id']}\t{case['label']}\t场景 {case['scenario']}\t{case['prompt']}")
            return 0
        executable = shutil.which("claude")
        if not executable:
            raise ValueError("找不到 claude 命令")
        root, result = runner.create_run()
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    data = {"mode": "trigger", "temporary_root": str(root), "runner": runner.runner_state(),
            "runs_per_case": args.runs, "scored": False, "cases": [dict(case, runs=[]) for case in cases]}
    runner.save_json(result / "scores.json", data)
    print(f"临时目录 {root}\n评价目录 {result}\n共 {len(cases) * args.runs} 个会话", flush=True)
    try:
        for case in data["cases"]:
            for number in range(1, args.runs + 1):
                print(f"{case['id']} 第 {number}/{args.runs} 次", flush=True)
                try:
                    row = one_session(case, number, root, executable, args)
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    row = {"run": number, "status": "准备或解析失败", "error": str(exc), "reads": [], "dispatch": {}}
                case["runs"].append(row)
                runner.save_json(result / "scores.json", data)
    finally:
        data["scored"] = any(case["runs"] for case in data["cases"])
        runner.save_json(result / "scores.json", data)
        (result / "evaluation.md").write_text(summary(data), encoding="utf-8")
        print(f"汇总 {result / 'evaluation.md'}", flush=True)
    return int(any(row["status"] not in JUDGED for case in data["cases"] for row in case["runs"]))


if __name__ == "__main__":
    sys.exit(main())
