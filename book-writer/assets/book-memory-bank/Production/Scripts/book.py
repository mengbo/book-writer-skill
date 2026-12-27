#!/usr/bin/env python3
"""Book Tools: one command for checking and exporting a book.

    python3 book-memory-bank/Production/Scripts/book.py check

Commands:
    doctor               Show what is set up and what is optional
    check                Run the prose audit, continuity check, and research check
    audit [chapters]     Find AI-sounding patterns (for example: audit 3 7)
    voice FILE [FILE]    Learn the author's style from their own writing
    continuity           Check the story against the continuity ledger
    proofread            Check Chinese copy-editing basics (punctuation, brackets, typos)
    status               Project health check (core files, outlines, summaries, research flags)
    context CHAPTER      Assemble a token-budgeted context pack for one chapter
    lint                 Run Vale and Harper if they are installed
    export [docx|epub|pdf|all] [--draft]   Build the finished book

Needs only Python 3.8+. Reading commands never change a chapter.
Pattern lists are adapted from open-source projects credited in
THIRD_PARTY_NOTICES.md.
"""

import argparse
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True  # local imports must not leave a __pycache__ in the author's project
import context_pack
import ledger
import rules_zh
import textstats
import zh_lint

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT = SCRIPT_DIR.parents[2]
CHAPTERS = PROJECT / "Chapters"
BANK = PROJECT / "book-memory-bank"
MANUSCRIPT = PROJECT / "Manuscript"
RESEARCH = PROJECT / "Research"
BASELINE = BANK / "Style" / "voice_baseline.json"
IGNORE = BANK / "Style" / "audit_ignore.txt"
LEDGER = BANK / "Core" / "continuity_ledger.md"
FLAG = "[NEED RESEARCH"

# Languages the audit has a rule set for. A chapter in any other language is
# reported as not checked, never as clean.
RULE_LANGUAGES = {"en", "zh"}
UNIT_LABEL = {"en": "words", "zh": "字", "ja": "字", "ko": "字"}
LANGUAGE_NAME = {"en": "English", "zh": "中文", "ja": "日本語", "ko": "한국어"}
MIN_SAMPLE_UNITS = {"en": 300, "zh": 800, "ja": 800, "ko": 800}
GOOD_SAMPLE_UNITS = {"en": 1500, "zh": 3000, "ja": 3000, "ko": 3000}
CJK_FONT_CANDIDATES = (
    "Noto Serif CJK SC", "Source Han Serif SC", "Source Han Serif CN", "思源宋体",
    "Songti SC", "STSong", "SimSun", "NSimSun", "Noto Serif CJK TC", "Noto Serif CJK JP",
)
TRIM_PRESETS = {"32k": "130x184mm", "32k-large": "140x203mm", "16k": "185x260mm",
                "16k-alt": "170x228mm", "a5": "148x210mm", "a4": "210x297mm"}

# Latin-script words, for the English-only checks further down. Chinese text is
# counted per character in textstats.units().
WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")


# ---------------------------------------------------------------- Chapters

RETIRED = re.compile(
    r"^(old|draft|backup|bak|copy|wip|archive|prev|previous|v\d+|rev\d*"
    r"|旧稿|旧版|草稿|备份|副本|存档|归档|废弃)([\s_.-]*\d+)?$"
)
CHINESE_NUMERAL = "零〇一二两三四五六七八九十百千万"
# A Chinese-looking chapter name that still does not parse is reported, never skipped.
CJK_CHAPTER = re.compile(
    "^(?:第[零〇一二两三四五六七八九十百千万\\d]+[章回节]|序章|序言|楔子|尾声|后记|终章|间章|幕间|插章)"
)
PROLOGUE_PATTERNS = (r"^prologue(.*)$", r"^(?:序章|序言|楔子|序)(.*)$")
EPILOGUE_PATTERNS = (r"^epilogue(.*)$", r"^(?:尾声|后记|终章|尾章|结局)(.*)$")
CHAPTER_PATTERNS = (r"^chapter[\s_.-]*(\d+)(.*)$", r"^第\s*(\d+)\s*[章回](.*)$")
CHAPTER_CN_PATTERN = "^第([" + CHINESE_NUMERAL + "]+)[章回](.*)$"
INTERLUDE_PATTERNS = (r"^interlude[\s_.-]*(\d+)(.*)$", r"^(?:间章|幕间|插章)[\s_.-]*(\d+)(.*)$")
INTERLUDE_CN_PATTERN = "^(?:间章|幕间|插章)[\\s_.-]*([" + CHINESE_NUMERAL + "]+)(.*)$"
NONE_REFERENCES = {"-", "—", "–", "none", "n/a", "tbd", "open", "无", "未", "待定", "未定", "暂无"}


class BookError(Exception):
    """A problem the author can fix, reported without a traceback."""


def chapter_key(stem):
    name = stem.lower()
    key, rest = None, None
    for pattern in PROLOGUE_PATTERNS:
        match = re.match(pattern, name)
        if match:
            key, rest = (0, 0, 0), match.group(1)
            break
    if key is None:
        for pattern in EPILOGUE_PATTERNS:
            match = re.match(pattern, name)
            if match:
                key, rest = (2, 0, 0), match.group(1)
                break
    if key is None:
        for pattern in CHAPTER_PATTERNS:
            match = re.match(pattern, name)
            if match:
                key, rest = (1, int(match.group(1)), 0), match.group(2)
                break
    if key is None:
        match = re.match(CHAPTER_CN_PATTERN, name)
        if match:
            number = textstats.chinese_number(match.group(1))
            if number:
                key, rest = (1, number, 0), match.group(2)
    if key is None:
        for pattern in INTERLUDE_PATTERNS:
            match = re.match(pattern, name)
            if match:
                key, rest = (1, int(match.group(1)), 1), match.group(2)
                break
    if key is None:
        match = re.match(INTERLUDE_CN_PATTERN, name)
        if match:
            number = textstats.chinese_number(match.group(1))
            if number:
                key, rest = (1, number, 1), match.group(2)
    if key is None:
        return None
    rest = re.sub(r"[()]", " ", rest).strip(" \t_.-\u3000·")
    return "retired" if RETIRED.match(rest) else key


def canonical_stem(stem):
    """The ASCII file stem for a chapter key: 第一章.md -> Chapter01.md."""
    key = chapter_key(stem)
    if key is None or key == "retired":
        return stem
    section, number, order = key
    if section == 0:
        return "Prologue"
    if section == 2:
        return "Epilogue"
    return f"Interlude{number:02d}" if order else f"Chapter{number:02d}"


def label(key):
    section, number, order = key
    if section == 0:
        return "Prologue"
    if section == 2:
        return "Epilogue"
    return f"Interlude {number}" if order else f"Chapter {number}"


def zh_label(key):
    section, number, order = key
    if section == 0:
        return "序章"
    if section == 2:
        return "尾声"
    return f"间章 {number}" if order else f"第 {number} 章"


WEBNOVEL_WORDS = ("网络小说", "网文", "连载", "爽文", "玄幻", "仙侠", "武侠", "古风", "古言", "宫斗", "系统流", "高武", "热血")
GUFOER_WORDS = ("仙侠", "武侠", "古风", "古言", "宫斗", "历史")
REXUE_WORDS = ("热血", "爽文", "玄幻", "高武", "系统")


def genre_profile():
    """Rule profile from the brief's Genre field: default, webnovel, gufeng or rexue."""
    genre = (brief_field("Genre") or "").lower()
    if not genre or not any(word in genre for word in WEBNOVEL_WORDS):
        return "default"
    if any(word in genre for word in GUFOER_WORDS):
        return "gufeng"
    if any(word in genre for word in REXUE_WORDS):
        return "rexue"
    return "webnovel"


def parse_reference(text):
    text = (text or "").strip().lower().strip("*")
    if not text or text in NONE_REFERENCES:
        return None
    if text.startswith("prologue") or re.match(r"^(?:序章|序言|楔子|序)", text):
        return (0, 0, 0)
    if text.startswith("epilogue") or re.match(r"^(?:尾声|后记|终章|结局|尾章)", text):
        return (2, 0, 0)
    match = re.match(r"^interlude\s*(\d+)", text) or re.match(r"^(?:间章|幕间|插章)\s*(\d+)", text)
    if match:
        return (1, int(match.group(1)), 1)
    match = re.match(r"^第\s*(\d+)\s*[章回节]", text)
    if match:
        return (1, int(match.group(1)), 0)
    match = re.match(r"^第([零〇一二两三四五六七八九十百千万]+)[章回节]", text)
    if match:
        number = textstats.chinese_number(match.group(1))
        if number:
            return (1, number, 0)
    match = re.match(r"^(?:chapter|ch\.?)?\s*(\d+)", text)
    if match:
        return (1, int(match.group(1)), 0)
    return None


def book_chapters():
    if not CHAPTERS.is_dir():
        raise BookError(f"No Chapters folder found at {CHAPTERS}")
    found, unreadable = {}, []
    for path in sorted(CHAPTERS.glob("*.md")):
        key = chapter_key(path.stem)
        if key is None:
            if CJK_CHAPTER.match(path.stem):
                unreadable.append(path.name)
            continue
        if key == "retired":
            continue
        if key in found:
            raise BookError(f"Two files claim {label(key)}: {found[key].name} and {path.name}")
        found[key] = path
    if unreadable:
        raise BookError("These chapter file names are not recognised: " + ", ".join(unreadable) +
                        ". Use names like Chapter01.md / 第一章.md, Prologue.md / 序章.md,"
                        " Interlude01.md / 间章01.md, or Epilogue.md / 尾声.md.")
    return dict(sorted(found.items()))


def read_text(path):
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise BookError(f"{path.name} is not UTF-8 text. Save it as UTF-8 and try again.")
    except OSError as error:
        raise BookError(f"Cannot read {path}: {error.strerror}")


def select_chapters(requests):
    chapters = book_chapters()
    if not requests:
        return chapters
    chosen = {}
    for request in requests:
        key = parse_reference(request)
        if key not in chapters:
            raise BookError(f"Could not find chapter '{request}'")
        chosen[key] = chapters[key]
    return dict(sorted(chosen.items()))


# ---------------------------------------------------------------- Parsing prose


class Paragraph:
    def __init__(self, line, text, ends_scene=False):
        self.line = line
        self.text = text
        self.ends_scene = ends_scene
        self.narration, self.dialogue = split_dialogue(text)

    def line_at(self, position):
        return self.line + self.text.count("\n", 0, position)


def split_dialogue(text):
    """Returns narration and dialogue as same-length strings, blanking the other."""
    return textstats.split_dialogue(text)


def parse_prose(text):
    text = re.sub(r"<!--.*?-->", lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)
    lines = text.splitlines()
    index = 0
    if lines and lines[0].strip() == "---" and len(lines) > 1 and re.match(r"^[\w-]+:", lines[1]):
        index = 1
        while index < len(lines) and lines[index].strip() not in {"---", "..."}:
            index += 1
        index += 1

    paragraphs, buffer, start, fence = [], [], 0, None

    def flush(ends_scene=False):
        nonlocal buffer
        if buffer:
            body = "\n".join(buffer)
            body = re.sub(r"\*", " ", body)
            body = re.sub(r"(?<!\w)_|_(?!\w)", " ", body)
            paragraphs.append(Paragraph(start, body))
            buffer = []
        if ends_scene and paragraphs:
            paragraphs[-1].ends_scene = True

    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        number = index + 1
        index += 1
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if fence:
            if marker and marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence) and not marker.group(2).strip():
                fence = None
        elif marker:
            flush()
            fence = marker.group(1)
        elif re.fullmatch(r"-{3,}|\*{3,}|_{3,}", stripped):
            flush(ends_scene=True)
        elif not stripped or stripped.startswith(("#", "|", "<")):
            flush()
        else:
            if not buffer:
                start = number
            buffer.append(re.sub(r"^\s*>\s?", "", line))
    flush(ends_scene=True)
    return paragraphs


def word_count(text):
    """Words for Latin scripts, characters (字) for Chinese. See textstats.units."""
    return textstats.units(text)


def sentences(text):
    return textstats.sentences(text)


def snippet(text, begin, end, width=42):
    left = max(0, begin - width)
    right = min(len(text), end + width)
    body = re.sub(r"\s+", " ", text[left:right]).strip()
    return ("..." if left else "") + body + ("..." if right < len(text) else "")


# ---------------------------------------------------------------- Audit rules


class Rule:
    def __init__(self, id, title, pattern, scope, limit, fix):
        self.id, self.title, self.scope, self.limit, self.fix = id, title, scope, limit, fix
        self.regex = re.compile(pattern, re.IGNORECASE | re.MULTILINE)


BODY_CUES = (
    r"jaw (?:clenched|tightened|set)|fists? clenched|chest tightened|stomach (?:dropped|twisted|churned)"
    r"|heart (?:pounded|hammered|raced)|breath (?:hitched|caught)|throat tightened"
    r"|a chill (?:ran|crept)|hands trembled|eyes widened|expression darkened|furrowed brow"
    r"|squared (?:his|her|their) shoulders|smile (?:didn['’]t|did not) reach|something cold (?:settled|crawled|spread)"
    r"|a wave of \w+ washed|a pang of|a flicker of|the ghost of a smile|breath (?:he|she|they|I) (?:didn['’]t|hadn['’]t)"
)

# Counted per 1,000 words, then compared with the author's own rate when known.
RATE_RULES = [
    Rule("em_dash", "Em dashes in narration", r"—|(?<=\w)--(?=\w)|\s--\s|(?<=\w) – (?=\w)", "narration", 0,
         "Use a period, comma, or colon, or rewrite the sentence."),
    Rule("dialogue_dash", "Em dashes inside dialogue", r"—(?=\s*[^\W\d_]{2,})", "dialogue", 0,
         "Keep dashes for a speaker being cut off. Rewrite other uses."),
    Rule("not_x_but_y", "'Not X but Y' constructions",
         r"\bnot\b[^.!?\n]{1,45},\s*but\b|\bnot (?:just|only|merely|simply)\b"
         r"|\b(?:wasn['’]t|isn['’]t|weren['’]t)\b[^.!?\n]{1,40}[.;]\s+(?:it|he|she|they) (?:was|were|is)\b",
         "narration", 1.5, "State the true thing directly unless the reader really believed X."),
    Rule("tricolon", "Lists of three", r"\b[^\W\d_]+, [^\W\d_]+,? and [^\W\d_]+\b", "narration", 3,
         "Try two items, four items, or the single strongest one."),
    Rule("participle_tail", "Significance tails (', reflecting...')",
         r",\s(?:reflecting|highlighting|underscoring|mirroring|emphasizing|emphasising|echoing|signaling|signalling|symbolizing|symbolising)\b",
         "narration", 1, "End the sentence earlier and let the image work."),
    Rule("un_adjective", "'Unspoken, unreadable' adjectives",
         r"\bun(?:spoken|nameable|readable|deniable|bidden|mistakable|flinching|settling)\b", "narration", 1,
         "Name what the POV character actually saw."),
    Rule("kind_of", "'The kind of X that' framing", r"\bthe (?:kind|sort|type) of \w+ (?:that|who|which)\b", "narration", 1,
         "Name the specific thing."),
    Rule("body_cliche", "Stock body reactions", BODY_CUES, "narration", 2,
         "Use an action specific to this character, or just name the emotion plainly."),
    Rule("silence_cliche", "'Hung in the air' phrases",
         r"\b(?:hung|sat|lingered) (?:in the air|between them)\b|\bsilence (?:stretched|hung|settled)\b|\bthe air was thick\b|\blanded like\b",
         "narration", 0.5, "Go straight to the next thing anyone did or said."),
    Rule("beat_cliche", "'A beat' and 'something shifted' phrases",
         r"\ba beat passed\b|\bfor a beat\b|\bsomething (?:shifted|flickered)\b|\blet out a (?:breath|sigh)\b|\bfor what felt like\b|\bthe moment stretched\b",
         "narration", 0.5, "Show the specific change, or cut the pause."),
    Rule("gerund_realization", "'Watching him, she realized' openers",
         r"(?:^|[.!?]\s+)(?:Watching|Turning|Standing|Looking|Sitting|Staring|Listening|Holding|Walking)\b[^,.\n]{0,40},\s(?:he|she|they|I)\s(?:realized|realised|wondered|thought|understood|knew|felt)\b",
         "narration", 0.5, "Make the action its own sentence, or cut the thought."),
    Rule("ai_vocabulary", "Overused AI words",
         r"\b(?:delve[sd]?|delving|tapestry|testament|underscore[sd]?|pivotal|intricate|intricacies|meticulous(?:ly)?"
         r"|showcas(?:e|es|ed|ing)|fostering|leverag(?:e|es|ed|ing)|interplay|bolstered|garner(?:ed|s)?|navigat(?:e|ing) the complexities)\b",
         "narration", 0.5, "Use the plain word a person would say."),
    Rule("fancy_tag", "Fancy dialogue tags",
         r"[\"”]\s*,?\s*(?:he|she|they|I|[A-Z]\w+)\s(?:murmured|breathed|exhaled|rasped|mused|pondered|intoned|purred)\b",
         "all", 1.5, "Use 'said', an action beat, or no tag."),
    Rule("adverb_tag", "Adverbs on dialogue tags",
         r"[\"”]\s*,?\s*(?:he|she|they|I|[A-Z]\w+)\s(?:said|asked|replied|whispered|muttered)\s\w+ly\b", "all", 0.5,
         "Let the line or an action carry the tone."),
    Rule("therapy_speak", "Therapy-speak in dialogue",
         r"\bwhat I['’]m hearing\b|\bthat['’]s valid\b|\bhold space\b|\bI need you to hear\b|\bprocess(?:ing)? (?:this|that)\b|\bI appreciate you\b",
         "dialogue", 0.5, "Let people deflect, misread, or change the subject."),
    Rule("filter_words", "Filter words",
         r"\b(?:noticed|realized|realised|wondered|seemed|sensed|observed)\b", "narration", 8,
         "Show the thing directly instead of the character perceiving it."),
    Rule("intensifiers", "Empty intensifiers",
         r"\b(?:very|really|quite|actually|basically|literally|simply|totally|extremely|incredibly|truly|suddenly|somehow)\b",
         "narration", 8, "Cut the word or choose a stronger one."),
]

# Worth reading every time they appear.
ALWAYS_RULES = [
    Rule("chatbot", "Chatbot text left in the book",
         r"\bgreat question\b|\bI hope this helps\b|\blet me know if\b|\bhere(?:'|’| i)s? the (?:revised|updated|next|rewritten)\b|\bas an AI\b|\bin this (?:scene|chapter),",
         "narration", 0, "Delete it."),
    Rule("scaffolding", "Planning notes left in the book",
         r"\[(?:beat|turn|end here|todo|insert[^\]]*)\]|\bTODO\b|\binciting incident\b|\bcharacter arc\b|\brising tension\b",
         "narration", 0, "Delete it, or turn it into story."),
    Rule("explained_subtext", "Narrator explains the subtext",
         r"\bwhat (?:she|he|they) meant was\b|\b(?:she|he) was really saying\b|\bthey were really saying\b|\bit was (?:her|his|their) way of\b|\ba gesture that meant\b|\bas close as (?:she|he|they) (?:came|would come) to\b",
         "narration", 0, "Cut the explanation and trust the action."),
    Rule("theme_statement", "Theme stated outright",
         r"\b(?:she|he|they|I) (?:understood|realized|realised|knew),? (?:finally,? |at last,? |now,? |then,? )?that\b[^.!?\n]{0,80}\b(?:grief|love|forgiveness|memory|truth|home|loss|hope)\b"
         r"|\b(?:grief|love|forgiveness|memory|truth|loss|hope) (?:was|is) (?:not|never|a kind of|something)\b",
         "narration", 0, "Replace the idea with a concrete moment."),
    Rule("label_on_cue", "Emotion named right after a body cue",
         r"\b(?:jaw|chest|stomach|throat|breath|heart)\b[^.\n]{0,60}\.\s+[^.\n]{0,40}\b(?:anger|angry|fear|afraid|grief|relief|shame|panic|dread|rage)\b",
         "narration", 0, "Keep one half: the action or the plain emotion."),
    Rule("as_you_know", "'As you know' exposition",
         r"\bas you (?:know|remember|recall|well know)\b|\bneed I remind you\b|\byou['’]ll recall\b", "dialogue", 0,
         "Give one character a real reason not to know, or move it to narration."),
]

WISDOM_CLOSER = re.compile(
    r"\b(?:for now|would have to be enough|would have to do|maybe that was (?:enough|the point)|and that was enough|it was a start|understood now|knew then)\b[^.!?]{0,12}[.!?\"”]*\s*$",
    re.IGNORECASE,
)
DEFAULT_NAMES = re.compile(r"\b(Elara|Elias|Kael|Kaelen|Seraphina|Lyra|Aris|Thorne|Voss|Blackwood|Eldora)\b")
STOPWORDS = set(
    "a an and are as at be but by for from had has have he her his i if in into is it its me my no not of on or our "
    "she so than that the their them then there they this to up was we were what when which who will with would you".split()
)
RATE_RULE_IDS = {rule.id for rule in RATE_RULES}


def audit_ignores():
    if not IGNORE.is_file():
        return set()
    entries = set()
    for line in read_text(IGNORE).splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            entries.add(line.lower())
    return entries


def load_baseline():
    if not BASELINE.is_file():
        return None
    try:
        data = json.loads(read_text(BASELINE))
    except ValueError:
        raise BookError(f"{BASELINE.name} is damaged. Run the voice command again.")
    return data if isinstance(data.get("rates"), dict) else None


def rate_limit(rule, baseline):
    if not baseline or rule.id not in baseline["rates"]:
        return rule.limit
    author = baseline["rates"][rule.id] * 1.25
    return round(max(author, rule.limit * 0.5), 2)


def scoped(paragraph, scope):
    return {"narration": paragraph.narration, "dialogue": paragraph.dialogue, "all": paragraph.text}[scope]


def collect(rule, paragraphs):
    hits = []
    for paragraph in paragraphs:
        text = scoped(paragraph, rule.scope)
        for match in rule.regex.finditer(text):
            hits.append({"line": paragraph.line_at(match.start()),
                         "quote": snippet(paragraph.text, match.start(), match.end())})
    return hits


def measure_rates(paragraphs, language="en"):
    if language == "zh":
        return rules_zh.rates(paragraphs)
    words = sum(word_count(item.text) for item in paragraphs) or 1
    return {rule.id: round(len(collect(rule, paragraphs)) * 1000 / words, 2) for rule in RATE_RULES}


def sentence_variation(paragraphs):
    lengths = [word_count(item) for paragraph in paragraphs for item in sentences(paragraph.text)]
    if len(lengths) < 20 or not statistics.mean(lengths):
        return None
    return round(statistics.pstdev(lengths) / statistics.mean(lengths), 2)


def audit_chapter(key, path, baseline, ignores):
    paragraphs = parse_prose(read_text(path))
    words = sum(word_count(item.text) for item in paragraphs)
    language = textstats.language("\n".join(item.text for item in paragraphs))
    findings = []
    if language == "zh":
        findings = rules_zh.audit(paragraphs, baseline, ignores, genre_profile())
        return {"chapter": label(key), "display": zh_label(key), "words": words, "language": language,
                "findings": findings, "paragraphs": paragraphs}
    if language not in RULE_LANGUAGES:
        # English rules on other scripts give false hits and false clean bills.
        return {"chapter": label(key), "words": words, "language": language, "findings": findings,
                "paragraphs": paragraphs}
    per_thousand = 1000 / (words or 1)

    def add(rule_id, level, title, count, detail, fix, hits):
        if rule_id not in ignores:
            findings.append({"rule": rule_id, "level": level, "title": title, "count": count,
                             "detail": detail, "fix": fix, "hits": hits})

    for rule in ALWAYS_RULES:
        hits = collect(rule, paragraphs)
        if hits:
            add(rule.id, "FIX", rule.title, len(hits), f"{len(hits)} found", rule.fix, hits)

    for rule in RATE_RULES:
        hits = collect(rule, paragraphs)
        if not hits:
            continue
        rate = len(hits) * per_thousand
        limit = rate_limit(rule, baseline)
        if rate <= limit:
            continue
        level = "FIX" if limit == 0 or rate > limit * 2 else "REVIEW"
        source = "your usual rate" if baseline and rule.id in baseline["rates"] else "limit"
        add(rule.id, level, rule.title, len(hits), f"{rate:.1f} per 1,000 words ({source}: {limit:g})", rule.fix, hits)

    closers = []
    for paragraph in paragraphs:
        if paragraph.ends_scene and WISDOM_CLOSER.search(paragraph.narration.rstrip()):
            last = len(paragraph.text.rstrip())
            closers.append({"line": paragraph.line_at(max(last - 1, 0)), "quote": snippet(paragraph.text, max(last - 40, 0), last)})
    if closers:
        add("wisdom_closer", "FIX", "Scene ends on a wisdom line", len(closers), f"{len(closers)} found",
            "End on the last concrete action or image.", closers)

    variation = sentence_variation(paragraphs)
    floor = 0.35
    if baseline and baseline.get("sentence_variation"):
        floor = round(min(baseline["sentence_variation"] * 0.75, 0.45), 2)
    if variation is not None and variation < floor:
        add("rhythm", "REVIEW", "Sentence lengths are too even", 1, f"variation {variation} (aim for {floor}+)",
            "Let one sentence run long and cut another short. Do not make every sentence a fragment.", [])

    runs = []
    openers = []
    for paragraph in paragraphs:
        for item in sentences(paragraph.text):
            tokens = [word.lower() for word in WORD.findall(item)]
            openers.append((" ".join(tokens[:2]), paragraph.line))
    index = 0
    while index + 2 < len(openers):
        if openers[index][0] and openers[index][0] == openers[index + 1][0] == openers[index + 2][0]:
            runs.append({"line": openers[index][1], "quote": f"Three sentences open with '{openers[index][0]}'"})
            index += 3
        else:
            index += 1
    if len(runs) > 1:
        add("anaphora", "REVIEW", "Repeated sentence openings", len(runs), f"{len(runs)} runs",
            "Keep one deliberate run per chapter and vary the rest.", runs)

    return {"chapter": label(key), "display": label(key), "words": words, "language": language,
            "findings": findings, "paragraphs": paragraphs}


def repeated_phrases(chapters, ignores, size=5, min_chapters=3):
    if "repeated_phrase" in ignores:
        return []
    seen = defaultdict(set)
    for result in chapters:
        for paragraph in result["paragraphs"]:
            for sentence in sentences(paragraph.narration):
                tokens = [word.lower() for word in WORD.findall(sentence)]
                for index in range(len(tokens) - size + 1):
                    phrase = tokens[index:index + size]
                    if sum(word not in STOPWORDS for word in phrase) >= 3:
                        seen[" ".join(phrase)].add(result["chapter"])
    repeated = {phrase: names for phrase, names in seen.items() if len(names) >= min_chapters}
    kept = []
    for phrase in sorted(repeated, key=lambda item: (-len(repeated[item]), item)):
        if not any(len(set(phrase.split()) & set(other.split())) >= 3 for other in kept):
            kept.append(phrase)
    return [(phrase, len(repeated[phrase])) for phrase in kept[:5]]


DEFAULT_NAMES_ZH = re.compile("林凡|叶凡|萧炎|林动|陈默|苏婉|林婉儿|顾沉|陆景深|慕容雪|林晚|苏晴|叶尘")
STOP_CHARS_ZH = set("的了是在我他她它们这那就也不和与而你有个上下中来看去说着过把被让给到得地很都又要会能可之其为以于所但只再才一没么什怎样吗吧呢啊")


def repeated_phrases_zh(chapters, ignores, size=6, min_chapters=3):
    if "repeated_phrase" in ignores:
        return []
    seen = defaultdict(set)
    for result in chapters:
        for paragraph in result["paragraphs"]:
            for sentence in sentences(paragraph.narration):
                chars = textstats.HAN.findall(sentence)
                for index in range(len(chars) - size + 1):
                    gram = "".join(chars[index:index + size])
                    if sum(1 for char in gram if char not in STOP_CHARS_ZH) >= 3:
                        seen[gram].add(result["chapter"])
    repeated = {gram: names for gram, names in seen.items() if len(names) >= min_chapters}
    kept = []
    for gram in sorted(repeated, key=lambda item: (-len(repeated[item]), item)):
        if not any(len(set(gram) & set(other)) >= 4 for other in kept):
            kept.append(gram)
    return [(gram, len(repeated[gram])) for gram in kept[:5]]


def book_findings(results, ignores):
    notes = []
    checked = [item for item in results if item["language"] in RULE_LANGUAGES]
    english = [item for item in checked if item["language"] == "en"]
    chinese = [item for item in checked if item["language"] == "zh"]
    if len(english) >= 4:
        lengths = [item["words"] for item in english]
        if statistics.mean(lengths):
            variation = statistics.pstdev(lengths) / statistics.mean(lengths)
            if variation < 0.2 and "chapter_length" not in ignores:
                notes.append("Chapters are all close to the same length. Real books usually vary more.")
        one_line = 0
        for item in english:
            if item["paragraphs"] and len(sentences(item["paragraphs"][-1].text)) == 1:
                one_line += 1
        if one_line / len(english) > 0.5 and "chapter_endings" not in ignores:
            notes.append(f"{one_line} of {len(english)} chapters end on a one-sentence paragraph. Vary the endings.")
    for phrase, count in repeated_phrases(english, ignores):
        notes.append(f"'{phrase}' appears in {count} chapters. Keep the strongest use.")
    names = Counter()
    for item in english:
        for paragraph in item["paragraphs"]:
            names.update(DEFAULT_NAMES.findall(paragraph.text))
    for name, _ in names.most_common():
        if name.lower() not in ignores:
            notes.append(f"'{name}' is a name AI models overuse. If you chose it, add it to audit_ignore.txt.")
    if len(chinese) >= 4:
        lengths = [item["words"] for item in chinese]
        if statistics.mean(lengths):
            variation = statistics.pstdev(lengths) / statistics.mean(lengths)
            if variation < 0.2 and "chapter_length" not in ignores:
                notes.append("各章长度几乎一样。真实的长篇通常长短有起伏。")
        one_line = 0
        for item in chinese:
            if item["paragraphs"] and len(sentences(item["paragraphs"][-1].text)) == 1:
                one_line += 1
        if one_line / len(chinese) > 0.5 and "chapter_endings" not in ignores:
            notes.append(f"{len(chinese)} 章里有 {one_line} 章以单句段收尾。换几种收法。")
    for gram, count in repeated_phrases_zh(chinese, ignores):
        notes.append(f"「{gram}」在 {count} 章里出现。保留最有力的一处。")
    names = Counter()
    for item in chinese:
        for paragraph in item["paragraphs"]:
            names.update(DEFAULT_NAMES_ZH.findall(paragraph.text))
    for name, _ in names.most_common():
        if name not in ignores:
            notes.append(f"「{name}」是模型爱用的名字。如果是你特意取的，把它加进 audit_ignore.txt。")
    return notes


def run_audit(requests):
    chapters = select_chapters(requests)
    if not chapters:
        raise BookError("No chapters found yet. Add a file such as Chapters/Chapter01.md.")
    baseline = load_baseline()
    ignores = audit_ignores()
    results = [audit_chapter(key, path, baseline, ignores) for key, path in chapters.items()]
    return results, book_findings(results, ignores), baseline


def unit_label(results):
    languages = {item["language"] for item in results}
    return UNIT_LABEL[next(iter(languages))] if len(languages) == 1 else "words/字"


def uncovered_message(language):
    if language == "zh":
        return "没有中文规则集，本次未做文风检查。"
    return f"No rule set for {LANGUAGE_NAME.get(language, language)}, so this chapter was not checked."


def render_audit(results, notes, baseline, show_all=False):
    words = sum(item["words"] for item in results)
    chinese = bool(results) and all(item["language"] == "zh" for item in results)
    fixes = sum(1 for item in results for finding in item["findings"] if finding["level"] == "FIX")
    reviews = sum(1 for item in results for finding in item["findings"] if finding["level"] == "REVIEW")
    unchecked = [item for item in results if item["language"] not in RULE_LANGUAGES]
    if chinese:
        out = [f"文风审计：{len(results)} 章，{words:,} 字",
               "这些只是供阅读的线索，不是 AI 写作的证据。本次没有改动任何文字。"]
        out.append("正在与你的惯常写法对照。" if baseline else "使用默认限额。运行 voice 命令可对照你自己的文风。")
        summary = f"\n摘要：{fixes} 处需修改，{reviews} 处可留意"
        if unchecked:
            summary += f"，{len(unchecked)} 章未检查"
        out.append(summary)
    else:
        out = [f"Prose Audit: {len(results)} chapter(s), {words:,} {unit_label(results)}",
               "These are patterns to read, not proof of AI writing. Nothing was changed."]
        out.append("Compared with your own writing." if baseline else "Using default limits. Run the voice command to compare with your own style.")
        summary = f"\nSummary: {fixes} to fix, {reviews} to review"
        if unchecked:
            summary += f", {len(unchecked)} chapter(s) not checked"
        out.append(summary)
    for item in unchecked:
        out.append(f"\n{item.get('display') or item['chapter']} ({item['words']:,} {UNIT_LABEL[item['language']]})")
        out.append(f"  {'未覆盖' if item['language'] == 'zh' else 'SKIPPED':<6} {uncovered_message(item['language'])}")
    for item in results:
        if not item["findings"]:
            continue
        name = item.get("display") or item["chapter"]
        if chinese:
            out.append(f"\n{name}（{item['words']:,} 字）")
        else:
            out.append(f"\n{name} ({item['words']:,} {UNIT_LABEL[item['language']]})")
        for finding in sorted(item["findings"], key=lambda entry: entry["level"]):
            if chinese:
                level = "需修改" if finding["level"] == "FIX" else "可留意"
                out.append(f"  {level}  {finding['title']}：{finding['detail']}")
                out.append(f"          {finding['fix']}")
                hits = finding["hits"] if show_all else finding["hits"][:3]
                for hit in hits:
                    out.append(f"          行 {hit['line']}：{hit['quote']}")
                if len(finding["hits"]) > len(hits):
                    out.append(f"          另有 {len(finding['hits']) - len(hits)} 处（用 --all 查看）")
            else:
                out.append(f"  {finding['level']:<6} {finding['title']}: {finding['detail']}")
                out.append(f"         {finding['fix']}")
                hits = finding["hits"] if show_all else finding["hits"][:3]
                for hit in hits:
                    out.append(f"         line {hit['line']}: {hit['quote']}")
                if len(finding["hits"]) > len(hits):
                    out.append(f"         and {len(finding['hits']) - len(hits)} more (use --all)")
    if notes:
        out.append("\n全书" if chinese else "\nWhole book")
        out += [f"  - {note}" for note in notes]
    if not fixes and not reviews and not notes:
        if unchecked:
            out.append("\n未检查的章节不能视为通过。" if chinese else "\nNothing was checked, so this is not a clean result.")
        else:
            out.append("\n没有发现成片的模式。读着顺，就别动。" if chinese else "\nNo patterns found. If it reads well, leave it alone.")
    return "\n".join(out)


def command_audit(args):
    results, notes, baseline = run_audit(args.chapters)
    if args.json:
        payload = {"chapters": [{key: value for key, value in item.items() if key != "paragraphs"} for item in results],
                   "book": notes, "uses_author_baseline": bool(baseline)}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    report = render_audit(results, notes, baseline, args.all)
    print(report)
    if args.save:
        RESEARCH.mkdir(exist_ok=True)
        target = RESEARCH / "prose_audit.md"
        write_atomic(target, "# Prose Audit\n\n```text\n" + render_audit(results, notes, baseline, True) + "\n```\n")
        print(f"\nSaved to {target}")
    return 0


# ---------------------------------------------------------------- Voice


def command_voice(args):
    paragraphs = []
    names = []
    for item in args.files:
        path = Path(item)
        if not path.is_absolute():
            path = Path.cwd() / path
        if not path.is_file():
            raise BookError(f"Could not find sample file: {item}")
        paragraphs += parse_prose(read_text(path))
        names.append(path.name)
    words = sum(word_count(item.text) for item in paragraphs)
    language = textstats.language("\n".join(item.text for item in paragraphs))
    unit = UNIT_LABEL[language]
    minimum, good = MIN_SAMPLE_UNITS[language], GOOD_SAMPLE_UNITS[language]
    if words < minimum:
        raise BookError(f"The sample has {words} {unit}. Please use at least {minimum}, ideally {good}+.")
    covered = language in RULE_LANGUAGES
    baseline = {"version": 1, "language": language, "sample_words": words, "samples": names,
                "sentence_variation": sentence_variation(paragraphs),
                "rates": measure_rates(paragraphs, language) if covered else {}}
    write_atomic(BASELINE, json.dumps(baseline, indent=2, ensure_ascii=False) + "\n")
    print(f"Learned your style from {words:,} {unit}. Saved to {BASELINE.relative_to(PROJECT)}")
    if words < good:
        print(f"Tip: a sample of {good:,}+ {unit} gives more reliable results.")
    if language == "en":
        print(f"Your em dashes: {baseline['rates']['em_dash']} per 1,000 words in narration.")
    elif language == "zh":
        print(f"已记录 {len(baseline['rates'])} 条中文规则的基线；审计时你的常用写法会放宽对应限额。")
    else:
        print(uncovered_message(language) + " Only sentence rhythm was saved.")
    return 0


# ---------------------------------------------------------------- Continuity

NOT_NAMES = set(
    "about after again also always another before being both could down during each even every first from have here "
    "just last later like many more most much never next nothing once only other over perhaps same since some still "
    "such than that their them then there these they this those through under until very were what when where which "
    "while with would chapter prologue epilogue interlude monday tuesday wednesday thursday friday saturday sunday".split()
)


def parse_tables(text):
    tables, section, header = defaultdict(list), None, None
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            section, header = stripped[3:].strip().lower(), None
            tables.setdefault(section, [])  # remember the heading even when it has no rows yet
        elif section and stripped.startswith("|"):
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            if header is None:
                header = [cell.lower() for cell in cells]
            elif not all(re.fullmatch(r":?-+:?", cell) for cell in cells):
                row = dict(zip(header, cells))
                first = cells[0] if cells else ""
                if first and not first.startswith("["):
                    tables[section].append(row)
        else:
            header = None
    return tables


def split_list(text):
    return [item.strip() for item in re.split(r"[,，、;；]", text or "")
            if item.strip() and not item.strip().startswith("[")]


def contains(term, text):
    return ledger.find_term(term, text)


def edit_distance(first, second):
    previous = list(range(len(second) + 1))
    for row, left in enumerate(first, 1):
        current = [row]
        for column, right in enumerate(second, 1):
            current.append(min(previous[column] + 1, current[-1] + 1, previous[column - 1] + (left != right)))
        previous = current
    return previous[-1]


def check_continuity():
    """Returns (errors, warnings, notes). Uses the ledger as the source of truth."""
    errors, warnings, notes = [], [], []
    if not LEDGER.is_file():
        return errors, warnings, ["No continuity ledger found, so continuity was not checked."]
    # Chinese ledgers use Chinese section and column headings; both map onto the canonical names.
    tables = ledger.canonical_tables(parse_tables(read_text(LEDGER)))
    chapters = {key: parse_prose(read_text(path)) for key, path in book_chapters().items()}
    full = {key: "\n".join(item.text for item in value) for key, value in chapters.items()}

    # Say so when nothing was compared, instead of reporting that all is well.
    if not any(section in tables for section in ledger.LEDGER_SECTIONS):
        notes.append("No recognised ledger sections (characters, promises, secrets, facts) were found, "
                     "so nothing was checked. The ledger needs those section headings and table columns.")

    def reference(row, column, owner):
        raw = row.get(column, "")
        if not raw or raw.startswith("["):
            return None
        key = parse_reference(raw)
        if key is None and raw.strip().lower() not in NONE_REFERENCES:
            errors.append(f"{owner}: cannot read chapter '{raw}' in '{column}'. "
                          "Use a form like 'Ch 3', '第 3 章' or '第三章'.")
        return key

    known, all_names, short_terms = set(), [], set()
    for row in tables.get("characters", []):
        name = row.get("name", "")
        aliases = split_list(row.get("aliases"))
        terms = [term for term in [name] + aliases if term.strip()]
        for term in terms:
            all_names.append(term.strip())
            if ledger.is_short_cjk(term):
                short_terms.add(term.strip())
            known.update(token.lower() for token in WORD.findall(term))
        searchable = [term for term in terms if not ledger.is_short_cjk(term)]
        death = reference(row, "dies in", name)
        if death is None:
            continue
        for key, paragraphs in chapters.items():
            if key <= death:
                continue
            for paragraph in paragraphs:
                match = next((found for found in (contains(term, paragraph.narration) for term in searchable) if found), None)
                if match:
                    line = paragraph.line_at(match.start())
                    warnings.append(f"{label(key)}, line {line}: {name} appears after dying in {label(death)}. Is this a memory or flashback?")
                    break
    for term in sorted(short_terms):
        warnings.append(f"'{term}' is a one-character name, which is too short to search reliably. "
                        "Use the full name, or leave the one-character form out of the ledger.")

    for row in tables.get("promises", []):
        title = row.get("promise", "")
        planted, paid = reference(row, "planted in", title), reference(row, "pays off in", title)
        if planted and paid and paid < planted:
            errors.append(f"Promise '{title}' pays off in {label(paid)} before it is planted in {label(planted)}.")
        if planted is None:
            warnings.append(f"Promise '{title}' has no planted chapter.")
        if paid is None:
            notes.append(f"Promise '{title}' has no payoff yet.")
        keywords = split_list(row.get("keywords"))
        for where, key in (("planted in", planted), ("paid off in", paid)):
            if key in full and keywords and not any(contains(word, full[key]) for word in keywords):
                warnings.append(f"Promise '{title}' should be {where} {label(key)}, but its keywords are not there.")

    for row in tables.get("secrets", []):
        title, person = row.get("secret", ""), row.get("character", "")
        learned = reference(row, "learns in", f"{title} ({person})")
        keywords = split_list(row.get("keywords"))
        if learned is None or not person or not keywords:
            continue
        for key, text in full.items():
            if key >= learned:
                continue
            for sentence in sentences(text):
                if contains(person, sentence) and any(contains(word, sentence) for word in keywords):
                    warnings.append(f"{label(key)}: {person} is linked to '{title}' before learning it in {label(learned)}: {sentence[:90]}")
                    break

    grouped = defaultdict(list)
    for row in tables.get("facts", []):
        subject, attribute = row.get("subject", ""), row.get("attribute", "")
        since = reference(row, "since", f"{subject} {attribute}") or (0, 0, 0)
        grouped[(subject, attribute.lower())].append((since, row.get("value", "")))
    for (subject, attribute), values in grouped.items():
        values.sort(key=lambda item: item[0])
        kind = ledger.attribute_kind(attribute)
        for (first, one), (second, two) in zip(values, values[1:]):
            if first == second and not ledger.values_match(one, two, kind):
                errors.append(f"{subject}'s {attribute} is both '{one}' and '{two}' from the same point in the story.")
        if not kind:
            continue
        for key, text in full.items():
            current = next((value for since, value in reversed(values) if since <= key), None)
            allowed = ledger.value_colors(current or "", kind)
            if not allowed:
                continue
            for sentence in sentences(text):
                if not contains(subject, sentence) or not ledger.has_attribute(sentence, kind):
                    continue
                stated = ledger.color_words(sentence, kind)
                if stated and not stated & allowed:
                    warnings.append(f"{label(key)}: {subject}'s {attribute} should be {current}: {sentence[:90]}")

    if known:
        lower_words = {word for text in full.values() for word in re.findall(r"\b[a-z][a-z'’-]+\b", text)}
        suspects = {}
        for key, text in full.items():
            for token in re.findall(r"\b[A-Z][a-z]{3,}\b", text):
                word = token.lower()
                if word in known or word in lower_words or word in NOT_NAMES or word in suspects:
                    continue
                allowed = 2 if len(word) >= 8 else 1
                match = next((name for name in sorted(known) if len(name) >= 4 and name[0] == word[0]
                              and edit_distance(word, name) <= allowed), None)
                if match:
                    suspects[word] = (token, match, key)
        for token, match, key in suspects.values():
            warnings.append(f"{label(key)}: '{token}' looks like a misspelling of '{match.title()}'.")

    # Chinese names have no capitals to drift, so look for a name-like window that differs by one character.
    cjk_names = sorted({name for name in all_names if textstats.han_count(name) >= 3})
    if cjk_names:
        for key, text in full.items():
            for variant, name in ledger.cjk_typo_candidates(cjk_names, text):
                warnings.append(f"{label(key)}：'{variant}' 与账本人名 '{name}' 只差一个字，是否写错？")
    return errors, warnings, notes


def render_continuity(errors, warnings, notes):
    out = [f"Continuity: {len(errors)} problem(s), {len(warnings)} to check"]
    out += [f"  PROBLEM {item}" for item in errors]
    out += [f"  CHECK   {item}" for item in warnings]
    out += [f"  NOTE    {item}" for item in notes]
    if not errors and not warnings and not notes:
        out.append("  Everything in the ledger agrees with the chapters.")
    return "\n".join(out)


def command_continuity(_args):
    errors, warnings, notes = check_continuity()
    print(render_continuity(errors, warnings, notes))
    return 1 if errors else 0


STATUS_CORE_FILES = (
    "book-memory-bank/Core/projectbrief.md", "book-memory-bank/Core/story_structure.md",
    "book-memory-bank/Core/world_and_characters.md", "book-memory-bank/Core/continuity_ledger.md",
    "book-memory-bank/Core/activeContext.md", "book-memory-bank/Core/progress.md",
    "book-memory-bank/Core/decisions.md", "book-memory-bank/Style/style_guide.md",
)


def outline_candidates(chapter_path):
    folder = PROJECT / "Outlines" / "Chapter_Outlines"
    names = [chapter_path.stem + "_Outline.md"]
    ascii_name = canonical_stem(chapter_path.stem) + "_Outline.md"
    if ascii_name not in names:
        names.append(ascii_name)
    return [folder / name for name in names]


def outline_path(chapter_path):
    candidates = outline_candidates(chapter_path)
    return next((path for path in candidates if path.is_file()), candidates[0])


def summary_path(chapter_path):
    key = chapter_key(chapter_path.stem)
    if key is not None and key != "retired":
        section, number, order = key
        if section == 0:
            name = "prologue.md"
        elif section == 2:
            name = "epilogue.md"
        elif order:
            name = "interlude-%03d.md" % number
        else:
            name = "chapter-%03d.md" % number
    else:
        name = canonical_stem(chapter_path.stem) + ".md"
    return PROJECT / "Summaries" / name


def command_status(args):
    chinese = book_language() == "zh"
    warnings = []
    for relative in STATUS_CORE_FILES:
        if not (PROJECT / relative).is_file():
            warnings.append("缺少核心文件：" + relative if chinese else "missing core file: " + relative)
    chapters = book_chapters() if CHAPTERS.is_dir() else {}
    rows, total, chapter_warnings = [], 0, 0
    for key, path in chapters.items():
        units = sum(word_count(item.text) for item in parse_prose(read_text(path)))
        total += units
        flags = []
        if not any(candidate.is_file() for candidate in outline_candidates(path)):
            flags.append("缺大纲" if chinese else "missing outline")
        summary = summary_path(path)
        if not summary.is_file():
            flags.append("缺摘要" if chinese else "missing summary")
        elif summary.stat().st_mtime < path.stat().st_mtime:
            flags.append("摘要早于草稿" if chinese else "summary older than draft")
        chapter_warnings += bool(flags)
        rows.append((zh_label(key) if chinese else label(key), units, flags))
    flags_count = len(research_flags()) if CHAPTERS.is_dir() else 0
    unit = "字" if chinese else "words"
    if chinese:
        print(f"项目体检：{len(chapters)} 章，{total:,} {unit}")
        for name, units, flags in rows:
            suffix = "（" + "；".join(flags) + "）" if flags else ""
            print(f"  {name}: {units:,} {unit}{suffix}")
        print(f"  [NEED RESEARCH] 待解决：{flags_count} 个")
        if warnings:
            print("\n警告：")
            for item in warnings:
                print(f"  - {item}")
        else:
            print("\n核心文件齐全。")
        if not rows:
            print("\n还没有章节。")
    else:
        print(f"Project status: {len(chapters)} chapter(s), {total:,} {unit}")
        for name, units, flags in rows:
            suffix = " (" + ", ".join(flags) + ")" if flags else ""
            print(f"  {name}: {units:,} {unit}{suffix}")
        print(f"  open [NEED RESEARCH] flags: {flags_count}")
        if warnings:
            print("\nWarnings:")
            for item in warnings:
                print(f"  - {item}")
        else:
            print("\nCore files present.")
    return 1 if args.strict and (warnings or chapter_warnings) else 0


def command_context(args):
    try:
        packet, _notes, used = context_pack.build_pack(
            PROJECT, args.chapter, budget=args.budget, previous=args.previous,
            includes=args.include or [], include_draft=args.include_draft)
    except ValueError as error:
        raise BookError(str(error))
    if args.output:
        target = Path(args.output)
        if not target.is_absolute():
            target = PROJECT / target
        target = target.resolve()
        if target != PROJECT and PROJECT not in target.parents:
            raise BookError("--output 必须位于项目目录内。")
        write_atomic(target, packet)
        print(f"上下文包已写入 {target}（估算 {used:,} tokens）")
    else:
        print(packet)
    return 0


def command_proofread(args):
    chapters = select_chapters(args.chapters)
    if not chapters:
        raise BookError("No chapters found yet. Add a file such as Chapters/Chapter01.md.")
    entries = []
    for key, path in chapters.items():
        text = read_text(path)
        language = textstats.language(text)
        if language != "zh":
            entries.append({"chapter": label(key), "language": language, "skipped": True})
            continue
        findings = zh_lint.check_text(text)
        entries.append({"chapter": label(key), "display": zh_label(key), "language": language,
                        "units": word_count(text), "findings": findings,
                        "machine_error_rate": zh_lint.error_rate(findings, text)})
    checked = [entry for entry in entries if not entry.get("skipped")]
    total_units = sum(entry["units"] for entry in checked)
    fixes = sum(item["count"] for entry in checked for item in entry["findings"] if item["level"] == "FIX")
    reviews = sum(item["count"] for entry in checked for item in entry["findings"] if item["level"] == "REVIEW")
    total_rate = round(fixes * 10000 / (total_units or 1), 1)
    if args.json:
        print(json.dumps({"chapters": entries,
                          "summary": {"units": total_units, "fix": fixes, "review": reviews,
                                      "machine_error_rate": total_rate}},
                         ensure_ascii=False, indent=2))
        return 0
    if not checked:
        print("没有中文章节，未做校对。")
        return 0
    print(f"中文校对：{len(checked)} 章，{total_units:,} 字")
    print("只列出可机检的问题，不是官方质检结论，也不替代三审三校。")
    print(f"\n摘要：{fixes} 处需修改，{reviews} 处可留意；可机检差错率 {total_rate} / 万字")
    for entry in entries:
        if entry.get("skipped"):
            print(f"\n{entry['chapter']}：非中文（{entry['language']}），跳过校对。")
            continue
        if not entry["findings"]:
            continue
        print(f"\n{entry['display']}（{entry['units']:,} 字）")
        for finding in sorted(entry["findings"], key=lambda item: item["level"]):
            level = "需修改" if finding["level"] == "FIX" else "可留意"
            print(f"  {level}  {finding['title']}：{finding['detail']}")
            print(f"          {finding['fix']}")
            for hit in finding["hits"][:5]:
                print(f"          行 {hit['line']}：{hit['quote']}")
            if len(finding["hits"]) > 5:
                print(f"          另有 {len(finding['hits']) - 5} 处")
    if not fixes and not reviews:
        print("\n没有发现可机检的问题。")
    return 0


# ---------------------------------------------------------------- Check, doctor, lint


def research_flags():
    found = []
    for key, path in book_chapters().items():
        for number, line in enumerate(read_text(path).splitlines(), 1):
            if FLAG in line:
                found.append(f"{label(key)}, line {number}")
    return found


def command_check(_args):
    results, notes, baseline = run_audit([])
    print(render_audit(results, notes, baseline))
    errors, warnings, continuity_notes = check_continuity()
    print("\n" + render_continuity(errors, warnings, continuity_notes))
    flags = research_flags()
    print(f"\nResearch: {len(flags)} open [NEED RESEARCH] flag(s)")
    for item in flags[:10]:
        print(f"  {item}")
    if len(flags) > 10:
        print(f"  and {len(flags) - 10} more")
    return 1 if errors else 0


OPTIONAL_TOOLS = [
    ("pandoc", "Word, EPUB and PDF export", "https://pandoc.org/installing.html"),
    ("typst", "Print-ready PDF export", "https://typst.app/open-source/"),
    ("vale", "Style checks in your editor", "https://vale.sh/docs/install"),
    ("harper-cli", "Private offline grammar checks", "https://github.com/Automattic/harper"),
    ("epubcheck", "EPUB validation before upload", "https://www.w3.org/publishing/epubcheck/"),
]


def command_doctor(_args):
    print(f"Book Tools (Python {sys.version_info.major}.{sys.version_info.minor})")
    print(f"Project: {PROJECT}\n")
    for name, path in (("Chapters", CHAPTERS), ("Memory bank", BANK), ("Continuity ledger", LEDGER), ("Voice baseline", BASELINE)):
        print(f"  {'ok' if path.exists() else '--':<3} {name}")
    if CHAPTERS.is_dir():
        print(f"\n  {len(book_chapters())} chapter(s) found")
    print("\nOptional tools (everything else works without them):")
    for command, purpose, url in OPTIONAL_TOOLS:
        if shutil.which(command):
            print(f"  ok  {command}: {purpose}")
        else:
            print(f"  --  {command}: {purpose} ({url})")
    if shutil.which("typst"):
        chosen = cjk_font()
        print(f"  {'ok' if chosen else '--'}  Chinese PDF font: {chosen or 'none found (install Noto Serif CJK SC, or use Songti SC / SimSun)'}")
    return 0


def command_lint(_args):
    chapters = book_chapters()
    if not chapters:
        raise BookError("No chapters found yet.")
    ran = False
    if shutil.which("vale"):
        ran = True
        print("Vale\n", flush=True)
        config = SCRIPT_DIR.parent / "Vale" / "vale.ini"
        subprocess.run(["vale", f"--config={config}", "--no-exit"] + [str(path) for path in chapters.values()], check=False)
    if shutil.which("harper-cli"):
        ran = True
        print("\nHarper\n", flush=True)
        for path in chapters.values():
            subprocess.run(["harper-cli", "lint", "--no-color", str(path)], check=False)
    if not ran:
        print("Neither Vale nor Harper is installed. They are optional. Run the doctor command for links.")
    return 0


# ---------------------------------------------------------------- Export


def write_atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        os.replace(temporary, str(path))
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def run_combine(strict):
    if os.name == "nt":
        command = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT_DIR / "combine_chapters.ps1")]
        command += ["-Strict"] if strict else []
    else:
        command = ["bash", str(SCRIPT_DIR / "combine_chapters.sh")] + (["--strict"] if strict else [])
    status = subprocess.run(command, check=False).returncode
    if status == 3:
        raise BookError("Open research flags remain. Resolve them, or use --draft for a review copy.")
    if status:
        raise BookError("The chapters could not be combined. Your previous files were kept.")


def brief_field(name):
    brief = BANK / "Core" / "projectbrief.md"
    if not brief.is_file():
        return None
    match = re.search(rf"^\*\*{name}\*\*:\s*(.+)$", read_text(brief), flags=re.M)
    if not match or match.group(1).strip().startswith("["):
        return None
    return match.group(1).strip()


def brief_language():
    raw = (brief_field("Language") or "").strip().lower()
    if not raw or raw.startswith("["):
        return None
    if raw.startswith("zh") or "中文" in raw or "简体" in raw or "繁体" in raw:
        return "zh"
    if raw.startswith("en") or raw == "english":
        return "en"
    return None


def book_language():
    """Chinese or English for export choices: the brief's Language first, then the chapters."""
    explicit = brief_language()
    if explicit:
        return explicit
    try:
        paragraphs = [paragraph for path in book_chapters().values() for paragraph in parse_prose(read_text(path))]
    except BookError:
        return "en"
    return textstats.language("\n".join(paragraph.text for paragraph in paragraphs)) if paragraphs else "en"


def typst_fonts():
    if not shutil.which("typst"):
        return set()
    result = subprocess.run(["typst", "fonts"], capture_output=True, text=True, encoding="utf-8",
                            errors="replace", check=False)
    return {line.strip() for line in result.stdout.splitlines() if line.strip()}


def cjk_font(available=None):
    available = typst_fonts() if available is None else available
    return next((name for name in CJK_FONT_CANDIDATES if name in available), None)


def parse_trim(value):
    original = value
    value = TRIM_PRESETS.get(value.strip().lower(), value.strip().lower())
    match = re.fullmatch(r"(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)(mm|in|cm)?", value)
    if not match:
        raise BookError(f"Trim size '{original}' should look like 130x184mm, 5.5x8.5 or a preset "
                        f"({', '.join(TRIM_PRESETS)}).")
    unit = match.group(3) or "in"
    return f"{match.group(1)}{unit}", f"{match.group(2)}{unit}"


def build_docx(draft, language=None):
    flags = ["--no-open"] + (["--draft"] if draft else [])
    env = dict(os.environ, BOOK_LANGUAGE=language or book_language())
    if os.name == "nt":
        command = ["cmd", "/c", str(SCRIPT_DIR / "generate_docx.bat")] + flags
    else:
        command = ["bash", str(SCRIPT_DIR / "generate_docx.sh")] + flags
    status = subprocess.run(command, check=False, env=env).returncode
    if status:
        raise BookError("The Word export failed. Your previous document was kept.")


def build_epub(draft, language=None):
    language = language or book_language()
    run_combine(strict=not draft)
    target = MANUSCRIPT / ("BOOK_DRAFT.epub" if draft else "BOOK.epub")
    descriptor, temporary = tempfile.mkstemp(dir=str(MANUSCRIPT), prefix=".book", suffix=".epub")
    os.close(descriptor)
    try:
        title = brief_field("Title") or PROJECT.name
        lang_code = "zh-CN" if language == "zh" else (brief_field("Language") or "en")
        command = ["pandoc", str(MANUSCRIPT / "COMBINED.md"), "-o", temporary, "--from", "markdown", "--to", "epub3",
                   "--toc", "--split-level=1", f"--lua-filter={SCRIPT_DIR / 'page_breaks.lua'}",
                   f"--lua-filter={SCRIPT_DIR / 'cjk_softbreak.lua'}",
                   f"--metadata=title:{title}", f"--metadata=lang:{lang_code}"]
        if language == "zh" and (SCRIPT_DIR / "epub-zh.css").is_file():
            command.append(f"--css={SCRIPT_DIR / 'epub-zh.css'}")
        author = brief_field("Author")
        if author:
            command.append(f"--metadata=author:{author}")
        for name in ("cover.jpg", "cover.jpeg", "cover.png"):
            if (MANUSCRIPT / name).is_file():
                command.append(f"--epub-cover-image={MANUSCRIPT / name}")
                break
        if subprocess.run(command, check=False).returncode:
            raise BookError("The EPUB export failed. Your previous file was kept.")
        if shutil.which("epubcheck"):
            print("Validating with EPUBCheck...")
            if subprocess.run(["epubcheck", temporary], check=False).returncode:
                raise BookError("EPUBCheck found errors. Your previous file was kept.")
        os.replace(temporary, str(target))
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    print(f"EPUB ready: {target}")


def typst_string(value):
    return json.dumps(value, ensure_ascii=False)


PDF_STYLES = {
    # Running heads, contents page, chapter start and body text for each kind of book.
    "fiction": 'heads: "author-title", contents: false',
    "nonfiction": 'heads: "title-chapter", contents: true',
    "early-reader": 'heads: none, contents: false, size: 15pt, leading: .8em, justify: false',
}


def build_pdf(draft, trim="5.5x8.5", recto=False, style="fiction", check=True, language=None):
    """Print-ready PDF from the Markdown chapters, set with Production/Print/trade(-zh).typ."""
    if not shutil.which("typst"):
        raise BookError("PDF export needs Typst: https://typst.app/open-source/. Your files were not changed.")
    language = language or book_language()
    chinese = language == "zh"
    width, height = parse_trim(trim)
    font_setting = ""
    if chinese:
        chosen = cjk_font()
        if not chosen:
            raise BookError("PDF export for a Chinese book needs a Chinese font that Typst can see. "
                            "Install Noto Serif CJK SC (Ubuntu: sudo apt install fonts-noto-cjk; "
                            "macOS: brew install --cask font-noto-serif-cjk-sc), or make Songti SC / SimSun available. "
                            "Your files were not changed.")
        # Chinese font first: with a Latin font first, 破折号 is only 1.48em wide (D23).
        font_setting = f"font: ({typst_string(chosen)}, {typst_string('Libertinus Serif')}), "
    run_combine(strict=not draft)
    template = BANK / "Production" / "Print" / ("trade-zh.typ" if chinese else "trade.typ")
    target = MANUSCRIPT / ("BOOK_DRAFT.pdf" if draft else "BOOK.pdf")
    # The build folder sits beside Chapters/, so image paths written in chapters still resolve.
    work = Path(tempfile.mkdtemp(dir=str(PROJECT), prefix=".print-"))
    try:
        converted = subprocess.run(["pandoc", str(MANUSCRIPT / "COMBINED.md"), "--from", "markdown", "--to", "typst",
                                    f"--lua-filter={SCRIPT_DIR / 'page_breaks.lua'}",
                                    f"--lua-filter={SCRIPT_DIR / 'cjk_softbreak.lua'}"],
                                   capture_output=True, text=True, encoding="utf-8", check=False)
        if converted.returncode:
            raise BookError("Pandoc could not convert the chapters. Your previous PDF was kept.")
        load = f'#import {typst_string(os.path.relpath(template, work).replace(os.sep, "/"))}: *\n'
        (work / "body.typ").write_text(load + converted.stdout, encoding="utf-8")
        title = brief_field("Title") or PROJECT.name
        settings = (f"title: {typst_string(title)}, author: {typst_string(brief_field('Author') or '')}, "
                    f"{font_setting}trim: ({width}, {height}), "
                    f"chapter-start: {typst_string('recto' if recto or style == 'nonfiction' else 'any')}, {PDF_STYLES[style]}")
        main = work / "main.typ"
        main.write_text(f"{load}#show: book.with({settings})\n#include \"body.typ\"\n", encoding="utf-8")
        output = work / "book.pdf"
        built = subprocess.run(["typst", "compile", "--root", str(PROJECT), str(main), str(output)],
                               capture_output=True, text=True, encoding="utf-8", check=False)
        if built.returncode:
            raise BookError("Typst could not build the PDF. Your previous PDF was kept.\n" + built.stderr.strip())
        if built.stderr.strip():
            print(built.stderr.strip())
        if check:
            report_page_fill(main)
        os.replace(str(output), str(target))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f"PDF ready: {target}")


def report_page_fill(main):
    sys.path.insert(0, str(SCRIPT_DIR))
    sys.dont_write_bytecode = True  # keep the author's Scripts folder clean
    import page_fill
    try:
        fills, markers, nofill = page_fill.measure(main, PROJECT, 24)
    except RuntimeError as error:
        print(f"Page check skipped: {error}")
        return
    problems = [row for row in page_fill.classify(fills, markers, nofill) if row[3] not in ("", "skip")]
    print(f"Layout: {len(fills)} pages, {len(problems)} to look at.")
    for page, fill, topic, flag in problems:
        print(f"  page {page}: {flag} ({fill:.0%} full) in {topic}. {page_fill.ADVICE[flag]}")


def command_export(args):
    if not shutil.which("pandoc"):
        raise BookError("Export needs Pandoc: https://pandoc.org/installing.html. Your files were not changed.")
    MANUSCRIPT.mkdir(exist_ok=True)
    language = args.lang or book_language()
    if args.format in {"docx", "all"}:
        build_docx(args.draft, language)
    if args.format in {"epub", "all"}:
        build_epub(args.draft, language)
    if args.format == "pdf" or (args.format == "all" and shutil.which("typst")):
        build_pdf(args.draft, args.trim, args.recto, args.style, language=language)
    elif args.format == "all":
        print("PDF skipped: install Typst for a print-ready PDF (https://typst.app/open-source/).")
    return 0


# ---------------------------------------------------------------- Main


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="book.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("doctor", help="show what is set up").set_defaults(run=command_doctor)
    commands.add_parser("check", help="run every book check").set_defaults(run=command_check)
    audit = commands.add_parser("audit", help="find AI-sounding patterns")
    audit.add_argument("chapters", nargs="*", help="chapter numbers, Prologue, or Epilogue (default: all)")
    audit.add_argument("--all", action="store_true", help="show every example")
    audit.add_argument("--json", action="store_true", help="print JSON for other tools")
    audit.add_argument("--save", action="store_true", help="save to Research/prose_audit.md")
    audit.set_defaults(run=command_audit)
    voice = commands.add_parser("voice", help="learn the author's style")
    voice.add_argument("files", nargs="+", help="text or Markdown files the author wrote")
    voice.set_defaults(run=command_voice)
    commands.add_parser("continuity", help="check the continuity ledger").set_defaults(run=command_continuity)
    proofread = commands.add_parser("proofread", help="check Chinese copy-editing basics")
    proofread.add_argument("chapters", nargs="*", help="chapter numbers, or 第三章 (default: all)")
    proofread.add_argument("--json", action="store_true", help="print JSON for other tools")
    proofread.set_defaults(run=command_proofread)
    status = commands.add_parser("status", help="project health check")
    status.add_argument("--strict", action="store_true", help="exit nonzero on warnings")
    status.set_defaults(run=command_status)
    context = commands.add_parser("context", help="assemble a token-budgeted context pack for one chapter")
    context.add_argument("chapter", help="chapter number such as 3, or a file stem such as Chapter03")
    context.add_argument("--budget", type=int, default=context_pack.DEFAULT_BUDGET,
                         help="token budget (default %d)" % context_pack.DEFAULT_BUDGET)
    context.add_argument("--previous", type=int, default=2,
                         help="how many previous chapter summaries to include (default 2)")
    context.add_argument("--include", action="append", default=[], metavar="PATH",
                         help="extra project file to include (repeatable)")
    context.add_argument("--include-draft", action="store_true", help="include the chapter's current draft")
    context.add_argument("--output", help="write the pack to a file inside the project instead of stdout")
    context.set_defaults(run=command_context)
    commands.add_parser("lint", help="run Vale and Harper if installed").set_defaults(run=command_lint)
    export = commands.add_parser("export", help="build Word, EPUB and print PDF files")
    export.add_argument("format", nargs="?", choices=["docx", "epub", "pdf", "all"], default="docx")
    export.add_argument("--draft", action="store_true", help="allow research flags and write a draft copy")
    export.add_argument("--trim", default="5.5x8.5",
                        help="PDF page size: 5.5x8.5, 130x184mm, or a preset (%s)" % ", ".join(TRIM_PRESETS))
    export.add_argument("--lang", choices=["en", "zh"], default=None,
                        help="book language for export (default: brief Language, then the chapters)")
    export.add_argument("--recto", action="store_true", help="start every chapter on a right-hand page")
    export.add_argument("--style", choices=sorted(PDF_STYLES), default="fiction",
                        help="PDF conventions: fiction (default), nonfiction or early-reader")
    export.set_defaults(run=command_export)

    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0
    try:
        return args.run(args)
    except BookError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
