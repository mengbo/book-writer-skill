# Technical Style Guide / 技术书写作风格指南（英文模板）

This file is the project-level style guide for a technical or professional book. Save it as `book-memory-bank/Style/style_guide.md` when `Profile: technical` is set.

## Style Precedence

1. The author's current instruction
2. This style guide
3. The book's outline and verified sources in `Research/`
4. `book-writer`'s `references/technical_book_craft.md` defaults

Fiction rules in `author_rules.md` (master-author persona, POV, dialogue, scene tension, emotional arcs) do not apply to this book. The exam workflow in `study_guide_craft.md` and the no-code rule in `popscience_history_rules.md` do not apply either.

## Voice and Audience

**Author persona**: [Practitioner / engineer / subject-matter expert; years of experience if the author wants it stated]

**Audience**: [Primary and secondary readers and the knowledge they are assumed to have]

**Tone**: Professional, precise, direct, and practical. Avoid promotional language, filler, absolute claims, and invented personal experience.

**Reader relationship**: [How the book addresses the reader; when to explain a term, when a prerequisite can be assumed]

## Language and Terminology

- One preferred form for each technical term, product name, standard number, and abbreviation; record it in `Core/technical_reference.md` or the continuity ledger.
- Expand an abbreviation on first use when the reader may not know it.
- Write versions, units, standard numbers, and identifiers consistently (for example `GB/T 22239-2019`, `802.1X`, `IPv6`, `100G`).
- [Language-specific rules: US/UK spelling, capitalization, hyphenation, code identifier formatting]

## Structure

- Chapter title and numbering convention: [e.g. `# Chapter 1 Title`]
- Section levels: `##`, `###`, at most `####`; keep the same pattern across the book.
- Each chapter opens with its purpose and scope; closes with a summary, references, or next-chapter bridge as needed.
- No forced hook, cliffhanger, fictional dialogue, or emotional arc.

## Technical Content Rules

- **Accuracy first.** Never invent standards, clauses, product behavior, parameters, versions, prices, or case data. Mark unknowns as `[NEED RESEARCH: specific question]` and log them in `Research/research_tracker.md`.
- **Explanation pattern.** Explain what it is and why it matters, then how to do it, how to verify it, and what to watch out for.
- **Versions and prerequisites.** State the product/service version, license or platform assumptions, and command context when giving configuration or procedures.
- **Safety.** Steps that can cause outages, data loss, or security exposure need an explicit warning and a rollback or verification note.
- **Evidence.** Prefer official documentation, standards, and verified sources; record standards and claims in `Research/research_ledger.md`.
- **Sensitive data.** Real credentials, keys, private IP addresses, hostnames, organization names, and customer details must be redacted in text, code samples, figures, and exports.

## Code, Tables, and Figures

- Fenced code blocks must name a language (`bash`, `yaml`, `python`, `text`, ...), be complete enough to understand, and be safe to publish.
- Tables suit parameters, port lists, comparisons, and checklists; figures suit architectures and flows.
- Caption figures below and table titles above; number them consistently and refer to them by number.
- [Figure storage path and naming convention]

## Anti-AI Prose Rules

Avoid empty significance claims, mechanical `first/second/finally` scaffolding, stock transitions, padded introductions, and generic conclusions. Replace them with concrete conditions, mechanisms, numbers, trade-offs, and limits. Audit hits are prompts for review, not proof of AI writing, and must never reduce technical accuracy.

## Problem Areas to Watch

- Claims without a source or applicable version.
- Steps without verification or rollback.
- Terms, standard numbers, and product names drifting between chapters.
- Lists and tables standing in for explanation.
- Empty claims such as "significantly improves efficiency" with no measure.
- Sensitive information leaking into examples or screenshots.

## Notes

- Update this file with the author before changing it; append major decisions to `Core/decisions.md`.
- Chinese-language technical books should also read `references/chinese_technical_book_craft.md`.
