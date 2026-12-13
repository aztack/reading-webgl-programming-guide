# `E0006` WebGL/OpenGL 位于应用层与驱动层之间，哪些设计与 GPU 物理硬件强相关？

- 轨道：主线沉淀 (Mainline)
- 时间：2026-12-13T09:13:49+00:00
- 章节：`ch02`
- 页码锚点：书 P.45 (PDF P.72)
- 关联图解：[map/chapters/ch02-q1-q3-pipeline-state-hardware.html](../../map/chapters/ch02-q1-q3-pipeline-state-hardware.html)

## 核心结论

显存隔离决定 Float32Array+VBO；异构 ISA 决定运行时编译 Shader；SIMT 线程束决定 attribute(保底8槽)/uniform 分离；专用硅片决定三角形光栅化、TMU 纹理槽、ROP 深度混合开关与异步命令队列。
