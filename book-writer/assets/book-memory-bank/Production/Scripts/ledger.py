#!/usr/bin/env python3
"""Continuity-ledger helpers that understand both English and Chinese ledgers.

The checks in book.py work on canonical section and column names. A ledger
written in Chinese uses different headings for the same tables, and Chinese
names have no word boundaries, so matching switches from a word-bounded
search to a substring search. Standard library only.
"""

import re

import textstats

LEDGER_SECTIONS = ("characters", "promises", "secrets", "facts")

_SECTION_ALIASES = {
    "人物": "characters", "角色": "characters", "人物表": "characters", "登场人物": "characters",
    "承诺": "promises", "伏笔": "promises", "承诺与伏笔": "promises", "伏笔与承诺": "promises",
    "秘密": "secrets",
    "事实": "facts", "设定": "facts", "事实与设定": "facts", "设定事实": "facts",
}

_COLUMN_ALIASES = {
    # characters
    "姓名": "name", "名字": "name", "人名": "name",
    "别名": "aliases", "称呼": "aliases", "又名": "aliases",
    "死于": "dies in", "死亡章节": "dies in", "死于章节": "dies in", "死亡": "dies in",
    "备注": "notes", "说明": "notes", "注释": "notes",
    # promises
    "承诺": "promise", "伏笔": "promise",
    "关键词": "keywords", "关键字": "keywords",
    "埋于": "planted in", "铺垫于": "planted in", "埋设于": "planted in", "埋下于": "planted in",
    "铺垫章节": "planted in",
    "兑于": "pays off in", "回收于": "pays off in", "兑现于": "pays off in", "回收章节": "pays off in",
    "兑付章节": "pays off in",
    # secrets
    "秘密": "secret",
    "人物": "character", "角色": "character", "知情者": "character", "知道的人": "character",
    "得知于": "learns in", "知晓于": "learns in", "知道于": "learns in", "得知章节": "learns in",
    "知晓章节": "learns in",
    # facts
    "对象": "subject", "主语": "subject", "主体": "subject",
    "属性": "attribute",
    "值": "value", "设定值": "value", "取值": "value",
    "自": "since", "起始章节": "since", "起于": "since", "起始于": "since", "生效于": "since",
}

_ATTRIBUTE_KINDS = {
    "eyes": "eyes", "eye": "eyes", "eye color": "eyes", "eye colour": "eyes",
    "瞳色": "eyes", "眼睛": "eyes", "眼睛颜色": "eyes", "眼眸": "eyes", "眸色": "eyes", "瞳孔颜色": "eyes",
    "hair": "hair", "hair color": "hair", "hair colour": "hair",
    "发色": "hair", "头发": "hair", "头发颜色": "hair", "发": "hair",
    "skin": "skin", "skin color": "skin", "skin colour": "skin",
    "肤色": "skin", "皮肤": "skin", "皮肤颜色": "skin",
}

_ATTRIBUTE_NOUNS = {
    "en": {
        "eyes": r"\beyes?\b",
        "hair": r"\bhair\b",
        "skin": r"\bskin\b",
    },
    "zh": {
        "eyes": r"眼睛|眼眸|眼瞳|双眼|瞳孔|眸子|眸色|瞳色|目光|眼神",
        "hair": r"头发|发色|发丝|秀发|长发|短发|鬓发|黑发|白发|红发|金发|棕发|灰发|银发|发梢|马尾",
        "skin": r"皮肤|肤色|面色|肌肤",
    },
}

COLORS_EN = set(
    "amber black blond blonde blue brown chestnut copper dark gold golden gray green grey hazel red silver violet white".split()
)
COLORS_ZH = set(
    "黑 白 红 蓝 绿 黄 紫 灰 银 金 褐 棕 青 黛 绯 靛 苍 粉 橙 碧 乌 墨 赤 朱 翠 栗 "
    "雪白 乌黑 漆黑 金黄 银白 火红 碧绿 湛蓝 深蓝 浅蓝 墨绿 灰白 亚麻".split()
)


def _norm(text):
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def canonical_tables(tables):
    """Maps parsed ledger tables onto the canonical English section and column names."""
    out = {}
    for section, rows in tables.items():
        target = _SECTION_ALIASES.get(_norm(section), _norm(section))
        if target not in LEDGER_SECTIONS:
            continue
        out.setdefault(target, [])
        for row in rows:
            clean = {}
            for column, value in row.items():
                clean[_COLUMN_ALIASES.get(_norm(column), _norm(column))] = value
            out[target].append(clean)
    return out


def find_term(term, text):
    """Word-bounded for Latin terms, plain substring for terms with Han characters."""
    if not term:
        return None
    if textstats.han_count(term):
        return re.search(re.escape(term), text)
    return re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text, re.IGNORECASE)


def is_short_cjk(term):
    """A single Han character has too many false hits to search for on its own."""
    stripped = (term or "").strip()
    return len(stripped) == 1 and textstats.han_count(stripped) == 1


def attribute_kind(attribute):
    return _ATTRIBUTE_KINDS.get(_norm(attribute))


def has_attribute(sentence, kind):
    language = textstats.language(sentence)
    pattern = _ATTRIBUTE_NOUNS.get(language, {}).get(kind)
    return bool(pattern and re.search(pattern, sentence, re.IGNORECASE))


def color_words(text, kind):
    """Colour words that describe the attribute in this sentence."""
    language = textstats.language(text)
    if language == "zh":
        noun = re.search(_ATTRIBUTE_NOUNS["zh"][kind], text)
        if not noun:
            return set()
        window = text[max(0, noun.start() - 8):noun.end() + 8]
        return {word for word in COLORS_ZH if word in window}
    words = {word.lower() for word in textstats.WORD.findall(text)}
    return {("grey" if word == "gray" else word) for word in words & COLORS_EN}


def value_colors(value, kind):
    """Colour words in a ledger value such as 'green' or '黑色'."""
    if not kind or not value:
        return set()
    if textstats.language(value) == "zh":
        return {word for word in COLORS_ZH if word in value}
    words = {word.lower() for word in textstats.WORD.findall(value)}
    return {("grey" if word == "gray" else word) for word in words & COLORS_EN}


def values_match(first, second, kind):
    """True when two ledger values say the same thing (黑 and 黑色, gray and grey)."""
    one, two = _norm(first), _norm(second)
    if one == two:
        return True
    if not kind:
        return False
    colors_one, colors_two = value_colors(one, kind), value_colors(two, kind)
    return bool(colors_one and colors_two and colors_one & colors_two)


def cjk_typo_candidates(names, text):
    """Pairs (variant, name) where a Han window differs from a name by exactly one character.

    Only names of three or more Han characters are used: two-character names
    are matched by too many ordinary words to be useful.
    """
    wanted = {name.strip() for name in names if len(name.strip()) >= 3
              and textstats.han_count(name.strip()) == len(name.strip())}
    found = set()
    for name in wanted:
        size = len(name)
        for index in range(len(text) - size + 1):
            window = text[index:index + size]
            if window == name or textstats.han_count(window) != size:
                continue
            if window[0] != name[0] and window[-1] != name[-1]:
                continue
            if sum(1 for left, right in zip(window, name) if left != right) == 1:
                found.add((window, name))
    return sorted((variant, name) for variant, name in found if variant not in wanted)
