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


if __name__ == "__main__":
    unittest.main()
