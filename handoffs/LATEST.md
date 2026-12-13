# Handoff 现场快照：《WebGL Programming Guide》

- 保存时间：2026-12-13T09:13:49+00:00
- 伴读仓库路径：`/root/sdma/source/reading-webgl-programming-guide`
- 原书 PDF 路径：`/root/sdma/source/reading-webgl-programming-guide/source/WebGL-Programming-Guide.pdf`
- 页码偏移：`page_offset = 27` (`书页码 = PDF页码 - 27`)
- 当前阅读游标：章节 `ch03` · **书 P.67 (PDF P.94)**
- 章节进度：已读 **2/11** 章（当前正在读：`ch03 3. Drawing and Transforming Triangles（VBO 五步法、三角形图元与 4x4 矩阵）`）

## 本轮共读摘要

落地工程 AGENTS.md 与仓内 .agents/skills 零外部依赖规范，修复全部 HTML 为全宽上下布局，并完成 Ch02 渲染管线、大状态机/D3D 对比、GPU 硬件映射与详注版 colored_points.js 深度图解。

## 已沉淀关键主线结论（最近 8 条）

- **`E0001` [书 P.7 (PDF P.34)]** 《WebGL Programming Guide》全书 10 章与 8 个附录是如何围绕 GPU 渲染管线串联起来的？ → 全书分四阶递进：2D 顶点与矩阵破冰（Ch1-4）→ 光栅化插值与纹理/GLSL（Ch5-6）→ 3D 视锥投影、光照与矩阵栈层级（Ch7-9）→ 11 项独立高级渲染配方（Ch10），并由附录 A-G 补齐双缓冲、投影推导、左右手系与逆转置矩阵底层原理。 | 图解 `map/00-book-overview.html`
- **`E0002` [书 P.66 (PDF P.93)]** 第 2 章核心机制：JS 如何向双着色器动态传参？为什么点击画点必须用数组保存所有历史点并每次重绘？ → attribute 向顶点着色器传逐顶点数据（失败返 -1），uniform 向双着色器传全局一致数据（失败返 null）；每次事件回调上屏后颜色缓冲默认重置为 (0,0,0,0)，因此必须全量重绘。 | 图解 `map/chapters/ch02-first-step-webgl.html` | 实验 `labs/ch02-colored-points`
- **`E0003` [书 P.38 (PDF P.65)]** 场景含 1 个六面贴图红立方体与 1 个无贴图绿球体时，渲染管线完整工作流程是什么？ → 先开启深度测试并清空颜色与深度缓冲，再分两次 Draw Call 依次绑定各自 Program/VBO/纹理走完七步流水线（VS→图元裁剪→透视除法→光栅化插值→FS→ROP），由深度缓冲逐像素裁决前后遮挡。 | 图解 `map/chapters/ch02-q1-q3-pipeline-state-hardware.html`
- **`E0004` [书 P.22 (PDF P.49)]** 为什么 WebGL 底层设计成大状态机？是历史原因还是性能考虑？ → 源于 90 年代客户端/服务端增量指令压缩与早期硬件锁存寄存器；正面收益是同材质批量绘制免重复传参，负面代价是驱动被迫在 draw 瞬间做延迟全量校验且阻碍多线程录制。 | 图解 `map/chapters/ch02-q1-q3-pipeline-state-hardware.html`
- **`E0006` [书 P.45 (PDF P.72)]** WebGL/OpenGL 位于应用层与驱动层之间，哪些设计与 GPU 物理硬件强相关？ → 显存隔离决定 Float32Array+VBO；异构 ISA 决定运行时编译 Shader；SIMT 线程束决定 attribute(保底8槽)/uniform 分离；专用硅片决定三角形光栅化、TMU 纹理槽、ROP 深度混合开关与异步命令队列。 | 图解 `map/chapters/ch02-q1-q3-pipeline-state-hardware.html`
- **`E0007` [书 P.60 (PDF P.87)]** colored_points.js 的详细注释与整体双阶段执行流程 → 补全 120 行逐段注释与单测：拆解启动期一次性编译链接与槽位查询，以及点击期三层坐标翻转、清空重置缓冲与历史点集全量回放。 | 图解 `map/chapters/ch02-q4-colored-points-diagram.html` | 实验 `labs/ch02-colored-points`

## 未闭合悬念与黑盒问题池 (Open Questions)

- **`Q001` [书 P.30 (PDF P.57)]** 辅助函数 initShaders() 内部到底如何把 GLSL 字符串编译链接成 GPU 可执行程序？（后文 Ch9.2 书P.344 揭秘）
- **`Q002` [书 P.38 (PDF P.65)]** WebGL 裁剪空间与世界空间到底是左手系还是右手系？（后文 Ch7 与 Appendix D 书P.455 揭秘）
- **`Q003` [书 P.310 (PDF P.337)]** 模型发生非均匀缩放或旋转后，为什么法向量不能直接乘模型矩阵，而要乘逆转置矩阵？（Ch8 与 Appendix E 书P.465 揭秘）

## 近期旁支探索（防止重复查证）

- **`E0005`** Direct3D (D3D) 也是大状态机设计吗？ → D3D9 同样是细粒度大状态机；D3D10/11 演进为四大不可变状态块半状态机；D3D12/Vulkan/WebGPU 彻底废除全局可变状态机，改用预烘烤 PSO 与多线程命令列表。

## 随书代码实验室 (`labs/`) 状态

- 当前活跃实验：labs/ch02-colored-points/
- `labs/ch02-colored-points/`

## 下一轮建议切入点 (Next Step)

进入第 3 章《Drawing and Transforming Triangles》（书 P.67 / PDF P.94）：精读 VBO 五步标准流程、三角形图元装配模式与 4x4 齐次变换矩阵推导。

## 新开对话一键续读指令（直接复制发送）

```text
使用 $pdf-book-companion 恢复《WebGL Programming Guide》阅读现场：
伴读仓库：/root/sdma/source/reading-webgl-programming-guide
请先读取 /root/sdma/source/reading-webgl-programming-guide/handoffs/LATEST.md 或执行 status 恢复上下文，然后带我继续往下读。
```
