# 《WebGL Programming Guide》阅读对话双轨时间线

- 主线结论数：**6** | 旁支探索数：**1** | 待解悬念数：**3**
- 最近更新：2026-12-13T09:13:49+00:00

## 一、主线认知时间线 (Mainline)

### 1. `E0001` 《WebGL Programming Guide》全书 10 章与 8 个附录是如何围绕 GPU 渲染管线串联起来的？
- 时间与位置：12-13 07:52 · 章节 `ch01` · 书 P.7 (PDF P.34) · [纪要](../notes/mainline/E0001-webgl-programming-guide-全书-10-章与-8-个.md) · [图解](../map/00-book-overview.html)
- 核心结论：全书分四阶递进：2D 顶点与矩阵破冰（Ch1-4）→ 光栅化插值与纹理/GLSL（Ch5-6）→ 3D 视锥投影、光照与矩阵栈层级（Ch7-9）→ 11 项独立高级渲染配方（Ch10），并由附录 A-G 补齐双缓冲、投影推导、左右手系与逆转置矩阵底层原理。

### 2. `E0002` 第 2 章核心机制：JS 如何向双着色器动态传参？为什么点击画点必须用数组保存所有历史点并每次重绘？
- 时间与位置：12-13 08:06 · 章节 `ch02` · 书 P.66 (PDF P.93) · [纪要](../notes/mainline/E0002-第-2-章核心机制-js-如何向双着色器动态传参-为什么点击画点必须用数.md) · [图解](../map/chapters/ch02-first-step-webgl.html) · [代码实验](../labs/ch02-colored-points)
- 核心结论：attribute 向顶点着色器传逐顶点数据（失败返 -1），uniform 向双着色器传全局一致数据（失败返 null）；每次事件回调上屏后颜色缓冲默认重置为 (0,0,0,0)，因此必须全量重绘。

### 3. `E0003` 场景含 1 个六面贴图红立方体与 1 个无贴图绿球体时，渲染管线完整工作流程是什么？
- 时间与位置：12-13 09:13 · 章节 `ch02` · 书 P.38 (PDF P.65) · [纪要](../notes/mainline/E0003-场景含-1-个六面贴图红立方体与-1-个无贴图绿球体时-渲染管线完整工作.md) · [图解](../map/chapters/ch02-q1-q3-pipeline-state-hardware.html)
- 核心结论：先开启深度测试并清空颜色与深度缓冲，再分两次 Draw Call 依次绑定各自 Program/VBO/纹理走完七步流水线（VS→图元裁剪→透视除法→光栅化插值→FS→ROP），由深度缓冲逐像素裁决前后遮挡。

### 4. `E0004` 为什么 WebGL 底层设计成大状态机？是历史原因还是性能考虑？
- 时间与位置：12-13 09:13 · 章节 `ch02` · 书 P.22 (PDF P.49) · [纪要](../notes/mainline/E0004-为什么-webgl-底层设计成大状态机-是历史原因还是性能考虑.md) · [图解](../map/chapters/ch02-q1-q3-pipeline-state-hardware.html)
- 核心结论：源于 90 年代客户端/服务端增量指令压缩与早期硬件锁存寄存器；正面收益是同材质批量绘制免重复传参，负面代价是驱动被迫在 draw 瞬间做延迟全量校验且阻碍多线程录制。

### 5. `E0006` WebGL/OpenGL 位于应用层与驱动层之间，哪些设计与 GPU 物理硬件强相关？
- 时间与位置：12-13 09:13 · 章节 `ch02` · 书 P.45 (PDF P.72) · [纪要](../notes/mainline/E0006-webgl-opengl-位于应用层与驱动层之间-哪些设计与-gpu-物.md) · [图解](../map/chapters/ch02-q1-q3-pipeline-state-hardware.html)
- 核心结论：显存隔离决定 Float32Array+VBO；异构 ISA 决定运行时编译 Shader；SIMT 线程束决定 attribute(保底8槽)/uniform 分离；专用硅片决定三角形光栅化、TMU 纹理槽、ROP 深度混合开关与异步命令队列。

### 6. `E0007` colored_points.js 的详细注释与整体双阶段执行流程
- 时间与位置：12-13 09:13 · 章节 `ch02` · 书 P.60 (PDF P.87) · [纪要](../notes/mainline/E0007-colored_points-js-的详细注释与整体双阶段执行流程.md) · [图解](../map/chapters/ch02-q4-colored-points-diagram.html) · [代码实验](../labs/ch02-colored-points)
- 核心结论：补全 120 行逐段注释与单测：拆解启动期一次性编译链接与槽位查询，以及点击期三层坐标翻转、清空重置缓冲与历史点集全量回放。

## 二、旁路与支线探索 (Side Branches)

| 编号 | 分叉自 | 章节/页码 | 支线问题 | 简明结论 | 纪要 |
|---|---|---|---|---|---|
| `E0005` | `E0004` | 书 P.22 (PDF P.49) | Direct3D (D3D) 也是大状态机设计吗？ | D3D9 同样是细粒度大状态机；D3D10/11 演进为四大不可变状态块半状态机；D3D12/Vulkan/W… | [查看](../notes/side-branches/E0005-direct3d-d3d-也是大状态机设计吗.md) |

## 三、悬念与黑盒问题池 (Open & Resolved Questions)

| 编号 | 状态 | 提出位置 | 问题 | 解答 / 闭环位置 |
|---|---|---|---|---|
| `Q001` | 待揭晓 | 书 P.30 (PDF P.57) | 辅助函数 initShaders() 内部到底如何把 GLSL 字符串编译链接成 GPU 可执… | - |
| `Q002` | 待揭晓 | 书 P.38 (PDF P.65) | WebGL 裁剪空间与世界空间到底是左手系还是右手系？（后文 Ch7 与 Appendix D… | - |
| `Q003` | 待揭晓 | 书 P.310 (PDF P.337) | 模型发生非均匀缩放或旋转后，为什么法向量不能直接乘模型矩阵，而要乘逆转置矩阵？（Ch8 与 A… | - |
