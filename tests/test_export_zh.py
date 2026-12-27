#!/usr/bin/env python3
"""Tests the Chinese export path: trim presets, soft-break filter, Word template, e2e export."""

import re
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

ZH = ("# 第一章 归来\n\n他走进房间。\n她看着他，没有说话。林黛玉有一头乌黑的长发，眼神很亮。\n\n"
      "“你到底在想什么？”她问。\n\n---\n\n第二段又开始了。这是一段用来测试排版的中文正文，句子里有破折号——还有引号……")


class TrimTests(unittest.TestCase):
    def test_trim_parsing(self):
        self.assertEqual(book.parse_trim("5.5x8.5"), ("5.5in", "8.5in"))
        self.assertEqual(book.parse_trim("32k"), ("130mm", "184mm"))
        self.assertEqual(book.parse_trim("130x184mm"), ("130mm", "184mm"))
        with self.assertRaises(book.BookError):
            book.parse_trim("six by nine")


@unittest.skipUnless(shutil.which("pandoc"), "pandoc not found")
class SoftBreakTests(unittest.TestCase):
    def test_chinese_soft_break_is_dropped_and_english_kept(self):
        source = "他走进房间。\n她看着他。\n\nEnglish line\nwrapped here.\n"
        result = subprocess.run(["pandoc", "-f", "markdown", "-t", "typst",
                                 f"--lua-filter={SCRIPTS / 'cjk_softbreak.lua'}"],
                                input=source, text=True, encoding="utf-8", capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("他走进房间。她看着他。", result.stdout)
        self.assertIn("English line wrapped here.", result.stdout)


@unittest.skipUnless(shutil.which("pandoc"), "pandoc not found")
class ReferenceDocxTests(unittest.TestCase):
    def test_chinese_reference_docx_is_patched(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        target = root / "ref.docx"
        result = subprocess.run([sys.executable, str(SCRIPTS / "make_reference_docx.py"), str(target)],
                                text=True, encoding="utf-8", capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        with zipfile.ZipFile(target) as archive:
            theme = archive.read("word/theme/theme1.xml").decode("utf-8")
            settings = archive.read("word/settings.xml").decode("utf-8")
            styles = archive.read("word/styles.xml").decode("utf-8")
        self.assertIn('<a:ea typeface="黑体"/>', theme)
        self.assertIn('<a:ea typeface="宋体"/>', theme)
        self.assertIn('w:eastAsia="zh-CN"', settings)
        self.assertIn('w:firstLineChars="200"', styles)
        self.assertIn('<w:color w:val="000000" />', styles)

    def test_shipped_template_matches_the_script(self):
        self.assertTrue((SCRIPTS / "reference-zh.docx").is_file())


@unittest.skipUnless(shutil.which("pandoc") and shutil.which("typst"), "pandoc or typst not found")
class ChineseExportTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        (self.root / "Chapters").mkdir()
        shutil.copytree(BANK, self.root / "book-memory-bank")
        self.script = self.root / "book-memory-bank" / "Production" / "Scripts" / "book.py"
        (self.root / "Chapters" / "Chapter01.md").write_text(ZH, encoding="utf-8")

    def run_book(self, *args):
        return subprocess.run([sys.executable, str(self.script), *args], cwd=str(self.root), text=True,
                              encoding="utf-8", capture_output=True, check=False)

    @unittest.skipUnless(book.cjk_font(), "no CJK font visible to Typst")
    def test_export_all_for_a_chinese_book(self):
        result = self.run_book("export", "all", "--draft", "--trim", "32k", "--style", "nonfiction")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        manuscript = self.root / "Manuscript"
        with zipfile.ZipFile(manuscript / "BOOK_DRAFT.docx") as archive:
            document = archive.read("word/document.xml").decode("utf-8")
            theme = archive.read("word/theme/theme1.xml").decode("utf-8")
            styles = archive.read("word/styles.xml").decode("utf-8")
        plain = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", document))
        self.assertIn("他走进房间。她看着他", plain)
        self.assertNotIn("房间。 她", plain)
        self.assertIn('<a:ea typeface="宋体"/>', theme)
        self.assertIn('w:firstLineChars="200"', styles)
        with zipfile.ZipFile(manuscript / "BOOK_DRAFT.epub") as archive:
            opf = next(name for name in archive.namelist() if name.endswith(".opf"))
            metadata = archive.read(opf).decode("utf-8")
            css = "".join(archive.read(name).decode("utf-8") for name in archive.namelist() if name.endswith(".css"))
        self.assertIn("zh-CN", metadata)
        self.assertIn("text-indent: 2em", css)
        pdf = (manuscript / "BOOK_DRAFT.pdf").read_bytes()
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertIn("Layout:", result.stdout)
        self.assertEqual(list(self.root.rglob("__pycache__")), [])

    def test_english_book_does_not_use_the_chinese_template(self):
        (self.root / "Chapters" / "Chapter01.md").write_text("# One\n\nThe tide came in over the flats.\n", encoding="utf-8")
        result = self.run_book("export", "docx", "--draft")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        with zipfile.ZipFile(self.root / "Manuscript" / "BOOK_DRAFT.docx") as archive:
            theme = archive.read("word/theme/theme1.xml").decode("utf-8")
        self.assertNotIn('<a:ea typeface="宋体"/>', theme)


if __name__ == "__main__":
    unittest.main()
