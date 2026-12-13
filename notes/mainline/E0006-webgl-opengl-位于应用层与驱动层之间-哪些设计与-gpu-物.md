# `E0006` WebGL/OpenGL 位于应用层与驱动层之间，哪些设计与 GPU 物理硬件强相关？

- 轨道：主线沉淀 (Mainline)
- 时间：2026-12-13T09:13:49+00:00
- 章节：`ch02`
- 页码锚点：书 P.45 (PDF P.72)
- 关联图解：[map/chapters/ch02-q1-q3-pipeline-state-hardware.html](../../map/chapters/ch02-q1-q3-pipeline-state-hardware.html)

## 核心结论

显存隔离决定 Float32Array+VBO；异构 ISA 决定运行时编译 Shader；SIMT 线程束决定 attribute(保底8槽)/uniform 分离；专用硅片决定三角形光栅化、TMU 纹理槽、ROP 深度混合开关与异步命令队列。

## 展开纪要与原文依据

1. **显存隔离与 DMA 传输** → 淘汰普通 JS 双精度盒装数组，强制用紧凑连续 32 位 `Float32Array` + `VBO` 常驻 VRAM（`STATIC_DRAW` 为显存池分配提示）。
2. **多厂商异构 GPU 机器码（ISA）** → 无法下发通用二进制码，只能传 GLSL 源码经浏览器 ANGLE 校验转译后由本机显卡驱动实时编译。
3. **SIMT 线程束锁步执行与物理寄存器限制** → `uniform` 走全核广播只读常量缓存，`attribute` 占每线程私有输入寄存器（故 WebGL 保底仅 8 个槽位，书 P.45），且动态 `if-else` 会触发线程束分支发散双跑代价。
4. **专用凸三角形边函数与 `2×2 Quad` 光栅硅片** → 原生只支持点/线/三角形（三点必共面且必凸），硬件自动重心插值 `varying` 并以 `2×2` 像素组差分求导选 Mipmap。
5. **专用纹理单元（TMU）与莫顿码 Z-Order 分块缓存** → 决定 `TEXTURE0..7` 并发槽上限，以及早期硬件用位移代替乘除带来的 WebGL 1.0 “2 的幂贴图”Mipmap/平铺限制。
6. **末端 ROP 原子硬件与移动端 TBDR 片上块内存** → 防数千并发片元写同像素竞争，故深度与混合做成固定硬件开关；且每帧 `gl.clear` 可免除手机 TBDR GPU 从慢显存回读旧 Tile。
7. **CPU→GPU 异步命令环形队列** → `drawArrays` 入队即返不阻塞，报错用异步 `getError`，而 `readPixels` 会强迫流水线排空停顿（Stall）。
