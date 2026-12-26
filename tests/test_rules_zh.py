#!/usr/bin/env python3
"""Tests the Chinese rule set against its examples and the calibration corpus. Standard library only."""

import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPTS = REPO / "book-writer" / "assets" / "book-memory-bank" / "Production" / "Scripts"
CORPUS = REPO / "tests" / "corpus" / "zh"

sys.dont_write_bytecode = True  # importing the modules must not leave caches behind
sys.path.insert(0, str(SCRIPTS))
import book  # noqa: E402
import rules_zh  # noqa: E402

SLOP = ("她抬起头，眼中闪过一丝不易察觉的悲伤。“你到底在想什么？”她问。空气仿佛凝固了。"
        "他不是不想说，而是不知道该怎么说。嘴角勾起一抹苦涩的弧度。命运的齿轮开始转动。")


def findings(text, **kwargs):
    return rules_zh.audit(book.parse_prose(text), **kwargs)


class RuleDataTests(unittest.TestCase):
    def test_every_rule_example_matches_the_engine(self):
        self.assertEqual(rules_zh.validate_examples(), [])

    def test_every_rule_has_a_title_fix_and_known_fields(self):
        for rule in rules_zh.RULES:
            self.assertTrue(rule["title"].strip(), rule["id"])
            self.assertTrue(rule["fix"].strip(), rule["id"])
            self.assertIn(rule["scope"], {"all", "narration", "dialogue"}, rule["id"])
            self.assertIn(rule["severity"], {"high", "medium", "low"}, rule["id"])

    def test_webnovel_profile_keeps_tighter_limits(self):
        tight = [rule for rule in rules_zh.RULES if rule.get("webnovel", rule["limit"]) != rule["limit"]]
        self.assertGreaterEqual(len(tight), 10)


class AuditTests(unittest.TestCase):
    def test_slop_flags_expected_rules(self):
        ids = {finding["rule"] for finding in findings(SLOP)}
        for expected in ("cliche.eye-flash", "cliche.imperceptible", "cliche.frozen-time", "structure.not-but"):
            self.assertIn(expected, ids)

    def test_dialogue_is_not_checked_as_narration(self):
        ids = {finding["rule"] for finding in findings("“不是我，而是他！”她说。")}
        self.assertNotIn("structure.not-but", ids)

    def test_ending_rule_only_looks_at_the_last_paragraphs(self):
        head = "他终于明白，这一切都是命运。\n\n第二段。\n\n第三段。\n\n第四段。\n\n第五段不久。"
        ids = {finding["rule"] for finding in findings(head)}
        self.assertNotIn("sublimation.ending-reflection", ids)
        tail = "第一段。\n\n第二段。\n\n第三段。\n\n最后他终于明白，一切都会好起来。"
        ids = {finding["rule"] for finding in findings(tail)}
        self.assertIn("sublimation.ending-reflection", ids)

    def test_single_sentence_paragraphs_are_reviewed(self):
        text = "\n\n".join("他看了她一眼。" for _ in range(16))
        ids = {finding["rule"] for finding in findings(text)}
        self.assertIn("rhythm.single-sentence", ids)

    def test_webnovel_profile_is_tighter_than_the_book_default(self):
        path = CORPUS / "human" / "human-07-liue-laocan-youji-02.md"
        paragraphs = book.parse_prose(path.read_text(encoding="utf-8-sig"))
        self.assertEqual(rules_zh.audit(paragraphs), [])
        self.assertTrue(rules_zh.audit(paragraphs, genre="webnovel"))

    def test_genre_override_is_used_for_gufeng_and_rexue(self):
        rule = rules_zh.BY_ID["cliche.pupil"]
        self.assertEqual(rules_zh.limit_for(rule, "default", None), rule["limit"])
        self.assertEqual(rules_zh.limit_for(rule, "rexue", None), rule["genres"]["rexue"])


class CorpusTests(unittest.TestCase):
    """Calibration guards: the public-domain texts stay clean and the AI drafts are flagged."""

    def test_human_public_domain_text_is_not_flagged(self):
        files = sorted((CORPUS / "human").glob("*.md"))
        self.assertGreaterEqual(len(files), 8)
        for path in files:
            paragraphs = book.parse_prose(path.read_text(encoding="utf-8-sig"))
            flagged = rules_zh.audit(paragraphs)
            self.assertEqual(flagged, [], f"{path.name}: {[(item['rule'], item['count']) for item in flagged]}")

    def test_ai_drafts_are_flagged(self):
        files = sorted((CORPUS / "ai").glob("*.md"))
        self.assertGreaterEqual(len(files), 8)
        flagged = fixes = 0
        for path in files:
            result = rules_zh.audit(book.parse_prose(path.read_text(encoding="utf-8-sig")))
            flagged += bool(result)
            fixes += sum(1 for item in result if item["level"] == "FIX")
        self.assertGreaterEqual(flagged, len(files) - 1)
        self.assertGreaterEqual(fixes, 10)


class BookLevelTests(unittest.TestCase):
    def test_repeated_phrase_across_chinese_chapters(self):
        results = [{"chapter": f"Chapter {number}", "paragraphs": book.parse_prose("他推开那扇吱呀作响的木门，看见院子里落满了雪。")}
                   for number in (1, 2, 3)]
        self.assertTrue(book.repeated_phrases_zh(results, set()))


if __name__ == "__main__":
    unittest.main()
