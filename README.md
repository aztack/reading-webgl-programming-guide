# 《WebGL Programming Guide》电子书伴读知识库

- 作者：Kouichi Matsuda; Rodger Lea | 体裁：技术 / 工程 / 架构
- 总页数：544 PDF 页（印刷页偏移 `offset = 27`）
- 当前游标：章节 `ch03` · **书 P.67 (PDF P.94)**
- 章节完成度：**2 / 11** | 主线沉淀：**6** | 旁支探索：**1** | 待解悬念：**3**

## 核心导航入口

- 全书脉络图：[map/00-book-overview.html](map/00-book-overview.html)
- 对话双轨时间线（Markdown）：[timeline/TIMELINE.md](timeline/TIMELINE.md)
- 对话双轨时间线（可视化 HTML）：[timeline/timeline.html](timeline/timeline.html)
- 动态概念词典与人物档案：[notes/glossary-and-cast.md](notes/glossary-and-cast.md)
- 最新现场恢复快照（Handoff）：[handoffs/LATEST.md](handoffs/LATEST.md)

## 章节阅读进度

| 章节 | 标题 | 页码范围 | 状态 | 核心笔记 |
|---|---|---|---|---|
| `ch01` | 1. Overview of WebGL（WebGL 概览与三语言架构） | 书 P.1 (PDF P.28) ~ 书 P.8 (PDF P.35) | 已读完 | [笔记](notes/chapters/ch01.md) |
| `ch02` | 2. Your First Step with WebGL（Canvas、着色器起步、attribute 与 uniform） | 书 P.9 (PDF P.36) ~ 书 P.66 (PDF P.93) | 已读完 | [笔记](notes/chapters/ch02.md) |
| `ch03` | 3. Drawing and Transforming Triangles（VBO 五步法、三角形图元与 4x4 矩阵） | 书 P.67 (PDF P.94) ~ 书 P.114 (PDF P.141) | 阅读中 | - |
| `ch04` | 4. More Transformations and Basic Animation（Matrix4 复合变换与帧动画循环） | 书 P.115 (PDF P.142) ~ 书 P.136 (PDF P.163) | 待读 | - |
| `ch05` | 5. Using Colors and Texture Images（光栅化插值、varying、多属性步长与多纹理映射） | 书 P.137 (PDF P.164) ~ 书 P.190 (PDF P.217) | 待读 | - |
| `ch06` | 6. The OpenGL ES Shading Language（GLSL ES 类型、矢量矩阵、限定符与精度） | 书 P.191 (PDF P.218) ~ 书 P.224 (PDF P.251) | 待读 | - |
| `ch07` | 7. Toward the 3D World（视图矩阵、正交/透视投影、深度测试与 IBO 索引立方体） | 书 P.225 (PDF P.252) ~ 书 P.290 (PDF P.317) | 待读 | - |
| `ch08` | 8. Lighting Objects（平行光/点光源/环境光、法线逆转置矩阵与逐片元光照） | 书 P.291 (PDF P.318) ~ 书 P.322 (PDF P.349) | 待读 | - |
| `ch09` | 9. Hierarchical Objects（矩阵栈多关节层级建模与 initShaders 编译链接揭秘） | 书 P.323 (PDF P.350) ~ 书 P.356 (PDF P.383) | 待读 | - |
| `ch10` | 10. Advanced Techniques（拾取、HUD、雾、Alpha 混合、切换着色器、FBO、阴影与 OBJ 加载） | 书 P.357 (PDF P.384) ~ 书 P.436 (PDF P.463) | 待读 | - |
| `appendices` | Appendices A–H（双缓冲机制、GLSL 内置函数、投影矩阵推导、左右手系、逆转置矩阵等） | 书 P.437 (PDF P.464) ~ 书 P.480 (PDF P.507) | 待读 | - |

## 最近主线结论

- **`E0002` (书 P.66 (PDF P.93))** 第 2 章核心机制：JS 如何向双着色器动态传参？为什么点击画点必须用数组保存所有历史点并每次重绘？ → attribute 向顶点着色器传逐顶点数据（失败返 -1），uniform 向双着色器传全局一致数据（失败返 null）；每次事件回调上屏后颜色缓冲默认重置为 (0,0,0,0)，因此必须全量重绘。
- **`E0003` (书 P.38 (PDF P.65))** 场景含 1 个六面贴图红立方体与 1 个无贴图绿球体时，渲染管线完整工作流程是什么？ → 先开启深度测试并清空颜色与深度缓冲，再分两次 Draw Call 依次绑定各自 Program/VBO/纹理走完七步流水线（VS→图元裁剪→透视除法→光栅化插值→FS→ROP），由深度缓冲逐像素裁决前后遮挡。
- **`E0004` (书 P.22 (PDF P.49))** 为什么 WebGL 底层设计成大状态机？是历史原因还是性能考虑？ → 源于 90 年代客户端/服务端增量指令压缩与早期硬件锁存寄存器；正面收益是同材质批量绘制免重复传参，负面代价是驱动被迫在 draw 瞬间做延迟全量校验且阻碍多线程录制。
- **`E0006` (书 P.45 (PDF P.72))** WebGL/OpenGL 位于应用层与驱动层之间，哪些设计与 GPU 物理硬件强相关？ → 显存隔离决定 Float32Array+VBO；异构 ISA 决定运行时编译 Shader；SIMT 线程束决定 attribute(保底8槽)/uniform 分离；专用硅片决定三角形光栅化、TMU 纹理槽、ROP 深度混合开关与异步命令队列。
- **`E0007` (书 P.60 (PDF P.87))** colored_points.js 的详细注释与整体双阶段执行流程 → 补全 120 行逐段注释与单测：拆解启动期一次性编译链接与槽位查询，以及点击期三层坐标翻转、清空重置缓冲与历史点集全量回放。

## 随书代码实验室 (`labs/`)

- `labs/ch02-colored-points/`
