#!/usr/bin/env python3
"""Tests the language-aware text statistics. Uses only the standard library."""

import importlib.util
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MODULE = REPO / "book-writer" / "assets" / "book-memory-bank" / "Production" / "Scripts" / "textstats.py"

sys.dont_write_bytecode = True  # keep the template folder free of caches
spec = importlib.util.spec_from_file_location("textstats", MODULE)
textstats = importlib.util.module_from_spec(spec)
spec.loader.exec_module(textstats)

ZH = ("他不是不想说，而是不知道该怎么说。她抬起头，眼中闪过一丝不易察觉的悲伤。"
      "“你到底在想什么？”她问。空气仿佛凝固了。")
EN = ("Tomas carried the crate up from the harbor before the rain came in. His brother had left the van "
      "running, which cost money they did not have, so he reached through the window and turned it off.")


class UnitTests(unittest.TestCase):
    def test_chinese_is_counted_in_characters(self):
        self.assertEqual(textstats.han_count(ZH), 48)
        self.assertEqual(textstats.units(ZH), 57)  # 48 Han characters, 9 punctuation marks, no Latin words

    def test_english_is_counted_in_words(self):
        self.assertEqual(textstats.units(EN), 37)

    def test_mixed_text_counts_both(self):
        self.assertEqual(textstats.units("他用 Python 写了一个脚本。"), 8 + 1 + 1)  # 8 Han, 1 mark, 1 Latin word

    def test_rare_han_characters_are_counted(self):
        self.assertEqual(textstats.han_count("𠮷野家"), 3)  # U+20BB7 lives in Extension B

    def test_kana_and_hangul_are_not_han(self):
        self.assertEqual(textstats.han_count("彼は"), 1)
        self.assertEqual(textstats.han_count("한글"), 0)


class LanguageTests(unittest.TestCase):
    def test_languages(self):
        self.assertEqual(textstats.language(ZH), "zh")
        self.assertEqual(textstats.language(EN), "en")
        self.assertEqual(textstats.language("彼は言った。「こんにちは」これはテストです。"), "ja")
        self.assertEqual(textstats.language("그는 말했다. 안녕하세요."), "ko")

    def test_chinese_with_english_words_is_still_chinese(self):
        self.assertEqual(textstats.language("他用 Python 写了一个脚本，然后运行 npm test。"), "zh")

    def test_empty_text_defaults_to_english(self):
        self.assertEqual(textstats.language(""), "en")
        self.assertEqual(textstats.language("   \n"), "en")


class SentenceTests(unittest.TestCase):
    def test_chinese_sentences(self):
        self.assertEqual(len(textstats.sentences(ZH)), 5)

    def test_english_sentences_are_unchanged(self):
        self.assertEqual(textstats.sentences("Mr. Smith went to Dr. Lee. He waited."),
                         ["Mr. Smith went to Dr. Lee.", "He waited."])

    def test_middle_dot_in_a_name_survives(self):
        self.assertEqual(textstats.sentences("卡尔·马克思说。"), ["卡尔·马克思说。"])

    def test_ellipsis_and_closing_quote_stay_with_the_sentence(self):
        self.assertEqual(textstats.sentences("他停住了……然后说：“好。”"), ["他停住了……", "然后说：“好。”"])

    def test_semicolon_ends_a_chinese_sentence_but_comma_does_not(self):
        self.assertEqual(len(textstats.sentences("他来了；她走了，然后笑了。")), 2)


class DialogueTests(unittest.TestCase):
    def test_corner_quotes_are_dialogue(self):
        narration, dialogue = textstats.split_dialogue("「你来了。」她说。")
        self.assertEqual(dialogue.strip(), "「你来了。」")
        self.assertEqual(narration.strip(), "她说。")

    def test_nested_quotes_are_one_span(self):
        _, dialogue = textstats.split_dialogue("他说：“我告诉她「不行」。”")
        self.assertEqual(dialogue.strip(), "“我告诉她「不行」。”")

    def test_masks_have_the_same_length_as_the_text(self):
        text = "他说：“好。”她笑了。"
        narration, dialogue = textstats.split_dialogue(text)
        self.assertEqual(len(narration), len(text))
        self.assertEqual(len(dialogue), len(text))

    def test_straight_quotes_still_work(self):
        _, dialogue = textstats.split_dialogue('"This intricate tapestry is pivotal," the consultant said.')
        self.assertIn("intricate tapestry", dialogue)

    def test_single_quotes_are_the_fallback(self):
        _, dialogue = textstats.split_dialogue("He said 'not now' and left.")
        self.assertEqual(dialogue.strip(), "'not now'")


class NumberTests(unittest.TestCase):
    def test_chinese_numerals(self):
        for text, number in (("十", 10), ("十二", 12), ("二十三", 23), ("一百零五", 105),
                             ("一千二百三十四", 1234), ("一万二千", 12000), ("两", 2)):
            self.assertEqual(textstats.chinese_number(text), number, text)

    def test_non_numerals_are_rejected(self):
        for text in ("一二", "二〇二四", "abc", ""):
            self.assertIsNone(textstats.chinese_number(text), text)


if __name__ == "__main__":
    unittest.main()
