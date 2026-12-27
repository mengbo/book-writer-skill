#!/usr/bin/env python3
"""Tests the deterministic Chinese copy-editing checks. Standard library only."""

import json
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
import book  # noqa: E402
import zh_lint  # noqa: E402

DIRTY = ("# 第一章\n\n他说：“好。”她又问了一遍。。\n\n他做为作者, 写了一个故事　里面有很多细节。  \n\n"
         "他按装好了机器。引号没有配对：“你好。\n")


class CheckTests(unittest.TestCase):
    def ids(self, text):
        return {finding["rule"] for finding in zh_lint.check_text(text)}

    def test_detects_common_problems(self):
        ids = self.ids(DIRTY)
        for expected in ("lint.repeat-punct", "lint.halfwidth", "lint.fullwidth-space",
                         "lint.trailing-space", "lint.brackets", "lint.typo"):
            self.assertIn(expected, ids)

    def test_clean_text_has_no_findings(self):
        self.assertEqual(zh_lint.check_text("他推开门。\n“你来了。”她说。\n"), [])

    def test_front_matter_and_code_are_ignored(self):
        text = "---\rtitle: a, b\n---\n\n正文。\n\n```\ncode, here\n```\n"
        self.assertEqual(zh_lint.check_text(text), [])

    def test_error_rate_counts_fix_level_hits(self):
        findings = zh_lint.check_text("他说。。")
        self.assertGreater(zh_lint.error_rate(findings, "他说。。"), 0)

    def test_halfwidth_inside_english_words_is_not_flagged(self):
        self.assertNotIn("lint.halfwidth", self.ids("他用 Python, and a pen，写了一个脚本。\n"))


class ProofreadCliTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        (self.root / "Chapters").mkdir()
        shutil.copytree(BANK, self.root / "book-memory-bank")
        self.script = self.root / "book-memory-bank" / "Production" / "Scripts" / "book.py"

    def run_book(self, *args):
        return subprocess.run([sys.executable, str(self.script), *args], cwd=str(self.root), text=True,
                              encoding="utf-8", capture_output=True, check=False)

    def test_report_and_json(self):
        (self.root / "Chapters" / "Chapter01.md").write_text(DIRTY, encoding="utf-8")
        result = self.run_book("proofread")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("中文校对：1 章", result.stdout)
        self.assertIn("需修改", result.stdout)
        self.assertIn("可机检差错率", result.stdout)
        self.assertIn("不是官方质检结论", result.stdout)
        data = json.loads(self.run_book("proofread", "--json").stdout)
        self.assertEqual(data["chapters"][0]["display"], "第 1 章")
        self.assertGreater(data["summary"]["fix"], 0)

    def test_english_chapter_is_skipped(self):
        (self.root / "Chapters" / "Chapter01.md").write_text("# One\n\nHe walked in.\n", encoding="utf-8")
        result = self.run_book("proofread")
        self.assertEqual(result.returncode, 0)
        self.assertIn("没有中文章节", result.stdout)
        data = json.loads(self.run_book("proofread", "--json").stdout)
        self.assertTrue(data["chapters"][0]["skipped"])


if __name__ == "__main__":
    unittest.main()
