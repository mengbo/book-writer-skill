# Third-Party Notices

Book Writer is grateful to the open-source projects below.

## Adapted Material

Parts of the prose audit, humanizing guide, cold reader, and continuity checks were adapted from these MIT-licensed projects:

| Project | Copyright | What informed Book Writer |
|---|---|---|
| [humanizer](https://github.com/blader/humanizer) | Copyright (c) 2025 Siqi Chen | AI writing pattern catalog and dash rule |
| [avoid-ai-writing](https://github.com/conorbronsdon/avoid-ai-writing) | Copyright (c) 2026 Conor Bronsdon | Detect-first workflow and overused word categories |
| [Novelsmith](https://github.com/Nannakaroliina/novelsmith) | Copyright (c) 2026 Nanna Setämaa | Author baselines, fiction patterns, over-correction safeguards, and story-level checks |
| [novel-kit](https://github.com/someamount2190/novel-kit) | Copyright (c) 2026 Christian Correa | Prose scanning, name drift and attribute checks, and the cold read |
| [Story Skills](https://github.com/danjdewhurst/story-skills) | Copyright (c) 2026 Daniel Dewhurst | Continuity model for deaths, promises, knowledge, and reader roles |
| [renwei](https://github.com/MAXCUK/renwei) | Copyright (c) 2026 mol | Chinese prose-audit rules in `Production/Scripts/rules_zh.py` (patterns, hints, match/nomatch examples, web-fiction limits), adapted and modified; book-prose limits recalibrated in this fork |
| [human-writing](https://github.com/KKKKhazix/human-writing) | Copyright (c) 2026 Human Writing Skill contributors | Non-fiction Chinese patterns (jargon, road signs, pivot and nominalization phrasing, heavy 的) adapted into `rules_zh.py` |

The MIT License applies to the material adapted from each project:

```text
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Calibration Corpus

The Chinese calibration corpus under [tests/corpus/zh/](../tests/corpus/zh/README.md) holds two kinds of text.

**Public-domain human texts** from Project Gutenberg, traditional originals converted to simplified Chinese with OpenCC `t2s` for threshold calibration. Each file records its author, first publication year, author's death year and source URL in its front matter.

| Work | Author (died) | Source |
|---|---|---|
| 《呐喊·故乡》《呐喊·狂人日记》 | 鲁迅 (1936) | https://www.gutenberg.org/ebooks/27166 |
| 《朝花夕拾·藤野先生》《朝花夕拾·阿长与山海经》 | 鲁迅 (1936) | https://www.gutenberg.org/ebooks/25271 |
| 《沉沦》（第一至三节） | 郁达夫 (1945) | https://www.gutenberg.org/ebooks/27636 |
| 《老残游记》第一回、第二回 | 刘鹗 (1909) | https://www.gutenberg.org/ebooks/23850 |
| 《二十年目睹之怪现状》第二回 | 吴趼人 (1910) | https://www.gutenberg.org/ebooks/24099 |
| 《恨海》第一回 | 吴趼人 (1910) | https://www.gutenberg.org/ebooks/23865 |
| 《文明小史》第一回 | 李伯元 (1906) | https://www.gutenberg.org/ebooks/25379 |
| 《孽海花》第二回 | 曾朴 (1935) | https://www.gutenberg.org/ebooks/25128 |

**LLM-generated fixtures** in `tests/corpus/zh/ai/` were written for this repository as typical AI-sounding first drafts and are released under the repository's MIT License.

## Optional Tools

Book Writer can call these tools when a user has installed them. They are not included in this repository and keep their own licenses.

| Tool | License |
|---|---|
| [Pandoc](https://pandoc.org) | GPL-2.0-or-later |
| [Vale](https://github.com/vale-cli/vale) | MIT |
| [Harper](https://github.com/Automattic/harper) | Apache-2.0 |
| [EPUBCheck](https://github.com/w3c/epubcheck) | BSD-3-Clause |
| [OpenCC](https://github.com/BYVoid/OpenCC) | Apache-2.0 | Used only at build time to convert the public-domain calibration corpus to simplified Chinese; not bundled |

## Research

The story-level guidance draws on [StoryScope: Investigating idiosyncrasies in AI fiction](https://arxiv.org/abs/2604.03136v1) by Jenna Russell, Rishanth Rajendhran, Mohit Iyyer, and John Wieting (preprint), and on Wikipedia's community guide, [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing).
