#!/usr/bin/env python3
"""Book profile detection shared by all Book Tools. Standard library only.

The default profile serves fiction and narrative non-fiction. A technical or
professional book (systems, engineering, programming, standards, reference
manuals) opts into the "technical" profile either with an explicit
`**Profile**: technical` line in projectbrief.md or through clear genre
keywords in `Genre` / `Category`. Keywords are kept narrow on purpose: plain
"non-fiction" or "textbook" does not trigger the technical profile.
"""

import re

PROFILE_TECHNICAL = "technical"
PROFILE_DEFAULT = "default"

TECHNICAL_WORDS_EN = (
    "technical", "engineering", "programming", "handbook", "manual", "reference",
    "computer science", "software engineering", "devops", "it practitioner",
    "technical monograph", "professional book",
)
TECHNICAL_WORDS_ZH = (
    "技术专著", "技术书", "技术书籍", "专业技术", "技术手册", "技术指南",
    "技术参考", "技术出版物", "工程实践", "工程手册", "技术教程",
)
EXPLICIT_TECHNICAL = {
    "technical", "tech", "technical book", "technical monograph", "professional",
    "技术", "技术书", "技术专著", "专业技术",
}


def brief_fields(text):
    """Read `**Field**: value` lines from a project brief; bracketed placeholders are ignored."""
    fields = {}
    for line in (text or "").splitlines():
        match = re.match(r"^\*\*([^*]+)\*\*:\s*(.+?)\s*$", line)
        if match:
            value = match.group(1).strip().lower()
            fields[value] = match.group(2).strip()
    return fields


def _real_value(value):
    return bool(value) and not value.startswith("[")


def detect_profile(brief_text):
    """Return 'technical' or 'default' from the brief's Profile / Genre / Category."""
    fields = brief_fields(brief_text)
    explicit = fields.get("profile", "").strip().lower()
    if _real_value(explicit) and explicit in EXPLICIT_TECHNICAL:
        return PROFILE_TECHNICAL
    combined = " ".join(
        value for name in ("genre", "category") for value in [fields.get(name, "")] if _real_value(value)
    ).lower()
    if not combined:
        return PROFILE_DEFAULT
    for word in TECHNICAL_WORDS_ZH:
        if word in combined:
            return PROFILE_TECHNICAL
    for word in TECHNICAL_WORDS_EN:
        if re.search(r"(?<![a-z])" + re.escape(word) + r"(?![a-z])", combined):
            return PROFILE_TECHNICAL
    return PROFILE_DEFAULT


def read_brief_profile(brief_path):
    """Detect the profile from a projectbrief.md path; missing files are the default profile."""
    try:
        text = brief_path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return PROFILE_DEFAULT
    return detect_profile(text)
