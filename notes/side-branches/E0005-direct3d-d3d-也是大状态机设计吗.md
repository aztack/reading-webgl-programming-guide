# `E0005` Direct3D (D3D) 也是大状态机设计吗？

- 轨道：旁支探索 (Side Branch)
- 时间：2026-12-13T09:13:49+00:00
- 章节：`ch02`
- 页码锚点：书 P.22 (PDF P.49)
- 分叉自节点：`E0004`
- 关联图解：[map/chapters/ch02-q1-q3-pipeline-state-hardware.html](../../map/chapters/ch02-q1-q3-pipeline-state-hardware.html)

## 核心结论

D3D9 同样是细粒度大状态机；D3D10/11 演进为四大不可变状态块半状态机；D3D12/Vulkan/WebGPU 彻底废除全局可变状态机，改用预烘烤 PSO 与多线程命令列表。

## 展开纪要与原文依据

- **第一代（D3D9 及更早，~2002）**：与传统 OpenGL 完全一样，也是细粒度全局大状态机（上百个散装 `SetRenderState` 开关）。
- **第二代（D3D10 / D3D11，2006–2009）**：演进为“半状态机”——将零散开关按硬件模块打包成 4 个创建后不可变的状态对象（`InputLayout`、`RasterizerState`、`BlendState`、`DepthStencilState`），大幅降低驱动校验成本，但 `ImmediateContext` 仍保留全局插槽绑定。
- **第三代（D3D12 / Vulkan / Metal / WebGPU，2015–至今）**：彻底废除全局可变状态机！在初始化期将着色器、顶点布局、混合、深度格式一次性预烘烤进不可变的 **PSO（Pipeline State Object / `GPURenderPipeline`）**，由多核线程各自在独立的 **Command List / `GPURenderPassEncoder`** 中无锁并行录制绘制指令。
