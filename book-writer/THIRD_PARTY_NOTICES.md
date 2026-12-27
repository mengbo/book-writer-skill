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

## write-book (Apache-2.0)

Parts of the chapter context pack (`Production/Scripts/context_pack.py`), the project health check (`book.py status`), the chapter summary, research ledger and decisions templates, and the five-layer revision protocol were adapted from the write-book skill in [userInner/SKILLS](https://github.com/userInner/SKILLS), path `skills/writing/write-book/` (those files are unchanged since commit `2d7372ab77`). Changes made here: book-writer folder layout, 字-aware token estimate, non-truncable character files, output restricted to the project directory, Python 3.8 compatibility, Chinese wording, and the summary / ledger fields adapted to the Book Writer memory bank.

Licensed under the Apache License, Version 2.0:

```text
                                 Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/

   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

   1. Definitions.

      "License" shall mean the terms and conditions for use, reproduction,
      and distribution as defined by Sections 1 through 9 of this document.

      "Licensor" shall mean the copyright owner or entity authorized by
      the copyright owner that is granting the License.

      "Legal Entity" shall mean the union of the acting entity and all
      other entities that control, are controlled by, or are under common
      control with that entity. For the purposes of this definition,
      "control" means (i) the power, direct or indirect, to cause the
      direction or management of such entity, whether by contract or
      otherwise, or (ii) ownership of fifty percent (50%) or more of the
      outstanding shares, or (iii) beneficial ownership of such entity.

      "You" (or "Your") shall mean an individual or Legal Entity
      exercising permissions granted by this License.

      "Source" form shall mean the preferred form for making modifications,
      including but not limited to software source code, documentation
      source, and configuration files.

      "Object" form shall mean any form resulting from mechanical
      transformation or translation of a Source form, including but
      not limited to compiled object code, generated documentation,
      and conversions to other media types.

      "Work" shall mean the work of authorship, whether in Source or
      Object form, made available under the License, as indicated by a
      copyright notice that is included in or attached to the work
      (an example is provided in the Appendix below).

      "Derivative Works" shall mean any work, whether in Source or Object
      form, that is based on (or derived from) the Work and for which the
      editorial revisions, annotations, elaborations, or other modifications
      represent, as a whole, an original work of authorship. For the purposes
      of this License, Derivative Works shall not include works that remain
      separable from, or merely link (or bind by name) to the interfaces of,
      the Work and Derivative Works thereof.

      "Contribution" shall mean any work of authorship, including
      the original version of the Work and any modifications or additions
      to that Work or Derivative Works thereof, that is intentionally
      submitted to Licensor for inclusion in the Work by the copyright owner
      or by an individual or Legal Entity authorized to submit on behalf of
      the copyright owner. For the purposes of this definition, "submitted"
      means any form of electronic, verbal, or written communication sent
      to the Licensor or its representatives, including but not limited to
      communication on electronic mailing lists, source code control systems,
      and issue tracking systems that are managed by, or on behalf of, the
      Licensor for the purpose of discussing and improving the Work, but
      excluding communication that is conspicuously marked or otherwise
      designated in writing by the copyright owner as "Not a Contribution."

      "Contributor" shall mean Licensor and any individual or Legal Entity
      on behalf of whom a Contribution has been received by Licensor and
      subsequently incorporated within the Work.

   2. Grant of Copyright License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      copyright license to reproduce, prepare Derivative Works of,
      publicly display, publicly perform, sublicense, and distribute the
      Work and such Derivative Works in Source or Object form.

   3. Grant of Patent License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      (except as stated in this section) patent license to make, have made,
      use, offer to sell, sell, import, and otherwise transfer the Work,
      where such license applies only to those patent claims licensable
      by such Contributor that are necessarily infringed by their
      Contribution(s) alone or by combination of their Contribution(s)
      with the Work to which such Contribution(s) was submitted. If You
      institute patent litigation against any entity (including a
      cross-claim or counterclaim in a lawsuit) alleging that the Work
      or a Contribution incorporated within the Work constitutes direct
      or contributory patent infringement, then any patent licenses
      granted to You under this License for that Work shall terminate
      as of the date such litigation is filed.

   4. Redistribution. You may reproduce and distribute copies of the
      Work or Derivative Works thereof in any medium, with or without
      modifications, and in Source or Object form, provided that You
      meet the following conditions:

      (a) You must give any other recipients of the Work or
          Derivative Works a copy of this License; and

      (b) You must cause any modified files to carry prominent notices
          stating that You changed the files; and

      (c) You must retain, in the Source form of any Derivative Works
          that You distribute, all copyright, patent, trademark, and
          attribution notices from the Source form of the Work,
          excluding those notices that do not pertain to any part of
          the Derivative Works; and

      (d) If the Work includes a "NOTICE" text file as part of its
          distribution, then any Derivative Works that You distribute must
          include a readable copy of the attribution notices contained
          within such NOTICE file, excluding those notices that do not
          pertain to any part of the Derivative Works, in at least one
          of the following places: within a NOTICE text file distributed
          as part of the Derivative Works; within the Source form or
          documentation, if provided along with the Derivative Works; or,
          within a display generated by the Derivative Works, if and
          wherever such third-party notices normally appear. The contents
          of the NOTICE file are for informational purposes only and
          do not modify the License. You may add Your own attribution
          notices within Derivative Works that You distribute, alongside
          or as an addendum to the NOTICE text from the Work, provided
          that such additional attribution notices cannot be construed
          as modifying the License.

      You may add Your own copyright statement to Your modifications and
      may provide additional or different license terms and conditions
      for use, reproduction, or distribution of Your modifications, or
      for any such Derivative Works as a whole, provided Your use,
      reproduction, and distribution of the Work otherwise complies with
      the conditions stated in this License.

   5. Submission of Contributions. Unless You explicitly state otherwise,
      any Contribution intentionally submitted for inclusion in the Work
      by You to the Licensor shall be under the terms and conditions of
      this License, without any additional terms or conditions.
      Notwithstanding the above, nothing herein shall supersede or modify
      the terms of any separate license agreement you may have executed
      with Licensor regarding such Contributions.

   6. Trademarks. This License does not grant permission to use the trade
      names, trademarks, service marks, or product names of the Licensor,
      except as required for reasonable and customary use in describing the
      origin of the Work and reproducing the content of the NOTICE file.

   7. Disclaimer of Warranty. Unless required by applicable law or
      agreed to in writing, Licensor provides the Work (and each
      Contributor provides its Contributions) on an "AS IS" BASIS,
      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
      implied, including, without limitation, any warranties or conditions
      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A
      PARTICULAR PURPOSE. You are solely responsible for determining the
      appropriateness of using or redistributing the Work and assume any
      risks associated with Your exercise of permissions under this License.

   8. Limitation of Liability. In no event and under no legal theory,
      whether in tort (including negligence), contract, or otherwise,
      unless required by applicable law (such as deliberate and grossly
      negligent acts) or agreed to in writing, shall any Contributor be
      liable to You for damages, including any direct, indirect, special,
      incidental, or consequential damages of any character arising as a
      result of this License or out of the use or inability to use the
      Work (including but not limited to damages for loss of goodwill,
      work stoppage, computer failure or malfunction, or any and all
      other commercial damages or losses), even if such Contributor
      has been advised of the possibility of such damages.

   9. Accepting Warranty or Additional Liability. While redistributing
      the Work or Derivative Works thereof, You may choose to offer,
      and charge a fee for, acceptance of support, warranty, indemnity,
      or other liability obligations and/or rights consistent with this
      License. However, in accepting such obligations, You may act only
      on Your own behalf and on Your sole responsibility, not on behalf
      of any other Contributor, and only if You agree to indemnify,
      defend, and hold each Contributor harmless for any liability
      incurred by, or claims asserted against, such Contributor by reason
      of your accepting any such warranty or additional liability.

   END OF TERMS AND CONDITIONS

   APPENDIX: How to apply the Apache License to your work.

      To apply the Apache License to your work, attach the following
      boilerplate notice, with the fields enclosed by brackets "[]"
      replaced with your own identifying information. (Don't include
      the brackets!)  The text should be enclosed in the appropriate
      comment syntax for the file format. We also recommend that a
      file or class name and description of purpose be included on the
      same "printed page" as the copyright notice for easier
      identification within third-party archives.

   Copyright [yyyy] [name of copyright owner]

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
```
