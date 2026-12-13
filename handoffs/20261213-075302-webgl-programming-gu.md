# Handoff 现场快照：《WebGL Programming Guide》

- 保存时间：2026-12-13T07:53:02+00:00
- 伴读仓库路径：`/root/sdma/source/reading-webgl-programming-guide`
- 原书 PDF 路径：`/root/sdma/source/reading-webgl-programming-guide/source/WebGL-Programming-Guide.pdf`
- 页码偏移：`page_offset = 27` (`书页码 = PDF页码 - 27`)
- 当前阅读游标：章节 `ch02` · **书 P.9 (PDF P.36)**
- 章节进度：已读 **1/11** 章（当前正在读：`ch02 2. Your First Step with WebGL（Canvas、着色器起步、attribute 与 uniform）`）

## 本轮共读摘要

完成全书 544 页目录校准（offset=+27）、第 1 章导读、GPU 管线章节映射脉络图渲染与跨章黑盒问题建档。

## 已沉淀关键主线结论（最近 8 条）

- **`E0001` [书 P.7 (PDF P.34)]** 《WebGL Programming Guide》全书 10 章与 8 个附录是如何围绕 GPU 渲染管线串联起来的？ → 全书分四阶递进：2D 顶点与矩阵破冰（Ch1-4）→ 光栅化插值与纹理/GLSL（Ch5-6）→ 3D 视锥投影、光照与矩阵栈层级（Ch7-9）→ 11 项独立高级渲染配方（Ch10），并由附录 A-G 补齐双缓冲、投影推导、左右手系与逆转置矩阵底层原理。 | 图解 `map/00-book-overview.html`

## 未闭合悬念与黑盒问题池 (Open Questions)

- **`Q001` [书 P.30 (PDF P.57)]** 辅助函数 initShaders() 内部到底如何把 GLSL 字符串编译链接成 GPU 可执行程序？（后文 Ch9.2 书P.344 揭秘）
- **`Q002` [书 P.38 (PDF P.65)]** WebGL 裁剪空间与世界空间到底是左手系还是右手系？（后文 Ch7 与 Appendix D 书P.455 揭秘）
- **`Q003` [书 P.310 (PDF P.337)]** 模型发生非均匀缩放或旋转后，为什么法向量不能直接乘模型矩阵，而要乘逆转置矩阵？（Ch8 与 Appendix E 书P.465 揭秘）

## 近期旁支探索（防止重复查证）

- 暂无旁支记录。

## 随书代码实验室 (`labs/`) 状态

- 尚未创建随书代码实验。

## 下一轮建议切入点 (Next Step)

从第 2 章 书 P.9 (PDF P.36) 开始：打通 Canvas 获取 WebGL 上下文、首个顶点/片元着色器与 attribute/uniform 传参，并在 labs/ch02-first-shaders 编写首个交互实验。

## 新开对话一键续读指令（直接复制发送）

```text
使用 $pdf-book-companion 恢复《WebGL Programming Guide》阅读现场：
伴读仓库：/root/sdma/source/reading-webgl-programming-guide
请先读取 /root/sdma/source/reading-webgl-programming-guide/handoffs/LATEST.md 或执行 status 恢复上下文，然后带我继续往下读。
```
