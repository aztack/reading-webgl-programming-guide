# `E0004` 为什么 WebGL 底层设计成大状态机？是历史原因还是性能考虑？

- 轨道：主线沉淀 (Mainline)
- 时间：2026-12-13T09:13:49+00:00
- 章节：`ch02`
- 页码锚点：书 P.22 (PDF P.49)
- 关联图解：[map/chapters/ch02-q1-q3-pipeline-state-hardware.html](../../map/chapters/ch02-q1-q3-pipeline-state-hardware.html)

## 核心结论

源于 90 年代客户端/服务端增量指令压缩与早期硬件锁存寄存器；正面收益是同材质批量绘制免重复传参，负面代价是驱动被迫在 draw 瞬间做延迟全量校验且阻碍多线程录制。

## 展开纪要与原文依据

- **状态机本质**：`gl` 上下文内部持有全局状态表（当前 `Program`、`ARRAY_BUFFER`、激活纹理槽、深度测试开关、`clearColor` 等）。`bind* / useProgram / enable` 只是拨动插槽开关且持久驻留，`drawArrays/drawElements` 不接管线参数，而是按调用瞬间的整张状态表快照触发绘制。
- **历史成因**：源于 1992 年 SGI OpenGL 客户端/服务端（X11/GLX）网络传输架构，只发状态增量（Delta）可大幅压缩指令流带宽，且直接对应早期图形硬件的物理锁存控制寄存器。
- **性能双刃剑**：正面是同材质百余物体共享 Program/贴图时免去重复传参与跨语言封送开销；负面是现代 GPU 需把状态与 Shader 联合编译，而状态机允许在 `draw` 前一微秒任意单点篡改开关，迫使驱动在每次 `draw` 热路径做**延迟全量校验（Deferred Validation）**甚至临时重编译变体，且全局单可变上下文阻碍多核 CPU 并行录制命令。
