#!/usr/bin/env python3
"""Deterministic Chinese copy-editing checks for Book Tools. Standard library only.

Only problems a script can flag with confidence: repeated punctuation, half-width
punctuation next to Chinese, unbalanced quotes and brackets, spaces around Chinese
punctuation, full-width spaces inside a line, trailing spaces, and a short list of
common typos. The rate per 10,000 characters is a *machine-checkable* count for
reference; it is not the official copy-editing error rate of 《图书质量管理规定》,
which covers many more classes of error and is decided by human proofreaders.
"""

import re

import textstats

CHECKS = (
    {"id": "lint.repeat-punct", "title": "重复标点", "level": "FIX",
     "pattern": r"[。，、；：！？]{2,}", "fix": "连用标点会显得急躁。删掉多余的。"},
    {"id": "lint.halfwidth", "title": "中文里的半角标点", "level": "FIX",
     "pattern": r"(?<=[\u4e00-\u9fff])[,;:?!]|[,;:?!](?=[\u4e00-\u9fff])",
     "fix": "中文正文里的标点改用全角。"},
    {"id": "lint.space-before-punct", "title": "中文标点前有空格", "level": "REVIEW",
     "pattern": r"[\u4e00-\u9fff][ \t]+[，。、；：！？]", "fix": "删掉中文标点前面的空格。"},
    {"id": "lint.space-after-punct", "title": "中文标点后有空格", "level": "REVIEW",
     "pattern": r"[，。、；：！？][ \t]+[\u4e00-\u9fff]", "fix": "中文标点后面不加空格。"},
    {"id": "lint.fullwidth-space", "title": "行内全角空格", "level": "REVIEW",
     "pattern": r"(?<=\S)\u3000+", "fix": "全角空格只用于段首缩进；行内改用普通空格或删掉。"},
    {"id": "lint.trailing-space", "title": "行尾空格", "level": "REVIEW",
     "pattern": r"[ \t]+$", "fix": "删掉行尾空格。"},
)

BRACKET_PAIRS = (
    ("“", "”", "双引号"), ("‘", "’", "单引号"), ("「", "」", "直角引号"), ("『", "』", "直角双引号"),
    ("（", "）", "圆括号"), ("《", "》", "书名号"), ("【", "】", "方头括号"),
)

TYPOS = (
    ("做为", "作为"), ("按装", "安装"), ("既使", "即使"), ("迫不急待", "迫不及待"),
    ("走头无路", "走投无路"), ("再接再励", "再接再厉"), ("谈笑风声", "谈笑风生"),
    ("名信片", "明信片"), ("挖墙角", "挖墙脚"), ("黄梁美梦", "黄粱美梦"),
    ("不径而走", "不胫而走"), ("趋之若骛", "趋之若鹜"), ("饮鸠止渴", "饮鸩止渴"),
    ("甘败下风", "甘拜下风"), ("一愁莫展", "一筹莫展"), ("声名雀起", "声名鹊起"),
    ("有持无恐", "有恃无恐"), ("额首称庆", "额手称庆"), ("金榜提名", "金榜题名"),
    ("美仑美奂", "美轮美奂"),
)


def prose_lines(text):
    """Lines with front matter and fenced code blocks blanked, keeping line numbers."""
    lines = text.splitlines()
    out = list(lines)
    index = 0
    if lines and lines[0].strip() == "---":
        index = 1
        while index < len(lines) and lines[index].strip() not in {"---", "..."}:
            out[index] = ""
            index += 1
        if index < len(lines):
            out[index] = ""
            index += 1
    fence = None
    for number in range(index, len(lines)):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})", lines[number])
        if fence:
            out[number] = ""
            if marker and marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence):
                fence = None
        elif marker:
            fence = marker.group(1)
            out[number] = ""
    # Inline code, URLs and paths are data, not Chinese prose.
    return [textstats.mask_inline(line) if line else line for line in out]


def _snippet(line, begin, end, width=18):
    left, right = max(0, begin - width), min(len(line), end + width)
    return ("…" if left else "") + line[left:right].strip() + ("…" if right < len(line) else "")


def _finding(rule, title, level, count, detail, fix, hits):
    return {"rule": rule, "title": title, "level": level, "count": count,
            "detail": detail, "fix": fix, "hits": hits}


def check_text(text):
    lines = prose_lines(text)
    findings = []
    for check in CHECKS:
        pattern = re.compile(check["pattern"], re.MULTILINE)
        hits = []
        for number, line in enumerate(lines, 1):
            if not line:
                continue
            for match in pattern.finditer(line):
                if match.end() == match.start():
                    continue
                hits.append({"line": number, "quote": _snippet(line, match.start(), match.end())})
        if hits:
            findings.append(_finding(check["id"], check["title"], check["level"], len(hits),
                                     f"{len(hits)} 处", check["fix"], hits))
    joined = "\n".join(lines)
    for opener, closer, name in BRACKET_PAIRS:
        opens, closes = joined.count(opener), joined.count(closer)
        if opens != closes:
            findings.append(_finding("lint.brackets", f"{name}不配对", "REVIEW", abs(opens - closes),
                                     f"「{opener}」出现 {opens} 个，「{closer}」出现 {closes} 个",
                                     "检查引号或括号是否成对；对白跨段时确认体例是否统一。", []))
    hits = []
    for wrong, right in TYPOS:
        for number, line in enumerate(lines, 1):
            index = line.find(wrong)
            while index >= 0:
                hits.append({"line": number, "quote": _snippet(line, index, index + len(wrong)) + f"（应为「{right}」）"})
                index = line.find(wrong, index + len(wrong))
    if hits:
        findings.append(_finding("lint.typo", "常见错别字", "REVIEW", len(hits), f"{len(hits)} 处",
                                 "对照括号里的正确写法逐一确认。", hits))
    return findings


def error_rate(findings, text):
    """Count of FIX-level hits per 10,000 characters (字); a machine-checkable rate, not an official verdict."""
    units = textstats.units(text) or 1
    errors = sum(item["count"] for item in findings if item["level"] == "FIX")
    return round(errors * 10000 / units, 1)
