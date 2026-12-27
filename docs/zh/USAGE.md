# Book Writer 中文使用指南

写给用中文写书的人，也写给替作者跑脚本的 AI 助手。所有脚本都在书稿项目的 `book-memory-bank/Production/Scripts/` 下，用 `python3`（或 `python`）运行。**脚本只提示，不改稿**；作者不需要记命令，AI 助手负责跑并把结果用白话讲清楚。

---

## 1. 安装与体检

```bash
npx skills add https://github.com/mengbo/book-writer-skill --skill book-writer
python3 book-memory-bank/Production/Scripts/book.py doctor
```

`doctor` 会列出：章节数、记忆库、连续性账本、文风基线、可选工具（Pandoc、Typst、Vale、Harper、EPUBCheck）以及 **Typst 能看到的中文字体**。没有中文字体时导出中文 PDF 会失败并提示安装方法。

## 2. 开始一本新书

对 AI 助手说"开始写一本新书"，它会按 `references/story_forge.md` 一次问一个问题（都可跳过），然后：

- 把 `assets/book-memory-bank/` 复制到项目里，建 `Chapters/`、`Outlines/Chapter_Outlines/`、`Research/`、`Revisions/`、`Manuscript/`
- 在 `book-memory-bank/Core/projectbrief.md` 里把 `**Language**` 写成 `zh-CN`（导出语言、中文模板、审计档位都会参考它）
- 中文书稿用 `assets/book-memory-bank/Core/Templates/continuity_ledger_zh.md` 作为账本模板
- 最后生成本书自己的 `README.md`

**章节文件名中英文都行**：英文 `Chapter01.md`、`Prologue.md`、`Interlude01.md`、`Epilogue.md`；中文 `第一章.md`、`第一章 雪夜.md`、`第01章.md`、`序章.md` / `楔子.md`、`间章01.md` / `间章一.md`、`尾声.md` / `后记.md`。两种风格可以混用但**建议全书统一**；同一章号同时出现（如 `第一章.md` 与 `Chapter01.md`）会报错。旧稿后缀（`_旧稿`、`_草稿`、`_备份`、`_副本` 等，英文 `_old` 等）自动跳过。

    - 大纲：`Outlines/Chapter_Outlines/<章节主名>_Outline.md`（如 `第一章 雪夜_Outline.md`），也认规范名 `Chapter01_Outline.md`。
    - 摘要：统一用规范名 `Summaries/chapter-001.md`（`prologue.md`、`interlude-001.md`、`epilogue.md`）。
    - 无法识别的章节名（如 `第零章.md`）会**明确报错**并提示写法，不会静默丢稿。正文、大纲、账本内容用什么语言都可以。

## 3. 日常写作循环

```text
写第三章  →  audit  →  按提示轻改（先快照） →  复扫  →  更新账本
```

```bash
python3 book-memory-bank/Production/Scripts/book.py audit 3       # 审计第 3 章（也可写：第三章）
python3 book-memory-bank/Production/Scripts/book.py audit         # 全书
python3 book-memory-bank/Production/Scripts/book.py continuity    # 连续性
python3 book-memory-bank/Production/Scripts/book.py proofread     # 中文校对
python3 book-memory-bank/Production/Scripts/book.py check         # 以上全部 + 研究标记
```

## 4. 命令参考

| 命令 | 作用 |
|---|---|
| `doctor` | 检查环境、可选工具、中文字体 |
| `check` | 文风审计 + 连续性 + 研究标记 |
| `audit [章节…] [--all] [--json] [--save]` | 文风审计；`--save` 存到 `Research/prose_audit.md` |
| `voice 样本.md…` | 学习作者文风，存到 `book-memory-bank/Style/voice_baseline.json` |
| `continuity` | 用账本核对章节 |
| `proofread [章节…] [--json]` | 中文校对（重复标点、半角标点、括号配对、空格、常见错别字） |
| `lint` | 若装了 Vale / Harper 则运行（英文工具，中文效果有限） |
| `export docx\|epub\|pdf\|all [--draft] [--trim 32k] [--style fiction\|nonfiction\|technical\|early-reader] [--recto] [--lang zh\|en]` | 导出成稿；技术书项目默认 `--style technical` |

退出码：发现问题时 `continuity` 返回 1，其余命令正常为 0。

## 5. 读懂中文文风审计

- 报告语言跟随书稿语言。中文报告形如：

```text
文风审计：1 章，8,120 字
这些只是供阅读的线索，不是 AI 写作的证据。本次没有改动任何文字。
使用默认限额。运行 voice 命令可对照你自己的文风。

摘要：2 处需修改，3 处可留意

第 3 章（8,120 字）
  需修改  不是X，而是Y：出现 2 次
          先否定再肯定，是在跟一个不存在的人辩论。直接写 Y，或者让人物用行动表现出"不是 X"。
          行 12：他不是不想说，而是不知道该怎么说。
  可留意  比喻词过密：11.3 次 / 万汉字（限额 18）
          …
```

- **需修改（FIX）**：规则限额为 0 且严重度高的成片套路，或明显超限。
- **可留意（REVIEW）**：密度超限或节奏类提示，需要结合上下文判断。
- **不是判决**：规则故意宁可多报；作者自己的风格就是标准。要长期保留某种写法，把规则 id 写进 `book-memory-bank/Style/audit_ignore.txt`（一行一个，`#` 开头为注释）。
- **作者基线**：先 `voice 你的旧作.md`。样本中文门槛 800 字（建议 3000 字以上）。有基线时，对应规则限额按"你的惯常密度 × 1.25"放宽。
- **体裁档位**：`projectbrief.md` 的 `**Genre**` 含玄幻 / 仙侠 / 武侠 / 古风 / 古言 / 历史 → `gufeng`；含热血 / 爽文 / 高武 / 系统 → `rexue`；其他网络小说 → `webnovel`；其余 → 书稿默认限额。
- **未覆盖语言**：日文、韩文等没有规则集，会输出"未覆盖 / SKIPPED"，并写明"这不是干净结果"。

中文规则的完整清单、正反例与校准数据见 `book-writer/assets/book-memory-bank/Production/Scripts/rules_zh.py` 与 [`docs/zh/calibration.md`](./calibration.md)。

## 6. 中文连续性账本

模板：`assets/book-memory-bank/Core/Templates/continuity_ledger_zh.md`。四个小节与表头（英文写法也识别）：

```markdown
## 人物
| 姓名 | 别名 | 死于 | 备注 |
## 承诺
| 承诺 | 关键词 | 埋于 | 兑于 | 备注 |
## 秘密
| 秘密 | 关键词 | 人物 | 得知于 |
## 事实
| 对象 | 属性 | 值 | 自 |
```

- 章节引用写 `第 3 章`、`第三章`、`3`、`序章`、`楔子`、`间章 2`、`尾声`、`后记` 都行；留空或写 `无` / `未` / `待定` 表示暂缺。
- 关键词可用中文逗号、顿号或分号分隔（`玉佩、旧信`）。
- 能查出的问题：人物死后出场、承诺先兑后埋、关键词对不上章节、人物在得知秘密之前就与之关联、同一时点事实矛盾、发色 / 瞳色 / 肤色与账本不符、三字以上人名差一个字的疑似错字。单字名会提示"太短、无法可靠检索"。
- 属性支持：发色 / 头发、瞳色 / 眼睛、肤色 / 皮肤（英文 `hair`、`eyes`、`skin` 同样可用）。`黑` 与 `黑色` 视为同一颜色。
- 账本没有任何可识别的小节时，会明确说"什么都没检查"，不会报"全部一致"。

## 7. 中文校对 `proofread`

只做**可机检**的部分：重复标点（`。。`、`，，`）、中文里的半角标点、引号/括号/书名号不配对、中文标点旁空格、行内全角空格、行尾空格、20 组常见错别字。

报告给出"可机检差错率（每万字，按需修改项计）"作为参考。**这不是官方质检结论**，也不替代三审三校；《图书质量管理规定》的合格线是差错率不超过万分之一。

## 8. 导出

```bash
python3 book-memory-bank/Production/Scripts/book.py export all --draft      # Word + EPUB + PDF
python3 book-memory-bank/Production/Scripts/book.py export pdf --trim 32k --style nonfiction
python3 book-memory-bank/Production/Scripts/book.py export docx
```

- **语言**：`--lang zh` 强制中文；省略时看 `projectbrief.md` 的 `**Language**`（`zh…` 为中文），再省略则按章节内容自动判定。
- **开本**：`--trim 32k`（130×184mm）、`32k-large`（140×203mm）、`16k`（185×260mm）、`16k-alt`（170×228mm）、`a5`、`a4`，也可写 `130x184mm` 或英寸 `5.5x8.5`。
- **风格**：`--style fiction`（默认）、`nonfiction`（加目录、章首右页）、`early-reader`（大字号、不齐行）。`--recto` 强制每章从右手页开始。
- **研究标记**：正文里的 `[NEED RESEARCH …]` 会阻止正式导出；`--draft` 生成 `BOOK_DRAFT.*` 审阅稿。
- **中文 Word**：自动使用 `reference-zh.docx`（宋体正文、黑体标题、首行缩进两字、1.5 倍行距、章标题居中）。
- **中文 EPUB**：语言 `zh-CN`，附中文样式（首行缩进 2em、行高 1.75）。
- **中文 PDF**：使用 `trade-zh.typ`（中文字体优先、禁则与标点挤压、破折号两字宽、首行缩进两字）。导出后自动跑 `page_fill.py` 检查版面填充，并打印 Typst 的警告。
- 导出前先 `combine_chapters.sh`（或 `.ps1` / `book.py export` 内部自动调用）合并成 `Manuscript/COMBINED.md`。

### 排版与导出注意事项

- 中文稿可以硬换行；`cjk_softbreak.lua` 会在三种导出里去掉汉字之间的软换行空格。不要手工加空格补偿。
- PDF 需要 Typst 0.15+ 与中文字体。`doctor` 会显示选用哪款字体；没有可用中文字体时导出会明确报错。
- Typst 中文排版的已知小问题（图后缩进、段首括号、间隔号行首等）见 `book-writer/references/print_layout.md` 的 Chinese books 一节；第一次出样书请目视检查。
- 参考文献：非虚构 / 教材建议用 Pandoc citeproc 按 GB/T 7714 生成文献表，再交给 Typst 排版。

## 9. 投稿与合规

- 中文投稿物料（选题申报表、内容简介、作者简介、样章、同类书比较）与出版流程见 `book-writer/references/chinese_publishing.md`。
- 在中国大陆网络平台发布 AI 生成合成内容，依《人工智能生成合成内容标识办法》第十条应主动声明并使用平台标识功能；本工具不用于规避披露，也不承诺通过任何 AI 检测。

## 10. 常见问题

| 现象 | 处理 |
|---|---|
| `These chapter file names are not recognised: …` | 文件名不是可识别的章节名（如 `第零章.md`、没有章号）；改成 `第一章.md`、`第一章 雪夜.md`、`Chapter01.md`、`序章.md`、`间章01.md` 或 `尾声.md` |
| `PDF export for a Chinese book needs a Chinese font…` | 装 Noto Serif CJK SC（Ubuntu `sudo apt install fonts-noto-cjk`；macOS `brew install --cask font-noto-serif-cjk-sc`），或确认系统有 Songti SC / SimSun |
| 中文审计说"未覆盖" | 该章被判定为日文 / 韩文等暂未覆盖的语言；或章节内容太短无法判定。检查文字语言 |
| 审计误报 | 先看上下文；确属作者风格就把规则 id 写进 `audit_ignore.txt`；或用 `voice` 学基线 |
| 连续性说"什么都没检查" | 账本缺少可识别的小节（人物 / 承诺 / 秘密 / 事实）或表头；对照第 6 节改写 |
| 导出 PDF 出现字体警告 | 警告会被原样打印；按提示换字体或忽略不影响版面的提示 |

## 11. 项目目录

```text
你的书/
├── Chapters/                  正文（第一章.md 或 Chapter01.md）
├── Outlines/                  总纲与章节大纲
├── Research/                  资料、研究标记、审计与连续性报告
├── Revisions/YYYY-MM-DD_HHMMSS/  改稿前快照
├── Manuscript/                COMBINED.md、BOOK.docx / epub / pdf
└── book-memory-bank/
    ├── Core/                  projectbrief、故事结构、人物世界、连续性账本、activeContext、progress
    ├── Style/                 style_guide.md、voice_baseline.json、audit_ignore.txt
    └── Production/            Scripts/、Print/、Vale/、AI_Generation/
```

## 12. 技术/专业书（技术档）

在 `book-memory-bank/Core/projectbrief.md` 写 `**Profile**: technical`，或在 `Genre` / `Category` 中写明“技术专著 / 专业技术 / 技术手册 / engineering handbook / programming / reference”等，book.py 会启用技术档（英文和中文书都支持）。技术档：

- 初始化跳过小说式 Story Forge 提问，按 `references/technical_book_craft.md` 确认范围、读者、系统/标准/版本与结构；
- 中文技术书另读 `references/chinese_technical_book_craft.md`；英文技术书只读核心文档；
- 模板改用 `Core/Templates/technical_*`（英文无后缀，中文 `_zh.md`）：风格指南、章节大纲、章节摘要、技术参考（存为 `Core/technical_reference.md`，替代 `world_and_characters.md`）、只含“事实”表的连续性账本；
- `audit` 只启用技术写作相关规则，跳过小说套话、对白和叙事节奏启发式，并遮罩围栏代码、行内代码、URL 和路径；
- `proofread` 同样跳过行内代码、URL 和路径；
- `context` 把 `Core/technical_reference.md` 纳入核心文件且不截断；`status` 按技术书核心文件检查；
- `export pdf` 对技术书默认使用 `--style technical`（也可显式指定），代码块、行内代码与表格有单独样式，配合 `--trim a4` 或 `--trim 16k` 更适合技术书；
- 技术书不启用 `author_rules.md` 小说人设、`study_guide_craft.md` 应试流程和 `popscience_history_rules.md` 的“禁止代码/公式”规则。

## 13. 文档索引

- [汉化计划与决策记录](./PLAN.md)
- [中文规则校准报告](./calibration.md)
- [中文标点与格式规范](../../book-writer/references/chinese_punctuation_guide.md)
- [中文去 AI 味指南](../../book-writer/references/chinese_humanizing_prose.md)
- [中文出版、投稿与合规](../../book-writer/references/chinese_publishing.md)
- [中文体裁体例](../../book-writer/references/chinese_genres.md)
- 英文原版文档：[USAGE.md](../USAGE.md)、[FEATURES.md](../FEATURES.md)、[SKILL.md](../../book-writer/SKILL.md)
