#!/usr/bin/env python3
"""Tests for the technical/professional book profile (English and Chinese). Standard library only."""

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
import context_pack  # noqa: E402
import genre  # noqa: E402

BRIEF_EN = """# Project Brief

**Title**: Test Technical Book

**Author**: Test Author

**Profile**: technical

**Genre**: Technical monograph

**Category**: Professional reference

**Language**: en
"""
BRIEF_ZH = """# Project Brief

**Title**: 测试技术书

**Author**: 测试作者

**Profile**: technical

**Genre**: 技术专著

**Category**: 专业技术出版物

**Language**: zh-CN
"""
BRIEF_FICTION = """# Project Brief

**Title**: Test Novel

**Author**: Test Author

**Genre**: Literary fiction

**Category**: Adult

**Language**: en
"""

CLEAN_EN = (
    "The gateway forwards tagged frames between the access layer and the core. Each uplink carries "
    "the management VLAN and the service VLANs. Engineers verify the trunk state before changing the "
    "allowed list, because a missing VLAN can isolate a whole building. The rollback is a single "
    "configuration restore from the last approved backup. "
)
CLEAN_ZH = (
    "本章说明园区网汇聚层的转发路径与常见故障点。接入交换机通过上联端口把流量送到核心设备，"
    "运维人员需要先核对 VLAN 允许列表和链路聚合状态，再执行变更。变更前保留配置备份，"
    "变更后用连通性测试和日志确认业务恢复。"
)


class ProfileDetectionTests(unittest.TestCase):
    def test_explicit_profile_wins(self):
        self.assertEqual(genre.detect_profile("**Profile**: technical\n**Genre**: Memoir\n"), "technical")

    def test_genre_keywords_work_in_both_languages(self):
        self.assertEqual(genre.detect_profile("**Genre**: Technical monograph\n"), "technical")
        self.assertEqual(genre.detect_profile("**Genre**: 技术专著\n"), "technical")
        self.assertEqual(genre.detect_profile("**Category**: Engineering handbook\n"), "technical")

    def test_plain_nonfiction_or_textbook_is_not_technical(self):
        for text in ("**Genre**: Non-fiction\n", "**Genre**: Textbook\n",
                     "**Genre**: Popular science\n", "**Genre**: Memoir\n"):
            self.assertEqual(genre.detect_profile(text), "default", text)


class TechnicalBookCase(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        (self.root / "Chapters").mkdir()
        (self.root / "Outlines" / "Chapter_Outlines").mkdir(parents=True)
        (self.root / "Summaries").mkdir()
        shutil.copytree(BANK, self.root / "book-memory-bank")
        self.script = self.root / "book-memory-bank" / "Production" / "Scripts" / "book.py"

    def set_brief(self, text):
        (self.root / "book-memory-bank" / "Core" / "projectbrief.md").write_text(text, encoding="utf-8")

    def chapter(self, name, text):
        (self.root / "Chapters" / f"{name}.md").write_text(text, encoding="utf-8")

    def ledger(self, text):
        (self.root / "book-memory-bank" / "Core" / "continuity_ledger.md").write_text(text, encoding="utf-8")

    def run_book(self, *args):
        return subprocess.run([sys.executable, str(self.script), *args], cwd=str(self.root), text=True,
                              encoding="utf-8", capture_output=True, check=False)

    def audit_json(self, *args):
        result = self.run_book("audit", "--json", *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)


class EnglishTechnicalTests(TechnicalBookCase):
    def test_technical_profile_avoids_narrative_false_positives(self):
        self.set_brief(BRIEF_EN)
        body = (CLEAN_EN * 18) + "\n\nThe port — tagged or untagged — carries frames. " \
            "The uplink carries compute, storage, and network traffic. He murmured something.\n\n" \
            "Run `show ip interface — brief` or see https://example.com/a—b and /etc/network/config—old.\n"
        self.chapter("Chapter01", "# Networking Basics\n\n" + body)
        data = self.audit_json()
        self.assertEqual(data["chapters"][0]["profile"], "technical")
        found = {item["rule"] for item in data["chapters"][0]["findings"]}
        self.assertNotIn("em_dash", found)
        self.assertNotIn("tricolon", found)
        self.assertNotIn("fancy_tag", found)
        self.assertNotIn("body_cliche", found)
        self.assertNotIn("rhythm", found)

    def test_technical_prose_rules_still_fire(self):
        self.set_brief(BRIEF_EN)
        text = (
            "It is important to note that the robust and seamless platform leverages a comprehensive "
            "paradigm shift. This game-changer significantly improves efficiency and plays a key role in "
            "modern operations. The system is very truly extremely reliable.\n"
        )
        self.chapter("Chapter01", "# Design\n\n" + text)
        found = {item["rule"] for item in self.audit_json()["chapters"][0]["findings"]}
        for expected in ("tech_filler", "tech_buzzwords", "ai_vocabulary", "tech_vague_claim"):
            self.assertIn(expected, found)

    def test_default_fiction_profile_is_unchanged(self):
        self.set_brief(BRIEF_FICTION)
        self.chapter("Chapter01", "# One\n\n" + CLEAN_EN + "The door — open — waited.\n")
        data = self.audit_json()
        self.assertEqual(data["chapters"][0]["profile"], "default")
        found = {item["rule"] for item in data["chapters"][0]["findings"]}
        self.assertIn("em_dash", found)


class ChineseTechnicalTests(TechnicalBookCase):
    def test_chinese_technical_profile_skips_fiction_rules_and_code(self):
        self.set_brief(BRIEF_ZH)
        text = (
            "# 第一章 架构\n\n"
            + CLEAN_ZH + "\n\n"
            "她眼中闪过一丝不易察觉的悲伤。\n\n"
            "- 检查 VLAN 配置\n"
            "- 验证链路状态\n\n"
            "执行 `show ip, interface; brief` 后查看结果，参见 https://example.com/a,b;c 与 /etc/network/a,b。\n"
        )
        self.chapter("第一章 架构", text)
        data = json.loads(self.run_book("audit", "--json").stdout)
        self.assertEqual(data["chapters"][0]["profile"], "technical")
        found = {item["rule"] for item in data["chapters"][0]["findings"]}
        self.assertNotIn("cliche.eye-flash", found)
        self.assertNotIn("residue.markdown", found)
        self.assertNotIn("structure.dash", found)

        proofread = json.loads(self.run_book("proofread", "--json").stdout)
        lint_rules = {item["rule"] for item in proofread["chapters"][0]["findings"]}
        self.assertNotIn("lint.halfwidth", lint_rules)

    def test_chinese_technical_rules_fire(self):
        self.set_brief(BRIEF_ZH)
        text = (
            "# 第一章 概述\n\n"
            "值得注意的是，该方案显著提升了运维效率，为后续建设奠定了坚实基础。"
            "该平台建设具有重要的意义，通过赋能业务实现了闭环管理。\n"
        )
        self.chapter("第一章 概述", text)
        data = json.loads(self.run_book("audit", "--json").stdout)
        found = {item["rule"] for item in data["chapters"][0]["findings"]}
        for expected in ("zh.nonfiction.road-sign", "zh.tech.vague-benefit",
                         "zh.tech.vague-value", "zh.nonfiction.jargon"):
            self.assertIn(expected, found)


class TechnicalMemoryTests(TechnicalBookCase):
    def test_facts_only_ledger_is_checked(self):
        self.set_brief(BRIEF_ZH)
        self.ledger("""# 连续性账本

## 事实

| 对象 | 属性 | 值 | 自 |
|---|---|---|---|
| 核心系统 | 管理端口 | 443 | |
| 核心系统 | 管理端口 | 8443 | |
""")
        self.chapter("第一章", "# 第一章\n\n" + CLEAN_ZH)
        result = self.run_book("continuity")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("both '443' and '8443'", result.stdout)
        self.assertNotIn("nothing was checked", result.stdout)

    def test_technical_reference_replaces_world_and_characters(self):
        self.set_brief(BRIEF_EN)
        files = context_pack.core_files(self.root)
        self.assertIn("book-memory-bank/Core/technical_reference.md", files)
        self.assertNotIn("book-memory-bank/Core/world_and_characters.md", files)
        self.assertIn("book-memory-bank/core/technical_reference.md", context_pack.NON_TRUNCABLE)

    def test_context_pack_includes_and_protects_technical_reference(self):
        self.set_brief(BRIEF_EN)
        (self.root / "Chapters" / "Chapter01.md").write_text("# One\n\n" + CLEAN_EN, encoding="utf-8")
        (self.root / "Outlines" / "Chapter_Outlines" / "Chapter01_Outline.md").write_text(
            "# Outline\n\nExplain forwarding.\n", encoding="utf-8")
        reference = self.root / "book-memory-bank" / "Core" / "technical_reference.md"
        reference.write_text("# Technical Reference\n\n" + "x" * 20000, encoding="utf-8")
        result = self.run_book("context", "1", "--budget", "4000")
        self.assertEqual(result.returncode, 1)
        self.assertIn("technical_reference.md", result.stderr)
        self.assertIn("不可截断", result.stderr)

    def test_status_expects_technical_reference(self):
        self.set_brief(BRIEF_EN)
        result = self.run_book("status")
        self.assertIn("technical_reference.md", result.stdout)
        self.assertNotIn("world_and_characters.md", result.stdout)

    @unittest.skipUnless(shutil.which("pandoc") and shutil.which("typst"), "pandoc or typst not found")
    def test_technical_pdf_export_uses_technical_style(self):
        self.set_brief(BRIEF_EN)
        self.chapter("Chapter01", "# Chapter 1 Networking\n\n" + CLEAN_EN * 4 + "\n\n"
                     "```bash\nswitch# show vlan brief\n```\n\n"
                     "| Field | Value |\n|---|---|\n| VLAN | 10 |\n\n" + CLEAN_EN * 4)
        result = self.run_book("export", "pdf", "--draft", "--trim", "a4")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        pdf = self.root / "Manuscript" / "BOOK_DRAFT.pdf"
        self.assertTrue(pdf.is_file())
        self.assertTrue(pdf.read_bytes().startswith(b"%PDF"))

    def test_technical_templates_exist(self):
        templates = BANK / "Core" / "Templates"
        for name in ("technical_style_guide_template.md", "technical_reference_template.md",
                     "technical_chapter_outline_template.md", "technical_chapter_summary_template.md",
                     "technical_continuity_ledger.md", "technical_style_guide_zh.md",
                     "technical_reference_zh.md", "technical_chapter_outline_zh.md",
                     "technical_chapter_summary_zh.md", "technical_continuity_ledger_zh.md"):
            self.assertTrue((templates / name).is_file(), name)


if __name__ == "__main__":
    unittest.main()
