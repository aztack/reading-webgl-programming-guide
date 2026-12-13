# 《WebGL Programming Guide》动态概念词典、人物档案与符号表

> 随阅读进度持续生长；检索时默认结合当前阅读页码启用防剧透保护。

## 核心概念与机制词典 (Concepts)

| 名称 | 首次出现 | 关系 / 定位 | 核心释义 |
|---|---|---|---|
| `WebGL 三语言软件栈` | 书 P.7 (PDF P.34) | HTML5 + JS + GLSL ES | HTML5 提供 <canvas> 绘图容器，JavaScript 负责 CPU 侧控制与缓冲调度，GLSL ES 编写运行在 GPU 上的顶点与片元着色器。 |
| `OpenGL ES 2.0 血统` | 书 P.5 (PDF P.32) | WebGL 1.0 规范基石 | 移除旧固定管线冗余特性，保留并强化可编程着色器（Programmable Shaders）流水线。 |
