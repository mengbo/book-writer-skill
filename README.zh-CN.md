# 📚 Book Writer（中文支持版）

**记得你整本书的 AI 写作工作室。**

从构思、起草、修改到出版物料，让角色、情节与设定从第一章到最后都保持一致。

[English](./README.md) · [中文使用指南](./docs/zh/USAGE.md) · [汉化计划与决策](./docs/zh/PLAN.md) · [校准报告](./docs/zh/calibration.md)

---

## 这是什么

本仓库是 [kshanxs/book-writer-skill](https://github.com/kshanxs/book-writer-skill)（MIT）的 fork，在**保留原版架构与全部英文能力**的前提下，加了一层中文（zh-CN）语言包。原版是英文向的写书技能；直接拿它写中文会出现字数按"词"算、连续性检索失效、破折号被误判等问题。这里把它们修好了。

## 🚀 安装

```bash
npx skills add https://github.com/mengbo/book-writer-skill --skill book-writer
```

更新：

```bash
npx skills update book-writer
```

运行环境：Python 3（只用标准库；在本机当前 Python 版本上验证）、[Pandoc](https://pandoc.org/installing.html)。导出印刷 PDF 还需要 [Typst](https://typst.app/open-source/) 与一款中文字体（Noto Serif CJK SC、思源宋体、Songti SC 或 SimSun 任一）。在工作目录运行：

```bash
python3 book-memory-bank/Production/Scripts/book.py doctor
```

会列出缺什么、以及 Typst 能看到哪款中文字体。

## 💬 开始写

直接对 AI 助手说：

```text
我们开始写一本新书
写一本 4–6 岁孩子看的绘本，主角是一只害羞的小龙
我已经有提纲了，在 ./outline.md
先看看我前三章的连贯性
帮我把第四章去一下 AI 味
把书导出成 Word 和印刷 PDF，32 开
```

初始化时它一次只问一个问题，每个问题都可以跳过。中文书稿的对话与交付都用中文。

## 中文支持清单

| 能力 | 说明 |
|---|---|
| 字数统计 | 按**字**计（汉字 + 全角标点 + 拉丁词），不再把 57 个中文字算成 7 个词 |
| 文风审计 `audit` | 81 条中文规则（71 条改编自 MIT 的 renwei，8 条自建或改编自 human-writing，2 条技术书规则），中文报告；默认限额按书稿语料校准，技术书走技术规则子集，网文可用更紧的 `webnovel` / `gufeng` / `rexue` 档 |
| 连续性 `continuity` | 读中文账本（人物 / 承诺 / 秘密 / 事实），子串匹配、单字名保护、中文颜色词、三字以上人名错字候选；也读英文账本 |
| 校对 `proofread` | 重复标点、半角标点、引号括号配对、中文标点旁空格、行内全角空格、常见错别字，给出"可机检差错率"（参考值） |
| 学文风 `voice` | 按中文字数门槛（800 / 3000 字）学习作者基线，审计时自动放宽对应限额 |
| 导出 | Word（中文模板：宋体 / 黑体、首行缩进两字、1.5 倍行距）、EPUB（zh-CN + 中文样式）、印刷 PDF（中文排版模板、毫米开本） |
| 中文排版 | 中文字体优先、首行缩进两字、禁则与标点挤压、`——` 保持两字宽、修复导出时中文软换行插入空格的问题 |
| 技术/专业书 | `Profile: technical`（中英文通用）：技术书写作规范、章节/大纲/摘要/参考/账本模板；技术档审计跳过小说规则并遮罩代码、链接与路径；中文技术书另读 `references/chinese_technical_book_craft.md` |
| 文档 | 中文标点规范、中文去 AI 味指南、中文出版与投稿、中文体裁体例、中文账本模板、中文技术书规范 |

详细用法见 [`docs/zh/USAGE.md`](./docs/zh/USAGE.md)。

## ✨ 你能得到什么

- 🧠 **跨会话记忆**：人物、情节、世界、进度存成记忆库，换会话不丢
- ✍️ **分体裁写法**：小说、非虚构、科普、历史、童书、教材、网络小说、技术/专业书
- 🗺️ **故事规划**：大纲、节奏蓝图、场景卡、人物弧线
- 🔍 **细致修改**：专项润色、改前自动快照、中文校对
- 📦 **出版物料**：内容简介、腰封语、投稿材料、封面提示词
- 📖 **能交稿的导出**：Word、EPUB、印刷级 PDF

## 🗣️ 可以这样说

| 你说 | 会发生什么 |
|---|---|
| `写第三章` | 按记忆库起草第三章 |
| `给第二章做一次对白润色` | 打磨潜台词与人物口吻 |
| `用 ./sample.md 学我的文风` | 记录你的用词与节奏基线 |
| `把第四章去一下 AI 味` | 先审计再轻改，复扫确认 |
| `冷读第一章` | 换一个"第一次读"的视角给诚实反馈 |
| `检查这本书` | 文风、连续性、研究标记一次跑完 |
| `帮我校对一遍` | 跑中文校对，给出可机检问题 |
| `导出成 Word 和 32 开 PDF` | 生成 `Manuscript/` 下的成稿 |

## 📁 你的项目

```text
你的书/
├── Chapters/          正文，一章一文件：第一章.md 或 Chapter01.md 都行（序章.md、间章01.md、尾声.md）
├── Outlines/          故事与章节大纲
├── Research/          资料与连续性报告
├── Revisions/         自动快照
├── Manuscript/        合并稿与导出成品
└── book-memory-bank/  AI 记住的东西
```

## ⚠️ 已知限制

- 中文规则阈值来自一份小语料（11 篇公有领域老文本 + 10 篇 AI 样章），是**暂定值**；见 [`docs/zh/calibration.md`](./docs/zh/calibration.md)。作者自己的 `voice` 基线优先。
- 目前只覆盖简体中文与英文；繁体、日文、韩文会被识别但不做文风检查，并明确告知"未覆盖"，不会报"没问题"。
- 不做 AI 写作检测，不承诺通过任何检测器，也不用于隐瞒 AI 使用；中国大陆平台发布请按《人工智能生成合成内容标识办法》主动声明（见 `book-writer/references/chinese_publishing.md`）。
- Typst 的中文排版仍有少量已知问题（见 `book-writer/references/print_layout.md` 的 Chinese books 一节）。
- 中文校对只覆盖可机检项，不替代三审三校。

## 📖 更多

- [中文使用指南](./docs/zh/USAGE.md)
- [汉化计划、决策与实测记录](./docs/zh/PLAN.md)
- [中文规则校准报告](./docs/zh/calibration.md)
- 中文参考文档：[中文标点与格式规范](./book-writer/references/chinese_punctuation_guide.md) · [中文去 AI 味指南](./book-writer/references/chinese_humanizing_prose.md) · [中文出版、投稿与合规](./book-writer/references/chinese_publishing.md) · [中文体裁体例](./book-writer/references/chinese_genres.md)
- [English README](./README.md) · [All features](./docs/FEATURES.md) · [Changelog](./CHANGELOG.md) · [Third-party notices](./book-writer/THIRD_PARTY_NOTICES.md)

---

<sub>MIT License · 上游作者 [Shubhanshu Shukla](https://github.com/kshanxs)；中文语言包与校准语料见 [THIRD_PARTY_NOTICES.md](./book-writer/THIRD_PARTY_NOTICES.md)。</sub>
