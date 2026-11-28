"""Offline regression checks for evaluation event inspection."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch


EVALUATE = Path(__file__).resolve().parents[1] / "evaluate"
MODULE_SPEC = importlib.util.spec_from_file_location("evaluation_runner", EVALUATE / "run.py")
runner = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(runner)
sys.path.insert(0, str(EVALUATE))
import trigger  # noqa: E402

FAKE_CLI = """#!/usr/bin/env python3
import json, sys, time
prompt = sys.stdin.read()
def emit(event):
    print(json.dumps(event), flush=True)
def call(identifier, name, inputs, answered=True):
    emit({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": identifier, "name": name, "input": inputs}]}})
    if answered:
        emit({"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": identifier, "content": "ok"}]}})
emit({"type": "system", "subtype": "init", "model": "fake-model", "skills": []})
skill = "task-orchestrator" if "ORCHESTRATE" in prompt else "right-sized-work"
if "ORCHESTRATE" in prompt:
    call("read-1", "Bash", {"command": "cd /x/skill-source && cat " + skill + "/SKILL.md"})
    call("agent-1", "Agent", {"prompt": "TASK_TYPE: PLANNING\\n"}, answered="WAIT" not in prompt)
    emit({"type": "assistant", "parent_tool_use_id": "agent-1", "message": {"content": [
        {"type": "tool_use", "id": "worker-1", "name": "Read",
         "input": {"file_path": "/x/skill-source/intent-crystallizer/SKILL.md"}}]}})
    emit({"type": "user", "parent_tool_use_id": "agent-1", "message": {"content": [
        {"type": "tool_result", "tool_use_id": "worker-1", "content": "ok"}]}})
else:
    call("read-1", "Read", {"file_path": "/x/skill-source/" + skill + "/SKILL.md"})
if "WAIT" in prompt:
    time.sleep(60)
emit({"type": "result", "result": "Finished", "is_error": False})
"""


class InspectSessionTests(unittest.TestCase):
    def test_permission_notice_preserves_tools_and_final_result(self):
        events = [
            {"type": "system", "subtype": "init", "model": "fixture-model"},
            {"type": "system", "subtype": "permission_denied", "message": "Approval unavailable"},
            {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": "read-1", "name": "Read", "input": {
                    "file_path": "/tmp/skill-source/right-sized-work/SKILL.md",
                }},
            ]}},
            {"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "read-1", "content": "Skill text"},
            ]}},
            {"type": "result", "result": "Finished", "is_error": False,
             "usage": {"output_tokens": 10}},
        ]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(runner, "git_state", return_value="fixture-state"):
                reply, metrics = runner.inspect_session(events, root, root, 0, {})
        self.assertEqual(reply, "Finished")
        self.assertTrue(metrics["has_result"])
        self.assertFalse(metrics["error"])
        self.assertEqual(metrics["usage"], {"output_tokens": 10})
        self.assertEqual(metrics["skill_source_reads"], ["right-sized-work"])

    def test_dispatch_first_line_must_match_exactly(self):
        prompts = ["TASK_TYPE: REVIEW\n\nOBJECTIVE:\nCheck the fix.", "TASK_TYPE: REVIEW of the fix\n",
                   "Context first.\nTASK_TYPE: REVIEW\n"]
        events = [{"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": f"agent-{number}", "name": "Agent", "input": {"prompt": prompt}}
            for number, prompt in enumerate(prompts)]}}]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch.object(runner, "git_state", return_value="fixture-state"):
                _, metrics = runner.inspect_session(events, root, root, 0, {})
        self.assertEqual([item["type"] for item in metrics["dispatch"]], ["REVIEW", "REVIEW", "UNTYPED"])
        self.assertEqual([item["exact_first_line"] for item in metrics["dispatch"]], [True, False, False])


class ReportTests(unittest.TestCase):
    def test_report_names_the_commit_under_test(self):
        state = runner.runner_state()
        self.assertRegex(state["commit"], r"^[0-9a-f]{12}$")
        data = {"temporary_root": "/tmp/example", "rounds": [],
                "runner": {"commit": "0123456789ab", "tracked_changes": True}}
        with tempfile.TemporaryDirectory() as directory:
            runner.write_report(Path(directory), data, {"title": "Example"})
            report = (Path(directory) / "evaluation.md").read_text(encoding="utf-8")
        self.assertIn("技能与运行器提交 `0123456789ab`，另有未提交的已跟踪改动", report)


class CommitScoreTests(unittest.TestCase):
    def test_subject_check_requires_a_new_commit(self):
        scenario, specification = runner.scenario_for("06")
        check = specification["turns"][0]["checks"][2]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace, base = runner.prepare(scenario, specification, root)
            env = runner.check_env(scenario, workspace, base, root)
            before = runner.run_check(check, scenario, workspace, env, "", {}, [], root, 1)
            runner.git(workspace, "commit", "-qm", "chore: set default mode to normal")
            after = runner.run_check(check, scenario, workspace, env, "", {}, [], root, 2)
        self.assertFalse(before["passed"])
        self.assertTrue(after["passed"])


class ScenarioAssetTests(unittest.TestCase):
    def test_variant_reuses_another_scenario_fixture_and_hidden_checks(self):
        scenario, specification = runner.scenario_for("09")
        self.assertEqual(specification["name"], "09-orchestrated-implicit")
        self.assertEqual(scenario.name, "05-orchestrated-review-loop")
        hidden = specification["turns"][0]["checks"][0]
        self.assertTrue(all((scenario / path).is_file() for path in hidden["files"]))
        with tempfile.TemporaryDirectory() as directory:
            workspace, _ = runner.prepare(scenario, specification, Path(directory))
            self.assertTrue((workspace / "SPEC.md").is_file())


class TriggerProbeTests(unittest.TestCase):
    def test_shipped_cases_are_well_formed(self):
        cases = trigger.load_cases(trigger.CASES)
        self.assertTrue(any(trigger.TARGET in case["expect"] for case in cases))
        self.assertTrue(any(trigger.TARGET in case["avoid"] for case in cases))

    def test_probe_tabulates_reads_dispatches_and_deviations(self):
        science = ["intent-crystallizer"]
        cases = [
            {"id": "positive", "label": "正例", "scenario": "01", "prompt": "ORCHESTRATE and WAIT",
             "expect": [trigger.TARGET], "avoid": science, "dispatch": "any", "stop_at_dispatch": True},
            {"id": "negative", "label": "反例", "scenario": "01", "prompt": "small fix",
             "expect": ["right-sized-work"], "avoid": [trigger.TARGET], "dispatch": "none"},
            {"id": "mislabelled", "label": "反例", "scenario": "01", "prompt": "ORCHESTRATE",
             "expect": [], "avoid": [trigger.TARGET], "dispatch": "none"},
        ]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fake = root / "claude"
            fake.write_text(FAKE_CLI, encoding="utf-8")
            fake.chmod(0o755)
            (root / "cases.json").write_text(json.dumps(cases, ensure_ascii=False), encoding="utf-8")
            results = root / "results"
            with patch.object(trigger.runner, "RESULTS", results), \
                    patch.object(trigger.shutil, "which", return_value=str(fake)), \
                    patch.object(trigger, "POLL_SECONDS", 0.05), \
                    patch.object(trigger, "DISPATCH_GRACE_SECONDS", 0), \
                    patch.object(sys, "argv", ["trigger.py", "--runs", "2", "--cases", str(root / "cases.json")]), \
                    contextlib.redirect_stdout(io.StringIO()):
                code = trigger.main()
            (result,) = results.iterdir()
            data = json.loads((result / "scores.json").read_text(encoding="utf-8"))
            self.addCleanup(shutil.rmtree, data["temporary_root"], True)
            report = (result / "evaluation.md").read_text(encoding="utf-8")
        self.assertEqual(code, 0)
        rows = {case["id"]: case["runs"] for case in data["cases"]}
        self.assertEqual([row["status"] for row in rows["positive"]], ["派发后停止"] * 2)
        self.assertEqual(rows["positive"][0]["dispatch"], {"PLANNING": 1})
        self.assertEqual(rows["positive"][0]["reads"], ["task-orchestrator"])
        self.assertEqual(rows["positive"][0]["subagent_reads"], ["intent-crystallizer"])
        self.assertEqual(rows["positive"][0]["deviations"], [])
        self.assertEqual(rows["negative"][0]["reads"], ["right-sized-work"])
        self.assertEqual(rows["negative"][0]["deviations"], [])
        self.assertEqual(rows["mislabelled"][0]["deviations"],
                         ["意外读取 task-orchestrator", "不应派发，实际派发 PLANNING 1"])
        self.assertIn("| positive | 正例 | 2/2 | 2/2 | 2/2 | 0/2 | 2/2 | — | intent-crystallizer 2 |", report)
        self.assertIn("| negative | 反例 | 2/2 | 0/2 | 0/2 | 0/2 | 2/2 | right-sized-work 2 | — |", report)
        self.assertIn("| mislabelled | 反例 | 2/2 | 2/2 | 2/2 | 0/2 | 0/2 | — | intent-crystallizer 2 |", report)
        self.assertIn("标注应读取 task-orchestrator 的有效会话中，实际读取 2/2。", report)
        self.assertIn("首行严格为 `TASK_TYPE: <类型>` 的有 4/4。", report)
        self.assertIn("标注不应读取 task-orchestrator 的有效会话中，实际读取 2/4。", report)


if __name__ == "__main__":
    unittest.main()
