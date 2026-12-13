# 《WebGL Programming Guide》动态概念词典、人物档案与符号表

> 随阅读进度持续生长；检索时默认结合当前阅读页码启用防剧透保护。

## 核心概念与机制词典 (Concepts)

| 名称 | 首次出现 | 关系 / 定位 | 核心释义 |
|---|---|---|---|
| `WebGL 三语言软件栈` | 书 P.7 (PDF P.34) | HTML5 + JS + GLSL ES | HTML5 提供 <canvas> 绘图容器，JavaScript 负责 CPU 侧控制与缓冲调度，GLSL ES 编写运行在 GPU 上的顶点与片元着色器。 |
| `OpenGL ES 2.0 血统` | 书 P.5 (PDF P.32) | WebGL 1.0 规范基石 | 移除旧固定管线冗余特性，保留并强化可编程着色器（Programmable Shaders）流水线。 |
| `齐次坐标 (Homogeneous Coordinates)` | 书 P.35 (PDF P.62) | (x, y, z, w) ≡ (x/w, y/w, z/w) | 用四维向量统一表达三维点与矩阵平移/透视除法；w=1.0 对应常规三维坐标，w→0 表示无穷远。 |
| `attribute 存储限定符` | 书 P.43 (PDF P.70) | JS -> Vertex Shader (逐顶点) | 仅在顶点着色器声明为全局变量，用 getAttribLocation（失败返 -1）与 vertexAttrib[1234]f 赋值。 |
| `uniform 存储限定符` | 书 P.62 (PDF P.89) | JS -> VS / FS (单次绘制常量) | 对单次绘制的所有顶点与片元保持一致，用 getUniformLocation（失败返 null）与 uniform[1234]f 赋值。 |
| `颜色缓冲区自动重置` | 书 P.57 (PDF P.84) | Color Buffer -> (0,0,0,0) | WebGL 默认在每次绘制上屏后将颜色缓冲重置为透明黑 (0,0,0,0)，交互重绘需保存全量状态并先调 gl.clear。 |
| `WebGL 全局大状态机` | 书 P.22 (PDF P.49) | bind* / useProgram / enable -> draw* | 上下文持有持久插槽与开关，设置指令仅修改状态表，drawArrays/drawElements 按当前快照触发管线并引发驱动即时校验。 |
| `GPU 专用固定硬件单元 (Rasterizer / TMU / ROP)` | 书 P.38 (PDF P.65) | 决定 WebGL API 边界 | 光栅化器只吃点线三角形并插值 varying，TMU 决定纹理槽与2的幂优化，ROP 原子执行深度测试与透明混合。 |
