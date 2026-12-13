---
name: pdf-book-companion
description: >-
  图解优先的多轮电子书 PDF 伴读与知识沉淀技能：开局按书籍体裁绘制跨章节脉络图（如小说时间线与人物关系网、技术书分层依赖图、社科书论证骨架），在共读对话中自动将阅读游标、主线/旁支双轨问答时间线、无删减可视化 HTML 文档、术语人物卡、悬念池与随书代码实验工程沉淀到独立 Git 仓库，并内置跨会话 handoff 保存与无损续读能力。适用于带读、精读、跳读电子书 PDF、查看阅读对话时间线或保存/恢复阅读现场；单次生成静态论证演进大图用 pdf-visual-reader，单次浓缩成单文件类 GitBook 用 deep-book。
---

# PDF Book Companion（电子书 PDF 图解伴读与 Git 沉淀技能）

将一本电子书 PDF 变成**可视化、可检索、可运行实验、可随时跨会话续读**的结构化 Git 知识工程。

## 核心工作准则

1. **图解优先，少堆文字**：凡涉及 ≥3 个概念/章节关系、流程机制、人物阵营、时间先后、多维对比或代码走读，优先调用 `answer-me-with-html`（`am.mjs`）生成单页可视化 HTML 存入伴读仓库，不在聊天框刷屏长篇文字。聊天框回复保持在 **3–6 行**：一句话直白结论 + 双重页码锚点 + 图解/仓库产物绝对路径链接。
   - **排版铁律（全宽上下布局）**：严禁将横向流程图（`flow LR`）与右侧长代码块、长表格或多行卡片左右并列导致左侧看不全；包含 `flow LR` / `timeline h` / `sequence` 的面板一律设满整行 `span`（上下布局），代码走读拆分为「上方全宽流程图面板 + 下方全宽 `code` + `steps` 单栏面板」。
   - **内容完整性铁律（仓库 HTML 即完整知识库）**：聊天窗口只做精炼导航，但落盘到仓库的 HTML 页面（优先使用 `template: doc` + `style: off` 带目录侧栏模式）及 `companion_repo.py log --detail` 必须**完整收录全部问答推演、具体案例、公式拆解、正反权衡与原书勘误细节**，严禁只存干瘪提纲或为凑短句删减实质解答，保证脱离聊天记录单独打开仓库 HTML 即可读到 100% 完整内容。
2. **先立全书脉络，再进细节**：首次接入 PDF 时，必须先解析真实目录与首尾导论，按体裁选最匹配的展现方式画出**章节间真实联系**，绝不画成“第1章→第2章”流水账。
3. **主线与旁支双轨分流**：鼓励读者随时问发散/八卦/边缘支线问题；推进核心理解的入 `mainline`（主线），顺手发散或证伪探索入 `side`（旁支），支持随时 `retrack` 一键升降级。
4. **双重页码实证与防剧透门控**：校准 `page_offset = PDF页码 - 印刷页码`，统一标注 `书 P.X (PDF P.Y)`；区分原书观点与伴读推演；小说/悬疑/渐进式读物默认按当前阅读页码开启防剧透检索。
5. **Git 持续沉淀与随时 Handoff**：阅读进度、问答结论、HTML 图解、概念/人物卡、代码实验室（`labs/`）全部落盘到伴读 Git 仓库；随时可通过 `handoff save` 冻结现场并在新对话秒级 `resume`。

---

## 工具脚本定位

设 `<SKILL_DIR>` 为本 `SKILL.md` 所在目录的真实绝对路径，`<AM_SCRIPT>` 为宿主中 `answer-me-with-html/scripts/am.mjs` 的绝对路径（执行前用 `test -f` 确认一次）：

- **PDF 探测与按页提取**：`uv run "<SKILL_DIR>/scripts/pdf_probe.py" <subcommand> ...`
- **伴读 Git 仓库与时间线/Handoff 管理**：`python3 "<SKILL_DIR>/scripts/companion_repo.py" <subcommand> ...`
- **单页可视化图解渲染**：`node "<AM_SCRIPT>" render - -o "<REPO>/map/xxx.html" --no-open <<'AM_EOF' ... AM_EOF`

---

## 标准伴读工作流

### 场景 A：新书开卷（初始化仓库 + 全书脉络图）

1. **探测 PDF 结构与校准页码偏移**：
   ```bash
   uv run "<SKILL_DIR>/scripts/pdf_probe.py" inspect "<PDF_ABS_PATH>" --json
   ```
   若内嵌书签（TOC）为空，用 `pdf_probe.py pages "<PDF>" --start 1 --end 20` 提取目录页、前言与导论核实章节结构及 `page_offset`。若检测为纯扫描图片版 PDF，用 `render-page` 按需渲染关键目录/正文页并用 `view_image` 读取，如实告知局限，严禁编造原文。

2. **识别体裁并确定脉络展现方式**（详见 [references/genre-visual-playbooks.md](references/genre-visual-playbooks.md)）：
   - **小说 / 叙事文学 (`fiction`)**：双时间线（故事纪年 vs 章节叙事）+ 人物阵营关系网 + 核心悬念锚点（严禁开局剧透结局）。
   - **技术 / 工程 / 架构 (`technical`)**：`template: explorer` 分层架构下钻图或模块依赖 `flow`（标明硬前置章节 `->` 与选读深潜章节 `-->`）+ 阅读路线推荐。
   - **社科 / 商业 / 哲学 (`nonfiction`)**：核心命题论证骨架图（旧范式痛点 → 核心假说 → 各章论据 → 反例边界修正）。
   - **历史 / 传记 (`history`)**：纪年时间轴 + 多方势力因果博弈流图。
   - **数学 / 科学 / 教材 (`math-science`)**：定义—引理—定理前置拓扑 DAG + 核心符号速查。

3. **初始化伴读 Git 仓库**：
   若用户未指定路径，默认建在 `<当前工作目录>/reading-<book-slug>`：
   ```bash
   python3 "<SKILL_DIR>/scripts/companion_repo.py" init \
     --repo "<REPO>" --title "<书名>" --author "<作者>" \
     --pdf "<PDF_ABS_PATH>" --genre "<genre>" \
     --total-pages <N> --page-offset <OFFSET> \
     --chapters-json '<章节JSON数组>' --commit
   ```

4. **渲染全书脉络图并给出阅读路线建议**：
   用 `am.mjs` 将全书脉络图直接渲染至 `<REPO>/map/00-book-overview.html` 并提交 Git，向用户展示脉络图链接及 2–3 条可选阅读路线（如：① 主干速通线、② 问题驱动跳读线、③ 深度精读+实验线）。

---

### 场景 B：章节共读、主/旁支问答与知识沉淀

每次深入某个章节或回答用户提问时：

1. **按需精准读取原文**：
   用 `pdf_probe.py pages` 读取对应页码，或用 `pdf_probe.py search --max-pdf-page <当前PDF页>` 做防剧透检索。原书若有关键配图/架构图/地图，用 `pdf_probe.py render-page` 导出至 `<REPO>/map/chapters/` 查看或嵌入图解。

2. **图解作答（避免大段纯文字）**：
   将复杂机制、人物关系变化、难句公式拆解（`annot`）、方案对比（`table`）或认知修正（`flow` 的 `+`/`-` 标记）渲染为 `<REPO>/map/chapters/<slug>.html`。模板写法见 [references/genre-visual-playbooks.md](references/genre-visual-playbooks.md)。

3. **主线 / 旁支自动分流落库**（分流细则见 [references/repo-and-handoff-spec.md](references/repo-and-handoff-spec.md)）：
   - 核心机制/主线剧情/跨章洞察/实验结论 → `--track mainline`
   - 词源花絮/场外发散/枝节排错/证伪脑洞 → `--track side`（脚本自动将其 `fork_from` 挂接到最近的主线节点上）
   ```bash
   python3 "<SKILL_DIR>/scripts/companion_repo.py" log --repo "<REPO>" \
     --track mainline --chapter ch03 --pdf-page 98 \
     --question "用户问题" --conclusion "一句话核心结论" \
     --visual "map/chapters/ch03-lsm.html" --lab "labs/ch03-lsm" --commit
   ```
   当支线讨论产生重要启发或用户要求调整归属时，用 `companion_repo.py retrack --repo "<REPO>" --id E000X --track mainline|side --commit` 一键升降级。

4. **同步维护动态阅读增强资产**：
   - **动态人物档案 / 概念词典 / 符号表**：遇到新角色或核心概念时执行 `card --action add-term --kind character|concept|symbol`，自动刷新 `notes/glossary-and-cast.md`。
   - **悬念与黑盒问题池**：遇到前文埋雷或暂未展开的黑盒，执行 `card --action add-question` 挂起；后文揭晓时执行 `card --action resolve-question` 闭环并记入主线。
   - **随书代码实验室（`labs/`）**：读技术/算法/科学书时，在 `<REPO>/labs/chXX-<topic>/` 构建最小可运行验证代码并跑通测试，在 `am.mjs` 图解中通过 `src=labs/... lines=...` 联动 `steps` 逐步走读。
   - **费曼自测与批判性对冲**：每读完一章，可按需提供 1–2 道情境迁移微自测（`ask` 组件）检验盲区，并对论述/技术书补充“最强论证（Steelman）vs 时代局限与反例边界”。

---

### 场景 C：展示对话时间线（双轨视图）

当用户要求“看看时间线 / 回顾读了什么 / 展示对话脉络”或完成阶段里程碑时：

```bash
python3 "<SKILL_DIR>/scripts/companion_repo.py" timeline \
  --repo "<REPO>" --render-html "<REPO>/timeline/timeline.html" \
  --am-script "<AM_SCRIPT>" --commit
```

该命令同时刷新 `timeline/TIMELINE.md` 与可视化看板 `timeline/timeline.html`（含阅读进度条、主线垂直时间轴、主线实线 `->` 与旁支虚线 `-->` 分叉拓扑图、可搜索过滤的全量结论/悬念表），直接将 HTML 绝对路径链接返回给用户。

---

### 场景 D：Handoff 保存现场与新开对话续读

- **保存现场（`handoff save`）**：当用户说“保存现场 / handoff / 今天先读到这 / 换新对话继续”时：
  1. 先确保当前章节游标（`chapter`）与双轨时间线 HTML（`timeline --render-html`）已更新；
  2. 执行：
     ```bash
     python3 "<SKILL_DIR>/scripts/companion_repo.py" handoff save --repo "<REPO>" \
       --summary "<本轮核心进展>" --next-step "<下次建议切入章节与页码>"
     ```
  3. 向用户返回 `handoffs/LATEST.md` 链接及生成的**新开对话一键续读指令**。

- **恢复现场（`status` / `handoff resume`）**：新对话收到伴读仓库路径或恢复请求时，优先执行：
  ```bash
  python3 "<SKILL_DIR>/scripts/companion_repo.py" status --repo "<REPO>"
  ```
  秒级恢复阅读游标、已读章节、主线结论、待解悬念与 `labs/` 工程状态，无需重新全书解析，简短汇报现场后立即接续共读。

---

## 按需加载参考文档

- 需要绘制开局全书脉络图、选择体裁图型或编写 `annot`/`explorer`/`steps`/`ask` 图解草稿时，读取 [references/genre-visual-playbooks.md](references/genre-visual-playbooks.md)。
- 需要核对伴读 Git 仓库目录契约、主/旁支分流边界、防剧透门控、`labs/` 实验约定或 Handoff 字段细节时，读取 [references/repo-and-handoff-spec.md](references/repo-and-handoff-spec.md)。
