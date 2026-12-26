#!/usr/bin/env python3
"""Token-budgeted context assembly for one chapter. Standard library only.

    python3 book-memory-bank/Production/Scripts/book.py context 3

Assembles the files an AI needs to draft or revise one chapter, in priority
order, within a token budget. When a file must be shortened, its middle is cut
(70% head, 30% tail) and the cut is listed in the integrity report. Files named
in NON_TRUNCABLE are never cut: if one does not fit, the command stops and asks
for it to be split, because cutting the middle of a character bible silently
drops characters.

Adapted from the write-book skill (userInner/SKILLS, Apache-2.0); see
book-writer/THIRD_PARTY_NOTICES.md. Changes: book-writer layout, 字-aware token
estimate, non-truncable files, output restricted to the project, Python 3.8.
"""

import re
from pathlib import Path

import textstats

# Files that are never cut. Split them per references/book_memory_protocol.md instead.
NON_TRUNCABLE = {"book-memory-bank/core/world_and_characters.md"}
DEFAULT_BUDGET = 48000
MIN_BUDGET = 4000

CORE_FILES = ("book-memory-bank/Core/projectbrief.md", "book-memory-bank/Core/story_structure.md",
              "book-memory-bank/Core/world_and_characters.md", "book-memory-bank/Core/continuity_ledger.md",
              "book-memory-bank/Core/activeContext.md", "book-memory-bank/Style/style_guide.md")


def estimate_tokens(text):
    """Heuristic: one token per Han character, roughly four characters per token otherwise."""
    han = textstats.han_count(text)
    other = len(text) - han
    return han + (other + 3) // 4


def truncate_text(text, budget):
    """Cuts the middle of the text to fit the budget: 70% head, 30% tail."""
    if budget <= 20:
        return "[内容因预算不足而省略]", True
    if estimate_tokens(text) <= budget:
        return text, False
    low, high = 1, len(text)
    while low < high:
        middle = (low + high + 1) // 2
        if estimate_tokens(text[:middle]) <= budget:
            low = middle
        else:
            high = middle - 1
    head = max(1, int(low * 0.7))
    tail = max(1, low - head)
    cut = (text[:head].rstrip()
           + "\n\n[...中段因上下文预算被截断；写作前应拆分或压缩源文件...]\n\n"
           + text[-tail:].lstrip())
    return cut, True


def safe_project_file(project, relative):
    candidate = (project / relative).resolve()
    if candidate != project and project not in candidate.parents:
        raise ValueError(f"路径超出了项目目录：{relative}")
    if not candidate.is_file():
        raise FileNotFoundError(f"找不到文件：{relative}")
    return candidate


def find_chapter(project, request):
    chapters = sorted((project / "Chapters").glob("*.md")) if (project / "Chapters").is_dir() else []
    text = str(request).strip()
    if text.isdigit():
        for path in chapters:
            match = re.match(r"^(?:chapter|ch)[\s_.-]*0*(\d+)$", path.stem.lower())
            if match and int(match.group(1)) == int(text):
                return path
    for path in chapters:
        if path.stem.lower() == text.lower():
            return path
    for path in chapters:
        if path.stem.lower().startswith(text.lower()):
            return path
    return None


def summary_name(chapter_path):
    stem = chapter_path.stem.lower()
    match = re.match(r"^chapter[\s_.-]*0*(\d+)$", stem)
    return f"chapter-{int(match.group(1)):03d}.md" if match else f"{stem}.md"


def outline_path(project, chapter_path):
    return project / "Outlines" / "Chapter_Outlines" / f"{chapter_path.stem}_Outline.md"


def build_pack(project, chapter_request, budget=DEFAULT_BUDGET, previous=2, includes=(), include_draft=False):
    """Returns (packet_text, notes, used_tokens). Raises ValueError for bad inputs."""
    project = Path(project).expanduser().resolve()
    if budget < MIN_BUDGET:
        raise ValueError(f"--budget 至少为 {MIN_BUDGET}")
    if previous < 0:
        raise ValueError("--previous 不能为负数")
    chapter = find_chapter(project, chapter_request)
    if chapter is None:
        raise ValueError(f"在 Chapters/ 里找不到章节：{chapter_request}")
    warnings = []
    items = []  # (label, path, required)

    def add(label, path, required):
        items.append((label, path, required))

    outline = outline_path(project, chapter)
    if outline.is_file():
        add(f"目标章节大纲：{outline.relative_to(project)}", outline, True)
    else:
        warnings.append(f"缺少目标章节大纲：{outline.relative_to(project)}")
    for relative in CORE_FILES:
        path = project / relative
        if path.is_file():
            add(relative, path, True)
        else:
            warnings.append(f"缺少核心文件：{relative}")
    for relative in includes:
        try:
            add(f"显式资料：{relative}", safe_project_file(project, relative), True)
        except (ValueError, FileNotFoundError) as error:
            raise ValueError(str(error))
    for relative in ("book-memory-bank/Core/decisions.md", "book-memory-bank/Core/pacing_blueprint.md",
                     "book-memory-bank/Core/world_gita.md", "book-memory-bank/Core/character_arcs.md"):
        path = project / relative
        if path.is_file():
            add(relative, path, False)
    if include_draft:
        add(f"目标章节现有草稿：{chapter.relative_to(project)}", chapter, True)
    for number in range(max(1, _chapter_number(chapter) - previous), _chapter_number(chapter)):
        path = project / "Summaries" / f"chapter-{number:03d}.md"
        if path.is_file():
            add(f"前章摘要 {number:03d}（{path.relative_to(project)}）", path, False)

    heading = f"第 {_chapter_number(chapter)} 章" if _chapter_number(chapter) else chapter.stem
    preamble = (f"# {heading}上下文包\n\n"
                f"- 目标章节：`{chapter.relative_to(project)}`\n"
                f"- 预算：{budget:,} tokens（启发式估算）\n")
    used = estimate_tokens(preamble)
    notes = list(warnings)
    parts = [preamble]
    for label, path, required in items:
        relative = path.relative_to(project).as_posix()
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as error:
            if required:
                raise ValueError(f"无法读取 {relative}：{error}")
            notes.append(f"跳过无法读取的文件：{relative}")
            continue
        header = f"\n\n## {label}\n\n"
        header_tokens = estimate_tokens(header)
        remaining = budget - used - header_tokens
        if remaining <= 20:
            notes.append(f"省略 `{relative}`：上下文预算已耗尽")
            continue
        if relative.lower() in NON_TRUNCABLE and estimate_tokens(text) > remaining:
            raise ValueError(f"`{relative}` 不可截断，但它约需 {estimate_tokens(text):,} tokens，"
                             f"剩余预算只有 {remaining:,}。请先按 book_memory_protocol.md 把它拆分成更小的文件"
                             f"（例如 world_lore.md），或提高 --budget。")
        original = estimate_tokens(text)
        body, cut = truncate_text(text, remaining)
        if cut:
            notes.append(f"截断 `{relative}`（{'权威文件' if required else '辅助文件'}）："
                         f"估算 {original:,} tokens，剩余 {remaining:,}")
        used += header_tokens + estimate_tokens(body)
        parts.append(header + body)
    report = "\n\n## 上下文完整性报告\n\n"
    report += "\n".join(f"- {note}" for note in notes) if notes else "- 未发生截断或预算性省略。"
    report += f"\n- 上下文包估算：{used:,} tokens（启发式，不是 API 精确计数）。\n"
    return "".join(parts) + report, notes, used


def _chapter_number(chapter):
    match = re.match(r"^chapter[\s_.-]*0*(\d+)$", chapter.stem.lower())
    return int(match.group(1)) if match else 0
