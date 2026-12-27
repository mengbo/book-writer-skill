# AGENTS.md

本仓库是 `kshanxs/book-writer-skill` 的 fork，目标是中文（zh-CN）本地化。

- **动手前先读** [`docs/zh/PLAN.md`](docs/zh/PLAN.md)：现状实测、决策记录（D1–D27）、路线图与验收标准。决策只追加、不删改。
- **架构原则**：保留上游架构，中文以外挂"语言包"的方式做加法；不改目录结构；章节文件名中英文都识别（`Chapter01.md` 或 `第一章.md` / `第一章 雪夜.md` / `序章.md` / `间章01.md` / `尾声.md`），内部归一化为章节键，同一本书保持一种风格。
- **硬约束**：
  - 只读命令永不改动章节；脚本只提示，不下判决。
  - 零第三方依赖，标准库即可运行；用本机当前 Python 版本验证（不把 Python 3.8 兼容作为验收项）。
  - 不承诺"通过 AI 检测"，不提供隐瞒 AI 使用的手段。
  - 只使用 MIT / Apache-2.0 / 公有领域来源，并登记到 [`book-writer/THIRD_PARTY_NOTICES.md`](book-writer/THIRD_PARTY_NOTICES.md)。
  - 未覆盖的语言必须明说"未覆盖"，禁止输出"没问题"。
- **提交前跑**：`python3 -m unittest discover -s tests -q`、`python3 scripts/check_repo.py`、`bash tests/test_scripts.sh`。
- **上游同步**：`upstream` 远端指向 `kshanxs/book-writer-skill`；功能分支用 `zh/<阶段>`，不直接改 `main`。
