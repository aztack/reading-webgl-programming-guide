# `E0004` 为什么 WebGL 底层设计成大状态机？是历史原因还是性能考虑？

- 轨道：主线沉淀 (Mainline)
- 时间：2026-12-13T09:13:49+00:00
- 章节：`ch02`
- 页码锚点：书 P.22 (PDF P.49)
- 关联图解：[map/chapters/ch02-q1-q3-pipeline-state-hardware.html](../../map/chapters/ch02-q1-q3-pipeline-state-hardware.html)

## 核心结论

源于 90 年代客户端/服务端增量指令压缩与早期硬件锁存寄存器；正面收益是同材质批量绘制免重复传参，负面代价是驱动被迫在 draw 瞬间做延迟全量校验且阻碍多线程录制。
