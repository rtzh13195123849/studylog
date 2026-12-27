# -*- coding: utf-8 -*-
"""StudyLog 核心功能的单元测试（仅使用标准库 unittest）。"""

from __future__ import annotations

import io
import json
import os
from pathlib import Path
import sys
import unittest
from contextlib import redirect_stdout

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import study_log  # noqa: E402


class TaskLogicTests(unittest.TestCase):
    def setUp(self):
        self.tasks = []

    def test_add_task_generates_incrementing_ids_and_defaults(self):
        first = study_log.add_task(self.tasks, "  复习离散数学  ")
        second = study_log.add_task(self.tasks, "完成上机作业", "2026-12-30")
        self.assertEqual(first["id"], 1)
        self.assertEqual(first["title"], "复习离散数学")
        self.assertFalse(first["done"])
        self.assertIsNone(first["due"])
        self.assertEqual(second["id"], 2)
        self.assertEqual(second["due"], "2026-12-30")

    def test_add_task_rejects_blank_title(self):
        with self.assertRaisesRegex(ValueError, "不能为空"):
            study_log.add_task(self.tasks, "   ")

    def test_add_task_rejects_invalid_date(self):
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            study_log.add_task(self.tasks, "写实验报告", "2026/12/30")
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            study_log.add_task(self.tasks, "写实验报告", "2026-02-30")

    def test_done_reopen_and_remove(self):
        task = study_log.add_task(self.tasks, "阅读 README")
        study_log.set_done(self.tasks, task["id"], True)
        self.assertTrue(task["done"])
        study_log.set_done(self.tasks, task["id"], False)
        self.assertFalse(task["done"])
        removed = study_log.remove_task(self.tasks, task["id"])
        self.assertEqual(removed["title"], "阅读 README")
        self.assertEqual(self.tasks, [])

    def test_missing_id_raises_helpful_error(self):
        with self.assertRaisesRegex(LookupError, "未找到编号为 99"):
            study_log.find_task(self.tasks, 99)

    def test_summarize_empty_and_mixed(self):
        self.assertEqual(
            study_log.summarize([]),
            {"total": 0, "done": 0, "pending": 0, "rate": 0.0},
        )
        first = study_log.add_task(self.tasks, "任务一")
        study_log.add_task(self.tasks, "任务二")
        study_log.add_task(self.tasks, "任务三")
        study_log.set_done(self.tasks, first["id"], True)
        self.assertEqual(
            study_log.summarize(self.tasks),
            {"total": 3, "done": 1, "pending": 2, "rate": 33.3},
        )

    def test_format_task_contains_title_and_status(self):
        pending = study_log.add_task(self.tasks, "背单词", "2099-01-01")
        self.assertIn("○", study_log.format_task(pending))
        self.assertIn("背单词", study_log.format_task(pending))
        self.assertIn("截止 2099-01-01", study_log.format_task(pending))
        study_log.set_done(self.tasks, pending["id"], True)
        self.assertIn("✓", study_log.format_task(pending))
        self.assertNotIn("已逾期", study_log.format_task(pending))


class PersistenceAndCliTests(unittest.TestCase):
    def setUp(self):
        # 在已存在的 tests 目录下使用按进程和用例名隔离的临时数据文件。
        self.data_file = ROOT / "tests" / f"_test_tasks_{os.getpid()}_{self._testMethodName}.json"

    def tearDown(self):
        for candidate in (
            self.data_file,
            self.data_file.with_name(f".{self.data_file.name}.{os.getpid()}.tmp"),
        ):
            try:
                candidate.unlink()
            except FileNotFoundError:
                pass

    def test_round_trip_preserves_unicode(self):
        tasks = []
        study_log.add_task(tasks, "整理学习智能体笔记", "2026-12-31")
        study_log.save_tasks(tasks, self.data_file)
        raw = self.data_file.read_text(encoding="utf-8")
        self.assertIn("学习智能体", raw)
        self.assertEqual(study_log.load_tasks(self.data_file), tasks)

    def test_missing_file_returns_empty_list(self):
        self.assertEqual(study_log.load_tasks(self.data_file), [])

    def test_cli_full_workflow(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(
                study_log.run(["--file", str(self.data_file), "add", "复习算法", "--due", "2099-05-01"]),
                0,
            )
            self.assertEqual(
                study_log.run(["--file", str(self.data_file), "add", "完成项目 README"]),
                0,
            )
            self.assertEqual(
                study_log.run(["--file", str(self.data_file), "done", "1"]),
                0,
            )
            self.assertEqual(
                study_log.run(["--file", str(self.data_file), "stats"]),
                0,
            )
            self.assertEqual(
                study_log.run(["--file", str(self.data_file), "list", "--pending"]),
                0,
            )
        text = out.getvalue()
        self.assertIn("已添加任务 #1", text)
        self.assertIn("已完成任务 #1", text)
        self.assertIn("完成率 50.0%", text)
        self.assertIn("完成项目 README", text)
        data = json.loads(self.data_file.read_text(encoding="utf-8"))
        self.assertTrue(data[0]["done"])
        self.assertFalse(data[1]["done"])

    def test_cli_returns_one_on_bad_id(self):
        err = io.StringIO()
        from contextlib import redirect_stderr
        with redirect_stderr(err):
            self.assertEqual(
                study_log.run(["--file", str(self.data_file), "done", "88"]), 1
            )
        self.assertIn("未找到编号为 88", err.getvalue())


if __name__ == "__main__":
    unittest.main()
