#!/usr/bin/env python3
"""Tests the project status check and the chapter context pack. Standard library only."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BANK = REPO / "book-writer" / "assets" / "book-memory-bank"
SCRIPTS = BANK / "Production" / "Scripts"

sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))
import context_pack  # noqa: E402


class PackUnitTests(unittest.TestCase):
    def test_estimate_counts_han_by_character(self):
        self.assertEqual(context_pack.estimate_tokens("中文"), 2)
        self.assertEqual(context_pack.estimate_tokens("abcd"), 1)
        self.assertGreater(context_pack.estimate_tokens("中文" * 100), context_pack.estimate_tokens("abcd" * 50))

    def test_truncate_keeps_head_and_tail(self):
        text = "开头" + "中间内容" * 500 + "结尾"
        body, cut = context_pack.truncate_text(text, 60)
        self.assertTrue(cut)
        self.assertTrue(body.startswith("开头"))
        self.assertTrue(body.endswith("结尾"))
        self.assertIn("截断", body)

    def test_short_text_is_not_cut(self):
        body, cut = context_pack.truncate_text("短短一段。", 100)
        self.assertFalse(cut)
        self.assertEqual(body, "短短一段。")


class WorkflowCliTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        for name in ("Chapters", "Outlines/Chapter_Outlines", "Summaries"):
            (self.root / name).mkdir(parents=True)
        shutil.copytree(BANK, self.root / "book-memory-bank")
        self.script = self.root / "book-memory-bank" / "Production" / "Scripts" / "book.py"
        (self.root / "Chapters" / "Chapter01.md").write_text("# 第一章\n\n他推开木门，院子里落满了雪。\n", encoding="utf-8")
        (self.root / "Chapters" / "Chapter02.md").write_text("# 第二章\n\n她坐在灯下，把信读了两遍。\n", encoding="utf-8")

    def run_book(self, *args):
        return subprocess.run([sys.executable, str(self.script), *args], cwd=str(self.root), text=True,
                              encoding="utf-8", capture_output=True, check=False)

    def finish_chapter_two(self):
        (self.root / "Outlines" / "Chapter_Outlines" / "Chapter02_Outline.md").write_text(
            "# 第二章大纲\n\n她读信，发现一个秘密。\n", encoding="utf-8")
        (self.root / "Outlines" / "Chapter_Outlines" / "Chapter01_Outline.md").write_text(
            "# 第一章大纲\n\n他回到院子。\n", encoding="utf-8")
        for number in (1, 2):
            (self.root / "Summaries" / f"chapter-{number:03d}.md").write_text(
                f"# 第 {number} 章摘要\n\n事情发生了。\n", encoding="utf-8")

    def test_status_reports_missing_outlines_and_summaries(self):
        result = self.run_book("status")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("项目体检：2 章", result.stdout)
        self.assertIn("缺大纲", result.stdout)
        self.assertIn("缺摘要", result.stdout)
        self.assertIn("核心文件齐全", result.stdout)
        self.assertEqual(self.run_book("status", "--strict").returncode, 1)
        self.finish_chapter_two()
        self.assertEqual(self.run_book("status", "--strict").returncode, 0, self.run_book("status", "--strict").stdout)

    def test_status_reports_a_missing_core_file(self):
        (self.root / "book-memory-bank" / "Core" / "decisions.md").unlink()
        result = self.run_book("status")
        self.assertIn("缺少核心文件", result.stdout)
        self.assertIn("decisions.md", result.stdout)

    def test_chinese_chapter_names_find_outline_and_summary(self):
        for name in ("Chapter01.md", "Chapter02.md"):
            (self.root / "Chapters" / name).unlink(missing_ok=True)
        (self.root / "Chapters" / "第一章 雪夜.md").write_text("# 第一章\n\n他推开门。\n", encoding="utf-8")
        (self.root / "Chapters" / "第二章 信.md").write_text("# 第二章\n\n她读信。\n", encoding="utf-8")
        (self.root / "Outlines" / "Chapter_Outlines" / "第一章 雪夜_Outline.md").write_text("# 第一章大纲\n", encoding="utf-8")
        (self.root / "Outlines" / "Chapter_Outlines" / "Chapter02_Outline.md").write_text("# 第二章大纲\n", encoding="utf-8")
        (self.root / "Summaries" / "chapter-001.md").write_text("# 第一章摘要\n\n他推开门。\n", encoding="utf-8")
        (self.root / "Summaries" / "chapter-002.md").write_text("# 第二章摘要\n\n她读信。\n", encoding="utf-8")
        status = self.run_book("status", "--strict")
        self.assertEqual(status.returncode, 0, status.stdout)
        self.assertIn("第 2 章", status.stdout)
        self.assertNotIn("Chapter 2", status.stdout)
        pack = self.run_book("context", "第二章", "--budget", "8000")
        self.assertEqual(pack.returncode, 0, pack.stderr)
        self.assertIn("第二章 信.md", pack.stdout)
        self.assertIn("前章摘要 001", pack.stdout)

    def test_context_pack_has_outline_and_integrity_report(self):
        self.finish_chapter_two()
        result = self.run_book("context", "2", "--budget", "8000")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("第 2 章上下文包", result.stdout)
        self.assertIn("目标章节大纲", result.stdout)
        self.assertIn("前章摘要 001", result.stdout)
        self.assertIn("上下文完整性报告", result.stdout)
        self.assertIn("world_and_characters.md", result.stdout)

    def test_include_draft_and_output_inside_project(self):
        self.finish_chapter_two()
        result = self.run_book("context", "2", "--include-draft", "--output", "Manuscript/pack.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        pack = (self.root / "Manuscript" / "pack.md").read_text(encoding="utf-8")
        self.assertIn("她坐在灯下", pack)

    def test_output_and_include_cannot_escape_the_project(self):
        self.finish_chapter_two()
        outside = self.root.parent / "outside-pack.md"
        result = self.run_book("context", "2", "--output", str(outside))
        self.assertEqual(result.returncode, 1)
        self.assertIn("项目目录内", result.stderr)
        result = self.run_book("context", "2", "--include", "../../etc/hosts")
        self.assertEqual(result.returncode, 1)
        self.assertIn("超出了项目目录", result.stderr)

    def test_world_file_is_never_truncated(self):
        (self.root / "book-memory-bank" / "Core" / "world_and_characters.md").write_text(
            "# 人物\n\n" + "这是一段很长的设定，写满了人物与地点的细节。" * 400, encoding="utf-8")
        result = self.run_book("context", "1", "--budget", "4000")
        self.assertEqual(result.returncode, 1)
        self.assertIn("不可截断", result.stderr)

    def test_templates_are_in_the_bank(self):
        for relative in ("Core/decisions.md", "Core/Templates/chapter_summary_template.md",
                         "Core/Templates/research_ledger_template.md", "Core/Templates/continuity_ledger_zh.md"):
            self.assertTrue((BANK / relative).is_file(), relative)


if __name__ == "__main__":
    unittest.main()
