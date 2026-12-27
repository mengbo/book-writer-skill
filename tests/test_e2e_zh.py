#!/usr/bin/env python3
"""End-to-end smoke test: a three-chapter Chinese book through every command."""

import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BANK = REPO / "book-writer" / "assets" / "book-memory-bank"
SCRIPTS = BANK / "Production" / "Scripts"

sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))
import book  # noqa: E402

CHAPTER_ONE = """# 第一章 雪夜

他推开那扇吱呀作响的木门，院子里落满了雪。
她没有回头，只把炉火拨旺了一些。

“你什么时候走？”他问。

“天亮以前。”她说。
"""

CHAPTER_TWO = """# 第二章 信

她坐在灯下，把信读了两遍。信中夹着一块玉佩，边缘已经磨得发亮。
她忽然想起父亲临终前说过的话。
"""

CHAPTER_THREE = """# 第三章 远去

天亮了，雪停了。他站在门口，看着那条被雪盖住的路。
远处传来一声很轻的钟响。
"""

LEDGER = """# 连续性账本

## 人物

| 姓名 | 别名 | 死于 | 备注 |
|---|---|---|---|
| 林晚 | 晚娘 | 第 2 章 | |

## 承诺

| 承诺 | 关键词 | 埋于 | 兑于 | 备注 |
|---|---|---|---|---|
| 玉佩的来历 | 玉佩 | 第 2 章 | | |

## 事实

| 对象 | 属性 | 值 | 自 |
|---|---|---|---|
| 林晚 | 发色 | 黑 | |
"""


class ChineseBookSmokeTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        for name in ("Chapters", "Outlines/Chapter_Outlines", "Summaries", "Manuscript"):
            (self.root / name).mkdir(parents=True)
        shutil.copytree(BANK, self.root / "book-memory-bank")
        self.script = self.root / "book-memory-bank" / "Production" / "Scripts" / "book.py"
        brief = self.root / "book-memory-bank" / "Core" / "projectbrief.md"
        text = brief.read_text(encoding="utf-8")
        text = text.replace("[Your Book Title]", "雪夜").replace("[Author Name]", "佚名")
        text = text.replace("[Language code for the ebook, such as en, en-GB, hi, or fr]", "zh-CN")
        brief.write_text(text, encoding="utf-8")
        (self.root / "book-memory-bank" / "Core" / "continuity_ledger.md").write_text(LEDGER, encoding="utf-8")
        names = ("第一章 雪夜", "第二章 信", "第三章 远去")
        outlines = ("第一章 雪夜_Outline.md", "Chapter02_Outline.md", "第三章 远去_Outline.md")
        for number, (name, body, outline) in enumerate(zip(names, (CHAPTER_ONE, CHAPTER_TWO, CHAPTER_THREE), outlines), 1):
            (self.root / "Chapters" / f"{name}.md").write_text(body, encoding="utf-8")
            (self.root / "Outlines" / "Chapter_Outlines" / outline).write_text(
                f"# 第 {number} 章大纲\n\n要点。\n", encoding="utf-8")
            (self.root / "Summaries" / f"chapter-{number:03d}.md").write_text(
                f"# 第 {number} 章摘要\n\n发生了什么。\n", encoding="utf-8")

    def run_book(self, *args):
        return subprocess.run([sys.executable, str(self.script), *args], cwd=str(self.root), text=True,
                              encoding="utf-8", capture_output=True, check=False)

    def test_every_command_runs_on_a_chinese_book(self):
        status = self.run_book("status", "--strict")
        self.assertEqual(status.returncode, 0, status.stdout)
        self.assertIn("项目体检：3 章", status.stdout)

        audit = self.run_book("audit")
        self.assertEqual(audit.returncode, 0, audit.stderr)
        self.assertIn("文风审计：3 章", audit.stdout)

        continuity = self.run_book("continuity")
        self.assertEqual(continuity.returncode, 0, continuity.stdout)
        self.assertIn("0 problem(s)", continuity.stdout)
        self.assertNotIn("nothing was checked", continuity.stdout)

        proofread = self.run_book("proofread")
        self.assertEqual(proofread.returncode, 0, proofread.stderr)
        self.assertIn("中文校对：3 章", proofread.stdout)

        sample = self.root / "sample.md"
        sample.write_text("他走进房间，把窗户推开。\n" * 80, encoding="utf-8")
        voice = self.run_book("voice", "sample.md")
        self.assertEqual(voice.returncode, 0, voice.stderr)

        context = self.run_book("context", "2", "--budget", "8000")
        self.assertEqual(context.returncode, 0, context.stderr)
        self.assertIn("第 2 章上下文包", context.stdout)

        checked = self.run_book("check")
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)

        if shutil.which("pandoc") and shutil.which("typst") and book.cjk_font():
            exported = self.run_book("export", "all", "--draft", "--trim", "32k", "--style", "fiction")
            self.assertEqual(exported.returncode, 0, exported.stdout + exported.stderr)
            manuscript = self.root / "Manuscript"
            self.assertTrue((manuscript / "BOOK_DRAFT.docx").is_file())
            self.assertTrue((manuscript / "BOOK_DRAFT.pdf").read_bytes().startswith(b"%PDF"))
            with zipfile.ZipFile(manuscript / "BOOK_DRAFT.epub") as archive:
                opf = next(name for name in archive.namelist() if name.endswith(".opf"))
                self.assertIn("zh-CN", archive.read(opf).decode("utf-8"))
        self.assertEqual(list(self.root.rglob("__pycache__")), [])


if __name__ == "__main__":
    unittest.main()
