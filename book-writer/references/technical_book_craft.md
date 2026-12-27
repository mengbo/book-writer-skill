# Technical and Professional Book Craft

Read this file for technical or professional books: engineering monographs, system and network administration guides, programming books, standards-based references, handbooks, and any book whose main content is explanation of systems, methods, code, configuration, data, or practice.

This file is the language-neutral core. Chinese technical manuscripts also read `references/chinese_technical_book_craft.md` for language-specific rules.

## When the Technical Profile Applies

The project uses the technical profile when `book-memory-bank/Core/projectbrief.md` has:

- `**Profile**: technical`, or
- `Genre` / `Category` clearly naming a technical or professional book (for example: technical monograph, engineering handbook, programming, reference, manual, 技术专著, 专业技术, 技术手册).

Plain "non-fiction", "memoir", "textbook", or "popular science" does not trigger this profile; those keep their own routes.

## What Overrides What

For technical books, the order is:

1. The author's current instruction
2. `book-memory-bank/Style/style_guide.md`
3. The chapter outline and verified material in `Research/`
4. This file and `references/chinese_technical_book_craft.md` (for Chinese)
5. The skill's general defaults, only where they do not conflict with the technical rules above

Do not apply the following to technical books:

- the master-author persona, POV, dialogue, scene tension, and emotional-arc rules in `references/author_rules.md`
- the exam/syllabus workflow in `references/study_guide_craft.md`
- the "no equations or code" rule in `references/popscience_history_rules.md`
- the fiction cliché lists in `references/humanizing_prose.md` and `references/chinese_humanizing_prose.md` (use their non-fiction/technical guidance and the audit's technical profile instead)
- Story Forge character, world, romance, or plot questions during initialization

## Initialization

For a new technical book, do not run the narrative Story Forge questionnaire. Establish the book from:

- subject and scope; what is in and out
- target readers and assumed background
- systems, platforms, standards, and target versions
- book structure (parts, chapters, reference apparatus)
- style guide and terminology conventions

Use the technical templates in `assets/book-memory-bank/Core/Templates/`:

- `technical_style_guide_template.md` (or `_zh.md`) for `Style/style_guide.md`
- `technical_reference_template.md` (or `_zh.md`) for `Core/technical_reference.md` (replaces `world_and_characters.md`)
- `technical_chapter_outline_template.md` (or `_zh.md`)
- `technical_chapter_summary_template.md` (or `_zh.md`)
- `technical_continuity_ledger.md` (or `_zh.md`)

A technical project keeps `Core/story_structure.md` for overall architecture and chapter relationships, but uses it for book structure, not a three-act story arc. `core_files` and the context pack include `Core/technical_reference.md` instead of `world_and_characters.md` when the technical profile is active.

## Accuracy and Sources

- **Never invent** facts, standards, clauses, product behavior, version capabilities, performance numbers, prices, quotations, case data, or personal experience.
- Mark unknowns as `[NEED RESEARCH: specific question]` and log them in `Research/research_tracker.md`. Resolve them before a final export; `book.py export` stops on open flags unless `--draft` is used.
- Record verified claims and sources in `Research/research_ledger.md`, including the applicable version, edition, or clause.
- Prefer primary sources: standards, official documentation, vendor manuals, source code/release notes, and verified research material. Note when a claim depends on a version or environment.
- Distinguish general principles from product-specific behavior. Never present one product's menu path or command as universal.

## Structure and Explanation

- Each chapter states its purpose and scope near the opening; no formulaic hook or cliffhanger is required.
- Explain in a useful order: what it is and why it matters → how it works or how to do it → how to verify it → risks, limits, and caveats.
- Use a chapter plan that fits the subject: principles and architecture, configuration and procedure, comparison and selection, troubleshooting, case study, or a combination. Do not force every section into the same template.
- End with a summary, reference list, or bridge to the next chapter as the book's style guide requires. Exercises and review questions are optional.
- Cases should include background, symptom or question, analysis, action taken, result, and lessons where applicable. Do not fabricate a case or present a generic composite as verified fact.

## Code, Configuration, and Procedures

- Fence code blocks and name the language (`bash`, `yaml`, `python`, `json`, `text`, ...). Keep examples complete enough to understand and consistent with the installed version and environment described.
- State prerequisites, version, permissions, and context (which host, directory, account, or cluster) for commands and configuration snippets.
- For operations that can cause outage, data loss, lockout, or security exposure, include a warning plus verification and rollback steps.
- Do not present a destructive command as a casual first option. Prefer reversible checks and staged changes.
- Use placeholders consistently; never publish real credentials, keys, tokens, internal IP addresses, hostnames, or customer data.

## Sensitive Information and Redaction

Technical books often draw on real environments. Before anything enters the repository, chapter prose, code examples, figures, diagrams, screenshots, evidence packs, or exports, redact:

- personal names, accounts, passwords, keys, certificates, tokens
- internal IP addresses, hostnames, full network topologies, device serial numbers
- organizations, projects, contracts, equipment details, and production configuration

Keep only redacted excerpts and source codes in the project. Do not copy unredacted source text into the manuscript or version control. This applies equally to examples taken from public repositories: check them before including them.

## Terminology, Numbers, and References

- Keep one preferred spelling/form for each term, product name, standard number, and abbreviation; lock it in `Core/technical_reference.md` or the continuity ledger.
- Expand an abbreviation at first use when readers may not know it; then use the short form consistently.
- Write standard numbers, versions, units, protocols, and identifiers in their standard form and keep them identical across chapters.
- Cite standards and official documents by identifier and name; render reference lists according to the target publisher or style guide.
- Number figures and tables consistently; refer to them by number and keep labels legible.

## Figures, Tables, and Cross-References

- Use architecture diagrams, flowcharts, tables, and worked examples where they clarify relationships, parameters, comparisons, or steps.
- Put figure captions below figures and table titles above tables; keep numbering consistent book-wide.
- Refer to other chapters and sections with the same numbering scheme used in the outline.
- Avoid figures that are only decorative; every figure should carry information the text needs.

## Anti-AI Prose for Technical Writing

The goal is specific, verifiable, readable technical prose, not a detector score. Audit hits are prompts to read the sentence, not proof of AI writing; never sacrifice accuracy to avoid a pattern.

Watch for and revise:

- **Empty significance claims**: "significantly improves efficiency", "plays an important role", "has great significance" without a measure, baseline, condition, or mechanism. Replace with concrete metrics, conditions, and trade-offs.
- **Mechanical signposting**: repeated "first, second, finally", "it is important to note", "in conclusion", "as we all know". Delete or rewrite the transition.
- **Padded framing**: "in today's fast-paced world", "let's dive in", rhetorical questions that delay the point.
- **Buzzwords**: robust, seamless, cutting-edge, leverage, empower, unlock, streamline, 赋能, 抓手, 闭环 used as substitutes for a concrete claim.
- **Nominalization and vague verbs**: "performed an optimization" instead of "optimized"; prefer the actor and action.
- **Over-patterning**: every section closing with a polished takeaway, every paragraph the same length, every list of three items. Vary structure to fit the content.

Do not over-correct: technical terms, standard wording, necessary repetition of precise terms, tables, and short lists are not flaws. Density rules matter more than single instances.

## Review and Revision Order

For a technical chapter, review in this order:

1. **Facts and sources** — claims verified, versions stated, `[NEED RESEARCH]` resolved or logged
2. **Structure and logic** — purpose clear, explanation order sound, conclusions follow from evidence
3. **Terminology and consistency** — terms, standards, numbers, units, cross-references match the reference file and ledger
4. **Clarity and completeness** — procedures include verification and caveats; examples and safety notes are present
5. **Prose style** — remove empty claims and filler without changing technical meaning
6. **Proofreading** — run the audit and, for Chinese, `book.py proofread`

During revision, do not introduce new facts, parameters, cases, or claimed experience that are not in the outline or verified research. Adding a worked example or explanation that is accurate and sourced is allowed.

## Memory Bank and Tools

- Keep `Core/technical_reference.md` current and treat it as the stable reference; `book.py context` never truncates it. Split it if it grows too large.
- Use the Facts table in `Core/continuity_ledger.md` for terms, standards, parameters, case data, and cross-chapter conventions. Empty narrative tables (Characters, Promises, Secrets) are not required.
- Write `Summaries/chapter-NNN.md` from the technical summary template: what the chapter explains or argues, conclusions, new facts/terms/standards, open questions, handoff.
- Append structural decisions to `Core/decisions.md`.
- Run `book.py audit` — the technical profile skips narrative-only rules and masks inline code, URLs, and paths; `book.py proofread` checks Chinese copy-editing basics and ignores code and links.
- `book.py status` and `book.py context` use `technical_reference.md` for technical books.

## Done Criteria for a Technical Chapter

- The chapter answers the question set by its outline and states its scope.
- Every factual, standard, version, or parameter claim is verified or explicitly flagged.
- Procedures have prerequisites, verification, and safety/rollback notes where needed.
- Diagrams/tables are numbered, captioned, referenced, and readable.
- Terminology and conventions match the reference file and continuity ledger.
- Sensitive information is redacted.
- The chapter is in the project style and passes `book.py check` (with open flags either resolved or acknowledged in draft mode).
