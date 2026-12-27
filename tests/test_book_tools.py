#!/usr/bin/env python3
"""Tests Book Tools against throwaway book projects. Uses only the standard library."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BANK = REPO / "book-writer" / "assets" / "book-memory-bank"

CLEAN = (
    "Tomas carried the crate up from the harbor before the rain came in. His brother had left the van "
    "running, which cost money they did not have, so he reached through the window and turned it off. "
    "Nobody thanked him. The fish market was already closing, and the woman at the ice machine wanted "
    "cash. He paid her with the coins from the ashtray and asked about the Friday delivery. She laughed "
    "at him. It rained for an hour after that. "
)
SLOP = (
    "She stood at the window — watching the rain — and something shifted. The silence stretched between "
    "them. Her jaw tightened. Panic rose in her, cold and absolute. It was her way of saying goodbye. "
    "She understood, finally, that grief was something you carried. The room was a testament to the "
    "intricate tapestry of memory. Here is the revised scene. "
)


class Book:
    def __init__(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "Chapters").mkdir()
        shutil.copytree(BANK, self.root / "book-memory-bank")
        self.script = self.root / "book-memory-bank" / "Production" / "Scripts" / "book.py"

    def chapter(self, name, text):
        (self.root / "Chapters" / f"{name}.md").write_text(text, encoding="utf-8")

    def ledger(self, text):
        (self.root / "book-memory-bank" / "Core" / "continuity_ledger.md").write_text(text, encoding="utf-8")

    def run(self, *args):
        return subprocess.run([sys.executable, str(self.script), *args], cwd=str(self.root), text=True,
                              encoding="utf-8", capture_output=True, check=False)

    def rules(self, *chapters):
        data = json.loads(self.run("audit", "--json", *chapters).stdout)
        return {finding["rule"] for chapter in data["chapters"] for finding in chapter["findings"]}

    def close(self):
        shutil.rmtree(self.root, ignore_errors=True)


class Base(unittest.TestCase):
    def setUp(self):
        self.book = Book()
        self.addCleanup(self.book.close)


class AuditTests(Base):
    def test_clean_prose_has_no_fix_items(self):
        self.book.chapter("Chapter01", "# One\n\n" + CLEAN * 4)
        data = json.loads(self.book.run("audit", "--json").stdout)
        levels = [finding["level"] for finding in data["chapters"][0]["findings"]]
        self.assertNotIn("FIX", levels)

    def test_finds_ai_patterns(self):
        self.book.chapter("Chapter01", "# One\n\n" + SLOP)
        found = self.book.rules()
        for rule in ("em_dash", "beat_cliche", "silence_cliche", "explained_subtext", "theme_statement",
                     "label_on_cue", "ai_vocabulary", "chatbot"):
            self.assertIn(rule, found)

    def test_audit_never_changes_chapter(self):
        self.book.chapter("Chapter01", SLOP)
        path = self.book.root / "Chapters" / "Chapter01.md"
        before = path.read_bytes()
        self.book.run("check")
        self.book.run("audit", "--save")
        self.assertEqual(before, path.read_bytes())

    def test_interrupted_dialogue_dash_is_allowed(self):
        self.book.chapter("Chapter01", CLEAN * 2 + '\n\n"I never said I was going to—"\n\n"Stop," he said.\n')
        found = self.book.rules()
        self.assertNotIn("dialogue_dash", found)
        self.assertNotIn("em_dash", found)

    def test_dialogue_voice_not_flagged_as_narration(self):
        self.book.chapter("Chapter01", CLEAN * 2 + '\n\n"This intricate tapestry is pivotal," the consultant said.\n')
        self.assertNotIn("ai_vocabulary", self.book.rules())

    def test_scene_break_and_code_are_not_em_dashes(self):
        self.book.chapter("Chapter01", CLEAN + "\n\n---\n\n" + CLEAN + "\n\n```\nthis — is code\n```\n")
        self.assertNotIn("em_dash", self.book.rules())

    def test_nested_code_fence_is_not_prose(self):
        self.book.chapter("Chapter01", CLEAN + "\n\n~~~~\n~~~\nthis — is code\n~~~~\n\n" + CLEAN)
        self.assertNotIn("em_dash", self.book.rules())
        self.book.chapter("Chapter01", CLEAN + "\n\n~~~~\ncode\n~~~~\n\nThe door — open — waited.\n")
        self.assertIn("em_dash", self.book.rules())

    def test_wisdom_closer_only_at_scene_end(self):
        self.book.chapter("Chapter01", CLEAN + "It would have to be enough.\n\n---\n\n" + CLEAN)
        self.assertIn("wisdom_closer", self.book.rules())

    def test_author_baseline_protects_their_dashes(self):
        sample = self.book.root / "sample.md"
        sample.write_text(("He ran — fast — to the door and knocked. " + CLEAN) * 12, encoding="utf-8")
        self.book.chapter("Chapter01", ("He ran — fast — to the door and knocked. " + CLEAN) * 4)
        self.assertIn("em_dash", self.book.rules())
        self.assertEqual(self.book.run("voice", "sample.md").returncode, 0)
        self.assertNotIn("em_dash", self.book.rules())

    def test_short_voice_sample_rejected(self):
        (self.book.root / "tiny.md").write_text("Too short.", encoding="utf-8")
        result = self.book.run("voice", "tiny.md")
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)

    def test_ignore_file(self):
        self.book.chapter("Chapter01", SLOP)
        ignore = self.book.root / "book-memory-bank" / "Style" / "audit_ignore.txt"
        ignore.write_text("em_dash\n", encoding="utf-8")
        self.assertNotIn("em_dash", self.book.rules())

    def test_select_single_chapter(self):
        self.book.chapter("Chapter01", CLEAN)
        self.book.chapter("Chapter02", SLOP)
        self.assertFalse(self.book.rules("1"))
        self.assertTrue(self.book.rules("2"))

    def test_unknown_chapter_is_friendly(self):
        self.book.chapter("Chapter01", CLEAN)
        result = self.book.run("audit", "9")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Could not find", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_no_chapters_is_friendly(self):
        result = self.book.run("audit")
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)

    def test_repeated_phrase_across_chapters(self):
        openings = ("The ferry docked late.", "Snow closed the pass.", "Her cousin sold the boat.")
        for number, opening in enumerate(openings, 1):
            self.book.chapter(f"Chapter0{number}", f"{opening} Then the scar through his eyebrow caught the lamp.")
        self.assertIn("eyebrow", self.book.run("audit").stdout)


LEDGER = """# Ledger

## Characters

| Name | Aliases | Dies In | Notes |
|---|---|---|---|
| [Full name] | [x] | [Ch N] | |
| Anneli Koski | Anneli | Ch 2 | |
| Jussi | | | |

## Promises

| Promise | Keywords | Planted In | Pays Off In | Notes |
|---|---|---|---|---|
| The brass key | brass key | Ch 3 | Ch 2 | |
| The letter | letter | Ch 1 | | |

## Secrets

| Secret | Keywords | Character | Learns In |
|---|---|---|---|
| The forged will | forged | Jussi | Ch 3 |

## Facts

| Subject | Attribute | Value | Since |
|---|---|---|---|
| Jussi | eyes | green | |
| Jussi | age | 40 | Ch 1 |
| Jussi | age | 41 | Ch 1 |
"""


class ContinuityTests(Base):
    def test_finds_contradictions(self):
        self.book.ledger(LEDGER)
        self.book.chapter("Chapter01", "Jussi knew the will was forged. His letter sat on the table. Jusi waved.")
        self.book.chapter("Chapter02", "Jussi rubbed his blue eyes.")
        self.book.chapter("Chapter03", "Anneli walked into the room holding the brass key.")
        result = self.book.run("continuity")
        self.assertEqual(result.returncode, 1)
        for text in ("appears after dying", "before it is planted", "before learning", "should be green",
                     "misspelling", "from the same point", "no payoff yet"):
            self.assertIn(text, result.stdout)

    def test_template_ledger_is_quiet(self):
        self.book.chapter("Chapter01", CLEAN)
        result = self.book.run("continuity")
        self.assertEqual(result.returncode, 0)
        self.assertIn("agrees", result.stdout)

    def test_fact_can_change_over_time(self):
        self.book.ledger("## Facts\n\n| Subject | Attribute | Value | Since |\n|---|---|---|---|\n"
                         "| Jussi | hair | black | |\n| Jussi | hair | white | Ch 2 |\n")
        self.book.chapter("Chapter01", "Jussi pushed back his black hair.")
        self.book.chapter("Chapter02", "Jussi pushed back his white hair.")
        result = self.book.run("continuity")
        self.assertEqual(result.returncode, 0)
        self.assertNotIn("should be", result.stdout)


@unittest.skipUnless(shutil.which("pandoc"), "pandoc not found")
class ExportTests(Base):
    def test_epub_and_docx(self):
        self.book.chapter("Prologue", "# Prologue\n\n" + CLEAN)
        self.book.chapter("Chapter01", "# One\n\n" + CLEAN)
        brief = self.book.root / "book-memory-bank" / "Core" / "projectbrief.md"
        brief.write_text(brief.read_text(encoding="utf-8").replace("[Your Book Title]", "The Harbor")
                         .replace("[Author Name]", "A. Writer"), encoding="utf-8")
        result = self.book.run("export", "all")
        self.assertEqual(result.returncode, 0, result.stderr)
        manuscript = self.book.root / "Manuscript"
        self.assertTrue((manuscript / "BOOK.docx").is_file())
        with zipfile.ZipFile(manuscript / "BOOK.epub") as archive:
            opf = next(name for name in archive.namelist() if name.endswith(".opf"))
            metadata = archive.read(opf).decode("utf-8")
        self.assertIn("The Harbor", metadata)
        self.assertIn("A. Writer", metadata)
        self.assertEqual([p.name for p in manuscript.iterdir() if p.name.startswith(".")], [])

    def test_flags_block_final_but_not_draft(self):
        self.book.chapter("Chapter01", CLEAN + "[NEED RESEARCH: date]")
        manuscript = self.book.root / "Manuscript"
        manuscript.mkdir()
        (manuscript / "BOOK.epub").write_text("PREVIOUS", encoding="utf-8")
        self.assertEqual(self.book.run("export", "epub").returncode, 1)
        self.assertEqual((manuscript / "BOOK.epub").read_text(encoding="utf-8"), "PREVIOUS")
        self.assertEqual(self.book.run("export", "epub", "--draft").returncode, 0)
        self.assertTrue((manuscript / "BOOK_DRAFT.epub").is_file())


class MiscTests(Base):
    def test_doctor_runs_without_optional_tools(self):
        env = dict(os.environ, PATH="")
        result = subprocess.run([sys.executable, str(self.book.script), "doctor"], text=True, encoding="utf-8",
                                capture_output=True, env=env, check=False)
        self.assertEqual(result.returncode, 0)
        self.assertIn("Optional tools", result.stdout)

    def test_export_without_pandoc_is_friendly(self):
        self.book.chapter("Chapter01", CLEAN)
        env = dict(os.environ, PATH="")
        result = subprocess.run([sys.executable, str(self.book.script), "export"], text=True, encoding="utf-8",
                                capture_output=True, env=env, check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Pandoc", result.stderr)


ZH = ("他不是不想说，而是不知道该怎么说。她抬起头，眼中闪过一丝不易察觉的悲伤。"
      "“你到底在想什么？”她问。空气仿佛凝固了。")


class ChineseTests(Base):
    def test_chinese_is_measured_in_characters(self):
        self.book.chapter("Chapter01", ZH)
        data = json.loads(self.book.run("audit", "--json").stdout)
        self.assertEqual(data["chapters"][0]["language"], "zh")
        self.assertEqual(data["chapters"][0]["words"], 57)

    def test_uncovered_language_is_never_called_clean(self):
        self.book.chapter("Chapter01", "彼は言った。「こんにちは」これはテストです。")
        result = self.book.run("audit")
        self.assertEqual(result.returncode, 0)
        self.assertIn("SKIPPED", result.stdout)
        self.assertIn("was not checked", result.stdout)
        self.assertIn("not a clean result", result.stdout)
        self.assertNotIn("No patterns found", result.stdout)

    def test_chinese_uses_chinese_rules_not_english_ones(self):
        self.book.chapter("Chapter01", ZH + "\n\n她看着窗外——看着那片土地——心中涌起一股情绪。")
        data = json.loads(self.book.run("audit", "--json").stdout)
        rules = {finding["rule"] for finding in data["chapters"][0]["findings"]}
        self.assertIn("structure.not-but", rules)
        self.assertNotIn("em_dash", rules)
        self.assertNotIn("dialogue_dash", rules)

    def test_clean_chinese_is_not_flagged(self):
        self.book.chapter("Chapter01", "他推开门，屋里没开灯。桌上放着一把钥匙。")
        result = self.book.run("audit")
        self.assertEqual(result.returncode, 0)
        self.assertIn("没有发现成片的模式", result.stdout)
        self.assertNotIn("未覆盖", result.stdout)

    def test_chinese_report_is_in_chinese(self):
        self.book.chapter("Chapter01", ZH)
        result = self.book.run("audit")
        self.assertIn("文风审计：1 章", result.stdout)
        self.assertIn("第 1 章", result.stdout)
        self.assertIn("需修改", result.stdout)
        self.assertIn("眼中闪过一丝", result.stdout)

    def test_chinese_ignore_file_suppresses_a_rule(self):
        self.book.chapter("Chapter01", ZH)
        ignore = self.book.root / "book-memory-bank" / "Style" / "audit_ignore.txt"
        ignore.write_text("structure.not-but\n", encoding="utf-8")
        data = json.loads(self.book.run("audit", "--json").stdout)
        rules = {finding["rule"] for finding in data["chapters"][0]["findings"]}
        self.assertNotIn("structure.not-but", rules)
        self.assertIn("cliche.eye-flash", rules)

    def test_chinese_reference_selects_a_chapter(self):
        self.book.chapter("Chapter01", ZH)
        self.book.chapter("Chapter03", ZH)
        data = json.loads(self.book.run("audit", "--json", "第三章").stdout)
        self.assertEqual([item["chapter"] for item in data["chapters"]], ["Chapter 3"])

    def test_chinese_chapter_file_names_are_read_in_order(self):
        for name in ("第二章", "第十章", "第一章 雪夜", "序章", "间章一", "尾声", "第二章_旧稿"):
            self.book.chapter(name, ZH)
        data = json.loads(self.book.run("audit", "--json").stdout)
        self.assertEqual([item["chapter"] for item in data["chapters"]],
                         ["Prologue", "Chapter 1", "Interlude 1", "Chapter 2", "Chapter 10", "Epilogue"])
        self.assertEqual(data["chapters"][1]["display"], "第 1 章")

    def test_mixed_english_and_chinese_names_share_one_sequence(self):
        self.book.chapter("第一章", ZH)
        self.book.chapter("Chapter02", ZH)
        data = json.loads(self.book.run("audit", "--json").stdout)
        self.assertEqual([item["chapter"] for item in data["chapters"]], ["Chapter 1", "Chapter 2"])

    def test_duplicate_chinese_and_english_chapter_is_reported(self):
        self.book.chapter("第一章", ZH)
        self.book.chapter("Chapter01", ZH)
        result = self.book.run("audit")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Two files claim", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_unparsable_chinese_chapter_name_is_reported(self):
        self.book.chapter("第零章", ZH)
        result = self.book.run("audit")
        self.assertEqual(result.returncode, 1)
        self.assertIn("not recognised", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_unrecognised_ledger_is_not_called_agreeing(self):
        self.book.chapter("Chapter01", ZH)
        self.book.ledger("# 笔记\n\n## 随手记\n\n| 项目 | 内容 |\n|---|---|\n| 甲 | 乙 |\n")
        result = self.book.run("continuity")
        self.assertEqual(result.returncode, 0)
        self.assertIn("nothing was checked", result.stdout)
        self.assertNotIn("agrees", result.stdout)

    def test_voice_learns_a_chinese_sample(self):
        (self.book.root / "sample.md").write_text("他走进房间。" * 200, encoding="utf-8")
        result = self.book.run("voice", "sample.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        baseline = json.loads((self.book.root / "book-memory-bank" / "Style" / "voice_baseline.json").read_text(encoding="utf-8"))
        self.assertEqual(baseline["language"], "zh")
        self.assertEqual(baseline["sample_words"], 1200)  # 1,000 Han characters and 200 full stops
        self.assertIn("structure.not-but", baseline["rates"])  # 1,000 Han characters and 200 full stops

    def test_short_chinese_sample_is_rejected(self):
        (self.book.root / "tiny.md").write_text("他走进房间。" * 40, encoding="utf-8")
        result = self.book.run("voice", "tiny.md")
        self.assertEqual(result.returncode, 1)
        self.assertIn("字", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


ZH_LEDGER = """# 连续性账本

## 人物

| 姓名 | 别名 | 死于 | 备注 |
|---|---|---|---|
| 林黛玉 | 颦儿 | 第 2 章 | |
| 明 | | 第 1 章 | |

## 承诺

| 承诺 | 关键词 | 埋于 | 兑于 | 备注 |
|---|---|---|---|---|
| 玉佩之谜 | 玉佩、旧信 | 第 3 章 | 第 1 章 | |

## 秘密

| 秘密 | 关键词 | 人物 | 得知于 |
|---|---|---|---|
| 身世之谜 | 玉佩 | 林黛玉 | 第 3 章 |

## 事实

| 对象 | 属性 | 值 | 自 |
|---|---|---|---|
| 林黛玉 | 发色 | 黑 | |
| 林黛玉 | 发色 | 黑色 | 第 2 章 |
"""


class ChineseContinuityTests(Base):
    def test_chinese_ledger_finds_contradictions(self):
        self.book.ledger(ZH_LEDGER)
        self.book.chapter("Chapter01", "林黛玉捧着一块玉佩，站在窗前。林黛玉有一头雪白的长发，眼神很亮。\n\n林戴玉走了进来。")
        self.book.chapter("Chapter02", "林黛玉没有说话。")
        self.book.chapter("Chapter03", "颦儿站在门口，明已经走远了。")
        result = self.book.run("continuity")
        self.assertEqual(result.returncode, 1)
        out = result.stdout
        for text in ("pays off in Chapter 1 before it is planted in Chapter 3",
                     "林黛玉 appears after dying in Chapter 2",
                     "linked to '身世之谜' before learning it in Chapter 3",
                     "发色 should be 黑",
                     "'林戴玉' 与账本人名 '林黛玉' 只差一个字",
                     "'明' is a one-character name"):
            self.assertIn(text, out, out)
        self.assertNotIn("明 appears after dying", out)
        # 黑 and 黑色 are the same colour, so that is not a contradiction
        self.assertNotIn("both '黑' and '黑色'", out)

    def test_chinese_ledger_with_nothing_to_report_is_quiet(self):
        self.book.ledger("## 人物\n\n| 姓名 | 别名 | 死于 |\n|---|---|---|\n| 林黛玉 | | |\n")
        self.book.chapter("Chapter01", "林黛玉走了进来。")
        result = self.book.run("continuity")
        self.assertEqual(result.returncode, 0)
        self.assertIn("agrees", result.stdout)
        self.assertNotIn("nothing was checked", result.stdout)

    def test_chinese_heading_with_only_a_death_column_is_enough(self):
        self.book.ledger("## 人物\n\n| 姓名 | 死于 |\n|---|---|\n| 林黛玉 | 第 1 章 |\n")
        self.book.chapter("Chapter02", "林黛玉走了进来。")
        result = self.book.run("continuity")
        # 人物 is recognised, so the death is checked; 林黛玉 does appear after Chapter 1
        self.assertIn("林黛玉 appears after dying in Chapter 1", result.stdout)


if __name__ == "__main__":
    unittest.main()
