"""Offline regression checks for evaluation event inspection."""

import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


MODULE_SPEC = importlib.util.spec_from_file_location(
    "evaluation_runner", Path(__file__).resolve().parents[1] / "evaluate/run.py"
)
runner = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(runner)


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


if __name__ == "__main__":
    unittest.main()
