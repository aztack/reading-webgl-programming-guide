# 伴读 Git 仓库规范、双轨时间线分流与 Handoff 协议

## 一、伴读 Git 仓库标准目录结构

每本书对应一个独立、自包含的 Git 仓库（若用户未指定路径，默认创建在当前工作区 `<cwd>/reading-<book-slug>/`）：

```text
reading-<book-slug>/
|-- README.md                     # 自动维护的仓库门户：阅读游标、进度表、核心图解与实验入口
|-- .gitignore                    # 默认忽略大体积原始 PDF 与语言构建缓存，保持 Git 轻量可推送
|-- .companion/
|   |-- book.json                 # 书籍元数据、PDF 绝对路径、印刷页偏移(page_offset)、章节树与阅读游标
|   |-- events.jsonl              # 追加式问答事件流（记录 track=mainline|side、fork_from、结论与产物路径）
|   `-- cards.json                # 术语/人物档案(terms)、悬念/黑盒问题池(questions)、费曼自测记录(checkpoints)
|-- map/
|   |-- 00-book-overview.html     # 开局全书脉络图（answer-me-with-html 渲染）
|   `-- chapters/                 # 章节机制图解、人物演化图、难句显微镜 HTML
|-- notes/
|   |-- chapters/                 # 按章节沉淀的结构化精读笔记 (ch01.md, ch02.md...)
|   |-- mainline/                 # 主线高价值问答纪要 (E0001-xxx.md)
|   |-- side-branches/            # 旁路/支线探索纪要 (E0002-xxx.md)
|   `-- glossary-and-cast.md      # 随进度自动刷新的概念词典 / 人物档案 / 符号速查表
|-- timeline/
|   |-- TIMELINE.md               # Markdown 双轨对话时间线（主线 + 旁支表 + 悬念池）
|   `-- timeline.html             # 可视化双轨分叉时间线看板（am.mjs 渲染）
|-- labs/                         # 随书代码工程与最小复现实验（如 labs/ch03-lsm-tree/）
`-- handoffs/
    |-- LATEST.md                 # 最新阅读现场快照（新会话恢复唯一入口）
    `-- YYYYMMDD-HHMMSS-<slug>.md # 历史每次现场快照归档
```

---

## 二、主线（`mainline`）与旁支（`side`）双轨分流规则

共读过程中无需每次打断用户询问“放主线还是支线”，由 Agent 按下列标准自动判定并在回复末尾一行简报（如 `已记入[旁支 E0004]，随时可升为主线`）：

### 1. 自动归入主线（`--track mainline`）
- 直接拆解当前章节核心论点、系统机制、关键剧情转折或人物动机的问答；
- 解开前文挂起的悬念/黑盒问题（同时执行 `card --action resolve-question`）；
- 跨章节串联对比、打破旧认知误区的关键推演；
- 围绕原书核心算法/架构编写并通过验证的 `labs/` 实验结论；
- 将原书原理迁移到用户真实业务场景并形成高价值决策结论的讨论。

### 2. 自动归入旁支（`--track side`）
- 术语词源、作者八卦、历史花絮、顺手一问的背景科普；
- 与原书主线无关的本地环境排错、某门语言的语法枝节；
- 发散脑洞或证伪的死胡同猜想（保留在旁支可避免日后重复踩坑，又不稀释主线节奏）；
- 暂时偏离当前章节太远、尚未验证的外部联想。

### 3. 动态升降级（`retrack`）
- 当某个支线讨论意外挖出深刻洞见，或用户说“这个很有价值，收到主线里”：
  ```bash
  python3 "<SKILL_DIR>/scripts/companion_repo.py" retrack --repo "<REPO>" --id E0004 --track mainline --reason "反哺核心机制理解" --commit
  ```
- 当用户觉得某条主线记录太琐碎想挪到支线：同样用 `retrack --track side` 一键降级，`notes/` 下的纪要文件与双轨时间线会自动同步迁移。

---

## 三、防剧透门控（Spoiler Shield）与页码双重锚定

1. **双重页码引用格式**：
   - PDF 页码与印刷页码往往存在偏移 `offset = pdf_page - printed_page`。
   - 初始化时通过 `pdf_probe.py inspect` 获取并核实 `page_offset` 写入 `book.json`。
   - 所有笔记、时间线与图解统一标注 `书 P.42 (PDF P.56)`，方便读者无论看纸书还是电子书都能秒翻定位。
2. **防剧透门控（尤其针对小说、悬疑、传记、渐进式教材）**：
   - 在读者尚未明确允许剧透全书时，检索人物或伏笔必须附带 `--max-pdf-page <current_pdf_page>`：
     ```bash
     uv run "<SKILL_DIR>/scripts/pdf_probe.py" search "<PDF>" --query "人物名" --max-pdf-page 120 --offset 14
     ```
   - 查询本地人物/概念卡同样开启 `--spoiler-safe`：
     ```bash
     python3 "<SKILL_DIR>/scripts/companion_repo.py" card --repo "<REPO>" --action list-terms --spoiler-safe
     ```

---

## 四、随书代码实验室（`labs/`）沉淀规范

当阅读技术、算法、量化、统计或系统类电子书时：
1. 按 `labs/ch<XX>-<topic>/` 独立建子目录（例如 `labs/ch05-raft-election/`）。
2. 每个实验保持**最小自包含可运行**：附带几行运行/测试说明与确定性断言或可视化输出，直接跑通验证后再写入结论。
3. 记录问答事件时带上 `--lab labs/ch05-raft-election`，并在 `answer-me-with-html` 图解中用 `src=labs/... lines=...` 引用真实代码片段（在 `<REPO>` 目录下执行 `am.mjs` 以允许 `src=` 读取仓内代码文件）。

---

## 五、Handoff 保存现场与跨对话无缝续读协议

### 1. 何时触发 `handoff save`
- 用户明确提出“保存现场 / handoff / 今天先读到这 / 换个新窗口继续”；
- 完成一个完整大章或阶段性里程碑，上下文轮次较深时主动提醒或顺手刷新 `LATEST.md`。

### 2. 保存现场执行步骤
1. 确保当前章节游标（`chapter --current-pdf-page`）、最新问答事件（`log`）、新增术语/悬念卡（`card`）已写入仓库。
2. 刷新可视化时间线 HTML：
   ```bash
   python3 "<SKILL_DIR>/scripts/companion_repo.py" timeline --repo "<REPO>" --render-html timeline/timeline.html
   ```
3. 生成快照并自动 Git Commit：
   ```bash
   python3 "<SKILL_DIR>/scripts/companion_repo.py" handoff save --repo "<REPO>" \
     --summary "完成第3章 LSM-Tree 与 B+Tree 读写放大对比，并跑通跳表最小实验" \
     --next-step "从第4章 书P.111 (PDF P.125) 数据编码与模式演进继续" \
     --active-lab "labs/ch03-lsm-compaction/"
   ```
4. 将生成的**新开对话一键续读指令**（含伴读仓库绝对路径与 `handoffs/LATEST.md` 绝对路径）直接发给用户。

### 3. 新开对话恢复现场执行步骤（`handoff resume` / `status`）
1. 新会话收到伴读仓库路径后，**不要重新全量扫描 PDF**，只需一条命令秒级恢复全部状态：
   ```bash
   python3 "<SKILL_DIR>/scripts/companion_repo.py" status --repo "<REPO>"
   ```
   并按需读取 `<REPO>/handoffs/LATEST.md`。
2. 向用户展示简明的现场恢复卡片（当前章节页码、上次核心结论、挂起的待解悬念、下一步切入点），随即无缝进入共读状态。
