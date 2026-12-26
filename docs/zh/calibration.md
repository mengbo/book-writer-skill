# 中文规则层校准报告（阶段 3）

> 数据：`tests/corpus/zh/`（人写 11 篇 / 44,340 汉字，公有领域；AI 10 篇 / 25,507 汉字）
> 生成方式：`book.py` 的 `parse_prose` + `rules_zh.rates()` / `rules_zh.audit()`；单位：次 / 万汉字。
> 由 `tests/test_rules_zh.py` 守护：人写文件在默认限额下必须零命中，AI 样章必须被命中。

## 1. 做法

1. 规则数据来自 renwei（MIT，71 条），补 8 条自建 / human-writing 改编规则（标点密度、行业黑话、名词化、路标词等），共 79 条。
2. 每条规则自带 `match` / `nomatch` 正反例，测试逐条校验（`validate_examples()` 返回空）。
3. 对每条规则在两份语料上统计每万字命中率；**只要人写语料中有任何一篇超过默认限额，就把默认限额抬到人写最大值之上**。
4. renwei 的原始限额保留为 `webnovel` 档（面向网文）；默认限额（面向书稿）只在两者不同时另行记录。

## 2. 结果总览

- 人写语料：**0 / 11 篇**在默认限额下被命中（校准前是 11 / 11 篇）。
- AI 样章：**10 / 10 篇**被命中；FIX 级命中集中在 `structure.not-but`、`connector.essay`、`cliche.eye-flash` 等。
- 在网文档（`webnovel`）下，人写语料被命中的篇数会回升——那是 renwei 面向网文的原设定，不应拿来评老一辈作家的书稿。

## 3. 逐条限额（仅列语料中有命中的规则）

| 规则 | 标题 | 级别 | 默认限额 | 网文限额 | 人写均值 | 人写最大 | AI 均值 | AI 最大 | 人写超限(默认) | AI 超限(默认) | 人写超限(网文) | AI 超限(网文) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `structure.not-but` | 不是X，而是Y | high | 0 | 0 | 0.0 | 0.0 | 9.4 | 24.0 | 0 | 9 | 0 | 9 |
| `structure.not-but-loose` | 不是X，是Y | medium | 3 | 2 | 0.2 | 2.6 | 8.2 | 18.7 | 0 | 8 | 1 | 8 |
| `sublimation.this-moment` | 这一刻 | low | 3 | 3 | 0.0 | 0.0 | 2.2 | 7.1 | 0 | 5 | 0 | 5 |
| `telling.epiphany` | 终于明白 | medium | 2 | 2 | 0.0 | 0.0 | 3.6 | 12.2 | 0 | 5 | 0 | 5 |
| `connector.essay` | 论文腔连接词 | high | 0 | 0 | 0.0 | 0.0 | 3.0 | 12.6 | 0 | 4 | 0 | 4 |
| `structure.triple-repeat` | 三连排比 | medium | 6 | 2 | 2.1 | 5.8 | 3.8 | 8.1 | 0 | 4 | 6 | 6 |
| `telling.unprecedented` | 前所未有的感觉 | high | 0 | 0 | 0.0 | 0.0 | 1.7 | 9.6 | 0 | 3 | 0 | 3 |
| `zh.nonfiction.road-sign` | 论文路标词 | medium | 1 | 1 | 0.0 | 0.0 | 1.7 | 7.6 | 0 | 3 | 0 | 3 |
| `cliche.complex-emotion` | 复杂的情绪 | high | 0 | 0 | 0.0 | 0.0 | 0.7 | 3.6 | 0 | 2 | 0 | 2 |
| `cliche.eye-flash` | 眼中闪过一丝 | high | 0 | 0 | 0.0 | 0.0 | 0.7 | 3.6 | 0 | 2 | 0 | 2 |
| `cliche.heart-jolt` | 心头一紧 | medium | 3 | 3 | 0.0 | 0.0 | 1.4 | 10.8 | 0 | 2 | 0 | 2 |
| `cliche.imperceptible` | 不易察觉 | high | 0 | 0 | 0.0 | 0.0 | 1.0 | 7.2 | 0 | 2 | 0 | 2 |
| `cliche.mouth-arc` | 嘴角弧度 | high | 0 | 0 | 0.0 | 0.0 | 0.7 | 3.6 | 0 | 2 | 0 | 2 |
| `cliche.mouth-up` | 嘴角上扬 | medium | 2 | 2 | 0.0 | 0.0 | 0.7 | 3.6 | 0 | 2 | 0 | 2 |
| `cliche.silence` | 沉默片刻 | medium | 2 | 2 | 0.0 | 0.0 | 0.7 | 3.6 | 0 | 2 | 0 | 2 |
| `cliche.smile` | 微微一笑 | low | 3 | 3 | 0.0 | 0.0 | 0.7 | 4.1 | 0 | 2 | 0 | 2 |
| `structure.not-only-but` | 不仅是X，更是Y | medium | 1 | 1 | 0.0 | 0.0 | 0.8 | 4.2 | 0 | 2 | 0 | 2 |
| `telling.heart-filled` | 心中充满了 | medium | 2 | 2 | 0.0 | 0.0 | 0.7 | 3.6 | 0 | 2 | 0 | 2 |
| `cliche.a-trace-of` | 一丝/一抹+情绪 | medium | 3 | 3 | 0.0 | 0.0 | 1.1 | 10.8 | 0 | 1 | 0 | 1 |
| `cliche.breath` | 深吸一口气 | medium | 2 | 2 | 0.0 | 0.0 | 0.4 | 3.6 | 0 | 1 | 0 | 1 |
| `cliche.freeze` | 身体一僵 | medium | 3 | 3 | 0.0 | 0.0 | 0.4 | 3.6 | 0 | 1 | 0 | 1 |
| `cliche.pupil` | 瞳孔骤缩 | medium | 1 | 1 | 0.0 | 0.0 | 0.4 | 3.6 | 0 | 1 | 0 | 1 |
| `cliche.radiance` | 光芒套话 | medium | 1 | 1 | 0.0 | 0.0 | 0.4 | 3.6 | 0 | 1 | 0 | 1 |
| `cliche.time-passes` | 不知过了多久 | low | 3 | 2 | 0.2 | 2.6 | 0.7 | 7.2 | 0 | 1 | 1 | 1 |
| `dialogue.adverb-tag` | 副词+说 | medium | 4 | 3 | 0.6 | 3.7 | 2.5 | 17.9 | 0 | 1 | 1 | 3 |
| `modifier.faint` | 淡淡的 | low | 3 | 3 | 0.0 | 0.0 | 0.4 | 3.6 | 0 | 1 | 0 | 1 |
| `modifier.reduplicated-adverb` | 叠词+地 | low | 12 | 6 | 2.2 | 11.1 | 4.9 | 13.3 | 0 | 1 | 1 | 5 |
| `modifier.slightly` | 微微 | low | 6 | 4 | 0.5 | 5.8 | 2.5 | 17.9 | 0 | 1 | 1 | 1 |
| `structure.as-time-passes` | 随着……的推移 | low | 1 | 1 | 0.0 | 0.0 | 0.4 | 4.2 | 0 | 1 | 0 | 1 |
| `structure.true-x` | 真正的强大 | medium | 1 | 1 | 0.0 | 0.0 | 0.4 | 3.6 | 0 | 1 | 0 | 1 |
| `sublimation.fate-gear` | 命运的齿轮 | high | 0 | 0 | 0.0 | 0.0 | 0.4 | 3.6 | 0 | 1 | 0 | 1 |
| `zh.nonfiction.jargon` | 行业黑话 | medium | 2 | 2 | 0.0 | 0.0 | 3.4 | 33.6 | 0 | 1 | 0 | 1 |
| `cliche.weather-opening` | 天气套话 | medium | 2 | 1 | 0.2 | 1.9 | 0.0 | 0.0 | 0 | 0 | 1 | 0 |
| `connector.common` | 常见连接词 | low | 22 | 3 | 6.6 | 21.3 | 4.1 | 14.9 | 0 | 0 | 6 | 5 |
| `dialogue.ai-filler` | AI 式台词 | low | 2 | 2 | 0.2 | 2.0 | 0.0 | 0.0 | 0 | 0 | 0 | 0 |
| `dialogue.essay-connector` | 台词里的书面连接词 | medium | 5 | 1 | 1.4 | 4.5 | 0.0 | 0.0 | 0 | 0 | 5 | 0 |
| `dialogue.tag-density` | 说道/问道过密 | low | 48 | 8 | 13.1 | 47.5 | 2.9 | 14.4 | 0 | 0 | 7 | 1 |
| `modifier.intensifier` | 程度副词 | low | 13 | 6 | 2.7 | 12.3 | 1.1 | 7.2 | 0 | 0 | 2 | 1 |
| `modifier.involuntary` | 不禁/下意识 | low | 4 | 4 | 0.4 | 2.5 | 0.0 | 0.0 | 0 | 0 | 0 | 0 |
| `structure.dash` | 破折号 | low | 29 | 6 | 6.6 | 28.2 | 3.6 | 14.4 | 0 | 0 | 4 | 3 |
| `structure.idiom-stack` | 四字词堆叠 | medium | 11 | 2 | 2.0 | 10.3 | 0.0 | 0.0 | 0 | 0 | 3 | 0 |
| `structure.simile-density` | 比喻词过密 | low | 18 | 5 | 4.4 | 17.3 | 1.8 | 14.4 | 0 | 0 | 4 | 1 |
| `sublimation.ending-reflection` | 章末感悟 | medium | 3 | 0 | 0.2 | 2.4 | 0.0 | 0.0 | 0 | 0 | 1 | 0 |
| `telling.felt-emotion` | 感到+情绪 | medium | 3 | 3 | 0.2 | 1.9 | 0.0 | 0.0 | 0 | 0 | 0 | 0 |
| `zh.punct.ellipsis` | 省略号过密 | low | 67 | 67 | 11.9 | 66.0 | 1.5 | 7.1 | 0 | 0 | 0 | 0 |
| `zh.punct.exclamation` | 感叹号过密 | low | 75 | 75 | 40.0 | 74.1 | 5.9 | 35.6 | 0 | 0 | 0 | 0 |
| `zh.structure.heavy-de` | 的的不休 | low | 4 | 4 | 0.3 | 3.7 | 0.0 | 0.0 | 0 | 0 | 0 | 0 |

语料中零命中的规则 32 条（保留 renwei 限额，未做调整）：`cliche.warm-current`、`cliche.emotion-idiom`、`cliche.frozen-time`、`cliche.heartbeat`、`cliche.meaningful`、`cliche.voice`、`cliche.murmur`、`cliche.firm-gaze`、`cliche.air-smell`、`structure.rather-than`、`structure.so-called`、`structure.once-never`、`structure.self-qa`、`structure.under-the`、`structure.all-this`、`structure.like-or-like`、`structure.no-no-only`、`structure.personify`、`telling.inner-depth`、`telling.rush-to-heart`、`sublimation.beginning`、`sublimation.narrator-foreshadow`、`sublimation.maybe-this-is`、`sublimation.grand-words`、`dialogue.explain-feeling`、`modifier.adjective-stack`、`residue.chat`、`residue.markdown`、`residue.halfwidth`、`zh.punct.repeat`、`zh.nonfiction.pivot`、`zh.nonfiction.nominalization`。

## 4. 校准带来的结论

- **对老一辈中文文学，感叹号、省略号、破折号、说道、然而、仿佛、四字词堆叠都不是 AI 信号。** 人写语料里这几项的密度高于 AI 样章（例如感叹号人写均值 40.0 / 万汉字，AI 只有 5.9；省略号 11.9 对 1.5；破折号 6.6 对 3.6）。默认限额被抬到人写最大值之上，它们只在极度密集时以 REVIEW 提示；网文档仍保留 renwei 的紧限额。
- **真正有区分度的是句式和套话**：`structure.not-but`（“不是…而是…”）人写 0、AI 9/10 篇超限；`structure.not-but-loose` 人写 0、AI 8/10；`connector.essay` 人写 0、AI 4/10；`telling.unprecedented` 人写 0、AI 3/10；`cliche.eye-flash`、`cliche.complex-emotion`、`zh.nonfiction.jargon`、`zh.nonfiction.road-sign` 均为 AI 命中、人写零命中。
- **节奏类规则**：`rhythm.single-sentence`（单句段占比 > 70%）在 AI 非虚构 / 教材里几乎必中，人写为 0。
- **阈值是暂定的**：人写一侧全部是 1900–1926 年的文本，AI 一侧只有一个模型、一次采样。语料扩到当代简体文本与多模型后，必须重跑本报告并更新 `rules_zh.py` 的限额（见 `tests/corpus/zh/README.md` 第 6 节）。

## 5. 复现

```python
import sys, glob, pathlib
sys.path.insert(0, 'book-writer/assets/book-memory-bank/Production/Scripts')
import book, rules_zh
for pattern in ('tests/corpus/zh/human/*.md', 'tests/corpus/zh/ai/*.md'):
    flagged = sum(1 for p in sorted(glob.glob(pattern))
                  if rules_zh.audit(book.parse_prose(pathlib.Path(p).read_text(encoding='utf-8-sig'))))
    print(pattern, 'flagged', flagged)
```
