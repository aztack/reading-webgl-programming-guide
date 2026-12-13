# `E0005` Direct3D (D3D) 也是大状态机设计吗？

- 轨道：旁支探索 (Side Branch)
- 时间：2026-12-13T09:13:49+00:00
- 章节：`ch02`
- 页码锚点：书 P.22 (PDF P.49)
- 分叉自节点：`E0004`
- 关联图解：[map/chapters/ch02-q1-q3-pipeline-state-hardware.html](../../map/chapters/ch02-q1-q3-pipeline-state-hardware.html)

## 核心结论

D3D9 同样是细粒度大状态机；D3D10/11 演进为四大不可变状态块半状态机；D3D12/Vulkan/WebGPU 彻底废除全局可变状态机，改用预烘烤 PSO 与多线程命令列表。
