# AGENTS.md — 《WebGL Programming Guide》伴读工程规范

本仓库是《WebGL Programming Guide》（Kouichi Matsuda & Rodger Lea，全书 544 PDF 页，印刷页偏移 `page_offset = 27`）的自包含伴读知识与实验工程。任何在本仓库工作的 Agent 必须遵守以下规范。

## 1. 零外部依赖原则（Self-Contained Skills & Labs）

- 本工程依赖的技能已完整内置于仓库根目录 `.agents/skills/` 下，**严禁引用宿主全局绝对路径下的技能脚本**，确保克隆或迁移本仓库后无外部依赖即可运行：
  - 图解渲染器：`node .agents/skills/answer-me-with-html/scripts/am.mjs`
  - 伴读仓管理器：`python3 .agents/skills/pdf-book-companion/scripts/companion_repo.py`
  - PDF 探针工具：`uv run .agents/skills/pdf-book-companion/scripts/pdf_probe.py`
- `labs/` 下的所有 WebGL 示例与验证脚本保持原生 HTML / JavaScript /GLSL ES 实现，不引入外部 CDN 资源。

## 2. 可视化图解排版硬性规范（避免左右并列挤压裁剪）

- **上下布局铁律（禁止横向流程图与长内容左右并列）**：
  1. **严禁**将横向流程图（`flow LR`）与右侧很长的内容（如长代码块、长表格、多字段说明卡片）左右并列排布，防止左侧横向流程图被压缩至窄列而出现水平滚动条、看不全节点。
  2. 凡包含 `flow LR`、`timeline h` 或 `sequence` 的面板，在 `sheet` 网格中**必须独占整行全宽**（例如 `cols: 3` 时必须标注 `{span=3}`，`cols: 2` 时必须标注 `{span=2}`），与上下文面板改为**上下垂直布局**。
  3. **代码联动走读（`steps`）专项约束**：`am.mjs` 在单个面板同时包含「图 + 代码块 + `steps`」时，会在容器宽度 ≥720px 时自动启用左图（最多 45% 宽）右代码的左右并列布局。因此**禁止在含 `code` 的同一面板内放置 `flow LR`**；必须拆分为**上方独立全宽流程图面板 + 下方独立全宽 `code` + `steps`（无图单栏走读模式）面板**的上下布局。
- **仓库 HTML 内容完整性铁律（严禁只存缩写提纲）**：
  1. 对话框回复保持精炼，但沉淀进 `map/` 与 `timeline/` 的 HTML 页面**必须承载对话中产生的全部完整解答、具体案例推演、数学/坐标公式、历史与性能权衡、原书勘误实证与跨页跳转导航**，确保读者日后脱离对话窗口只打开仓库 HTML 就能看到完整上下文。
  2. 章节精读、专题问答与时间线页面默认采用 `template: doc` + `style: off`（单栏上下布局 + 自动侧边大纲导航），避免因 `sheet` 面板数限制或 45 字短句告警而删减关键技术细节；同时在调用 `companion_repo.py log` 时必须通过 `--detail` 或 `--detail-file` 写入完整解答纪要。
- **渲染零告警要求**：每次执行 `am.mjs render` 后必须检查输出，消除语法错误、连线穿节点告警（`diagram warnings`）与文风告警（`STE warnings`）。

## 3. 双重页码锚定与原书勘误规范

- 本书页码公式固定为：`PDF 页码 = 书印刷页码 + 27`（如第 2 章起始为 `书 P.9 / PDF P.36`）。所有笔记、图解与时间线节点必须同时标注书页码与 PDF 页码。
- 严格区分 `[原书明示]`、`[原书勘误]`（需给出具体页码与现代 WebGL 规范实证）与 `[工程延伸推演]`。

## 4. 主线 / 旁支双轨沉淀与 Handoff 规范

- 核心渲染管线机制、章节主干结论、GPU 硬件与状态机底层原理、随书 `labs/` 实验记入 `--track mainline`。
- 跨技术栈外延对比（如纯 D3D 演进分支）、历史轶事、临时发散验证记入 `--track side`，挂接在对应主线节点上；高价值支线可随时通过 `retrack --track mainline` 晋升。
- 每完成一章精读、一批重点答疑或用户要求保存现场时，同步刷新 `timeline/timeline.html` 与 `handoffs/LATEST.md` 并执行清晰的中文分段或里程碑 Git 提交。

