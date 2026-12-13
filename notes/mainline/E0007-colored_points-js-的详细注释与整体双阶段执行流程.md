# `E0007` colored_points.js 的详细注释与整体双阶段执行流程

- 轨道：主线沉淀 (Mainline)
- 时间：2026-12-13T09:13:49+00:00
- 章节：`ch02`
- 页码锚点：书 P.60 (PDF P.87)
- 关联图解：[map/chapters/ch02-q4-colored-points-diagram.html](../../map/chapters/ch02-q4-colored-points-diagram.html)
- 关联代码实验：[labs/ch02-colored-points](../../labs/ch02-colored-points)

## 核心结论

补全 120 行逐段注释与单测：拆解启动期一次性编译链接与槽位查询，以及点击期三层坐标翻转、清空重置缓冲与历史点集全量回放。

## 展开纪要与原文依据

- **源码详注升级**：已在 `labs/ch02-colored-points/colored_points.js` 补全 120 行逐段中文注释（覆盖 GLSL 精度与内置寄存器、非正方形画布三层坐标翻转公式、7 步着色器编译链接内幕、`-1` vs `null` 非对称判空、闭包捕获与全量历史点回放）。
- **承上启下伏笔**：当前点击 $N$ 个点需在 JS 循环调用 $N$ 次 `vertexAttrib3f` + $N$ 次 `drawArrays`；当顶点数升至成千上万时必须改用第 3 章的 **VBO 缓冲区对象** 一次性提交显存并单次 `drawArrays` 绘制。
