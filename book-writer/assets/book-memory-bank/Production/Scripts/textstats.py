#!/usr/bin/env python3
"""Language-aware text statistics for Book Tools. Standard library only.

book.py measures a manuscript in the unit its language actually uses: words
for Latin scripts, characters (字) for Chinese. These helpers also split
sentences and dialogue the way Chinese punctuation works, and report which
language a text is in, so a check built for English is never applied to
Chinese text and then reported as a clean result.
"""

import re

# Han ideographs: Unified, Extension A, Extensions B-F, Compatibility
# Ideographs and Compatibility Supplement. Kana and Hangul are left out on
# purpose, so Japanese and Korean text is not counted as Chinese.
_HAN = (
    "\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff"
    "\U00020000-\U0002ebef\U00030000-\U0003134f\U0002f800-\U0002fa1f"
)
HAN = re.compile("[" + _HAN + "]")
KANA = re.compile("[\u3040-\u30ff\uff66-\uff9f]")
HANGUL = re.compile("[\uac00-\ud7af\u1100-\u11ff\u3130-\u318f]")
LATIN = re.compile(r"[A-Za-z\u00c0-\u024f]")

# Full-width forms, CJK symbols and punctuation, and the marks Chinese shares
# with Latin: quotes, dashes, ellipsis and the middle dot.
CJK_PUNCT = re.compile(
    "[\u3000-\u303f\uff00-\uffef\u2013\u2014\u2018\u2019\u201c\u201d\u2026\u00b7]"
)

# A word in the Latin sense: book.py's pattern with Han characters removed.
WORD = re.compile("[^\\W\\d_" + _HAN + "]+(?:['’-][^\\W\\d_" + _HAN + "]+)*")

# Technical text carries inline code, links and paths. They are markup or data,
# not prose, so audit and proofread blank them instead of flagging their punctuation.
_INLINE_CODE = re.compile(r"`+[^`\n]*`+")
_URL = re.compile(r"(?:https?://|ftp://|www\.)[^\s<>()\[\]\"'，。；、）】]+")
_PATH = re.compile(r"(?<!\w)(?:[A-Za-z]:\\[^\s]+|/(?:[A-Za-z0-9._-]+/)+[^\s，。；：！？、）】]+)")


def mask_inline(text):
    """Blank inline code, URLs and filesystem paths while keeping line numbers and length."""
    def blank(match):
        return re.sub(r"[^\n]", " ", match.group(0))
    text = _INLINE_CODE.sub(blank, text)
    text = _URL.sub(blank, text)
    return _PATH.sub(blank, text)

ABBREVIATIONS = re.compile(r"\b(Mr|Mrs|Ms|Dr|Prof|St|Sr|Jr|vs|etc)\.")
_PLACEHOLDER = "\x00"
_SENTENCE = re.compile("[^.!?…。！？；]+(?:[.!?…。！？；]+[\"”’')」』）】》]*|$)")

_OPEN = {"\u201c": "\u201d", "「": "」", "『": "』"}
_CLOSE = {"\u201d", "」", "』"}
_SINGLE = re.compile(r"(?:(?<=^)|(?<=[\s(]))[‘'](?=\S).+?[’'](?=[\s.,!?;:)]|$)", re.S)

_DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
           "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
_UNITS = {"十": 10, "百": 100, "千": 1000, "万": 10000}


def han_count(text):
    """Number of Han characters, including the rare ones in the extension blocks."""
    return len(HAN.findall(text))


def units(text):
    """Length in the unit a reader would quote: Han characters, CJK punctuation and Latin words."""
    return han_count(text) + len(CJK_PUNCT.findall(text)) + len(WORD.findall(text))


def language(text):
    """'zh', 'ja', 'ko', or 'en' for Latin script and anything else."""
    han = len(HAN.findall(text))
    kana = len(KANA.findall(text))
    hangul = len(HANGUL.findall(text))
    latin = len(LATIN.findall(text))
    visible = han + kana + hangul + latin
    if not visible:
        return "en"
    if kana and kana * 4 >= han:
        return "ja"
    if hangul * 5 >= visible:
        return "ko"
    if han * 10 >= visible * 3:
        return "zh"
    return "en"


def sentences(text):
    """Sentences as a reader counts them: English stops at . ! ? … and Chinese at 。！？；… too."""
    protected = ABBREVIATIONS.sub(lambda match: match.group(1) + _PLACEHOLDER, text)
    found = _SENTENCE.findall(protected)
    return [item.strip().replace(_PLACEHOLDER, ".") for item in found
            if WORD.search(item) or HAN.search(item)]


def dialogue_spans(text):
    """Character spans of quoted speech, with nested quotes merged into one span."""
    spans, stack = [], []
    for index, char in enumerate(text):
        if char in _OPEN:
            stack.append((index, char))
        elif char in _CLOSE:
            if stack and _OPEN[stack[-1][1]] == char:
                start, _ = stack.pop()
                spans.append((start, index + 1))
        elif char == '"':
            if stack and stack[-1][1] == '"':
                start, _ = stack.pop()
                spans.append((start, index + 1))
            else:
                stack.append((index, '"'))
    spans += [(start, len(text)) for start, _ in stack]
    merged = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def split_dialogue(text):
    """Returns narration and dialogue as same-length strings, blanking the other.

    Recognises “ ”, 「 」, 『 』 and straight quotes, including quotes nested
    inside quotes. Falls back to single quotes when nothing else is quoted.
    """
    spans = dialogue_spans(text)
    if not spans:
        spans = [match.span() for match in _SINGLE.finditer(text)]

    def blank(segment):
        return re.sub(r"[^\n]", " ", segment)

    narration, dialogue, cursor = [], [], 0
    for begin, end in spans:
        narration += [text[cursor:begin], blank(text[begin:end])]
        dialogue += [blank(text[cursor:begin]), text[begin:end]]
        cursor = end
    narration.append(text[cursor:])
    dialogue.append(blank(text[cursor:]))
    return "".join(narration), "".join(dialogue)


def chinese_number(text):
    """123 from '一百二十三'; None when the text is not a Chinese numeral."""
    if not text:
        return None
    total = section = number = 0
    for char in text:
        if char in _DIGITS:
            if number:
                return None  # two digits in a row, such as 一二, is not a numeral
            number = _DIGITS[char]
        elif char in _UNITS:
            unit = _UNITS[char]
            if unit == 10000:
                total += (section + number) * unit
                section = number = 0
            else:
                section += (number or 1) * unit
                number = 0
        else:
            return None
    return total + section + number
