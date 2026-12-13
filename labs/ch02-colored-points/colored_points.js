/**
 * 第 2 章综合实验：ColoredPoints（鼠标点击动态绘点 + 象限变色 + 尺寸调节）
 * 对应原书：Listing 2.7 (书 P.51) & Listing 2.8 (书 P.59–61)
 *
 * 核心演示目标：
 * 1. 顶点着色器（Vertex Shader）通过 attribute 接收“逐顶点不同”的坐标与尺寸；
 * 2. 片元着色器（Fragment Shader）通过 uniform 接收“单次绘制一致”的 RGBA 颜色；
 * 3. 浏览器视口像素 -> Canvas 局部像素 -> WebGL 右手裁剪空间 [-1, 1] 的三层坐标转换；
 * 4. WebGL 颜色缓冲区每次上屏后默认重置为 (0,0,0,0)，因此必须在数组中保留全部历史点并全量重绘。
 */

// ==================== 1. GPU 侧着色器源码（GLSL ES 1.00） ====================
// 顶点着色器：每调用 drawArrays 画 N 个顶点，本 main() 就在 GPU 流处理器上并行执行 N 次
const VSHADER_SOURCE = `
  attribute vec4 a_Position;   // 逐顶点输入：齐次坐标 (x, y, z, w)，vertexAttrib3f 会自动补 w=1.0
  attribute float a_PointSize; // 逐顶点输入：点的像素边长（GLSL 强类型，必须传浮点数）
  void main() {
    gl_Position = a_Position;   // 必写内置变量：输出裁剪空间齐次坐标
    gl_PointSize = a_PointSize; // 可选内置变量：输出方形光栅化点的像素尺寸（默认 1.0）
  }
`;

// 片元着色器：光栅化器把点拆成 M×M 个像素片元后，每个片元并行执行一次 main()
const FSHADER_SOURCE = `
  precision mediump float;     // 片元着色器无默认 float 精度，必须显式声明 mediump/highp
  uniform vec4 u_FragColor;    // 全局一致输入：片元着色器不能用 attribute，改用 uniform 传颜色
  void main() {
    gl_FragColor = u_FragColor; // 必写内置变量：决定当前片元写入颜色缓冲区的 RGBA 值 (0.0~1.0)
  }
`;

// ==================== 2. 坐标空间换算与象限配色纯函数 ====================
/**
 * 将鼠标点击的浏览器客户区像素坐标转换为 WebGL 裁剪空间坐标 [-1.0, +1.0]
 * 注意：修正了原书 P.51 Listing 2.7 将 width 与 height 写反的勘误，支持任意非正方形画布
 */
function clientToClipSpace(clientX, clientY, rect, width, height) {
  const canvasX = clientX - rect.left;             // 步骤1：减去画布左上角偏移，得到 Canvas 像素坐标（右正下正）
  const canvasY = clientY - rect.top;
  const clipX = (canvasX - width / 2) / (width / 2);   // 步骤2：原点移至画布中心，并按半宽归一化到 [-1, 1]
  const clipY = (height / 2 - canvasY) / (height / 2); // 步骤3：翻转 Y 轴方向（Canvas 向下为正 -> WebGL 向上为正）
  return { canvasX, canvasY, clipX, clipY };
}

/**
 * 根据裁剪空间 (x, y) 所在象限选择 RGBA 颜色（分量范围均为 OpenGL 传统 0.0~1.0）
 */
function pickQuadrantColor(x, y) {
  if (x >= 0.0 && y >= 0.0) return [1.0, 0.25, 0.25, 1.0]; // 第一象限（右上）：红
  if (x < 0.0 && y < 0.0) return [0.2, 0.9, 0.45, 1.0];    // 第三象限（左下）：绿
  if (x < 0.0 && y >= 0.0) return [0.35, 0.7, 1.0, 1.0];   // 第二象限（左上）：蓝
  return [1.0, 0.85, 0.25, 1.0];                           // 第四象限（右下）：黄
}

// ==================== 3. 着色器编译与程序链接（拆解原书 initShaders 黑盒） ====================
function initProgram(gl, vsSource, fsSource) {
  const compile = (type, src) => {
    const shader = gl.createShader(type);                  // 1. 创建着色器对象槽位
    gl.shaderSource(shader, src);                          // 2. 注入 GLSL ES 源码字符串
    gl.compileShader(shader);                              // 3. 调用显卡驱动编译器编译为 GPU 指令码
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      throw new Error(gl.getShaderInfoLog(shader));        // 编译失败时提取驱动报错行号与原因
    }
    return shader;
  };
  const program = gl.createProgram();                      // 4. 创建 GPU 可执行程序容器
  gl.attachShader(program, compile(gl.VERTEX_SHADER, vsSource));   // 5. 挂载顶点着色器
  gl.attachShader(program, compile(gl.FRAGMENT_SHADER, fsSource)); // 5. 挂载片元着色器
  gl.linkProgram(program);                                 // 6. 链接双着色器符号表并分配变量槽位
  gl.useProgram(program);                                  // 7. 拨动状态机：激活该程序为当前渲染管线
  return program;
}

// ==================== 4. 主入口：状态机初始化与事件驱动重绘循环 ====================
function main() {
  const canvas = document.getElementById("webgl");
  const gl = canvas.getContext("webgl");                   // 获取 WebGL 1.0 渲染上下文（大状态机实例）
  const program = initProgram(gl, VSHADER_SOURCE, FSHADER_SOURCE);

  // 向已链接的 Program 查询变量存储位置（注意两类 API 失败返回值截然不同！）
  const a_Position = gl.getAttribLocation(program, "a_Position");   // 失败返回整数 -1
  const a_PointSize = gl.getAttribLocation(program, "a_PointSize"); // 失败返回整数 -1
  const u_FragColor = gl.getUniformLocation(program, "u_FragColor");// 失败返回对象 null（切勿用 < 0 判断！）
  if (a_Position < 0 || a_PointSize < 0 || !u_FragColor) return;

  const points = [];                                       // CPU 侧持久保存所有历史点击点（应对缓冲自动重置）
  gl.clearColor(0.05, 0.08, 0.16, 1.0);                    // 状态机设置：登记清空颜色（驻留生效，无需每次重设）
  gl.clear(gl.COLOR_BUFFER_BIT);                           // 首次用登记的深蓝色清空颜色缓冲区

  // 核心重绘函数：每次交互后全量回放历史点集
  const render = () => {
    if (document.getElementById("autoClear").checked) {
      gl.clear(gl.COLOR_BUFFER_BIT);                       // 若不清空，缓冲区已重置为透明 (0,0,0,0)，会透出白底
    }
    for (const pt of points) {
      gl.vertexAttrib3f(a_Position, pt.x, pt.y, 0.0);      // 更新当前顶点槽位坐标，第 4 分量自动补 w = 1.0
      gl.vertexAttrib1f(a_PointSize, pt.size);             // 更新当前顶点槽位尺寸
      gl.uniform4f(u_FragColor, ...pt.rgba);               // 更新片元着色器全局颜色寄存器（必须传齐 4 个 float）
      gl.drawArrays(gl.POINTS, 0, 1);                      // 按状态机当前快照触发 1 次 GPU 绘点流水线
    }
  };

  // 注册鼠标点击回调：用闭包捕获 gl / canvas / 变量位置，避免污染全局变量
  canvas.addEventListener("mousedown", (ev) => {
    const rect = canvas.getBoundingClientRect();
    const c = clientToClipSpace(ev.clientX, ev.clientY, rect, canvas.width, canvas.height);
    const size = Number(document.getElementById("pointSize").value);
    points.push({ x: c.clipX, y: c.clipY, size, rgba: pickQuadrantColor(c.clipX, c.clipY) });
    document.getElementById("readout").textContent =
      `Browser: (${ev.clientX}, ${ev.clientY})\nCanvas:  (${c.canvasX.toFixed(0)}, ${c.canvasY.toFixed(0)})\nClip:    (${c.clipX.toFixed(3)}, ${c.clipY.toFixed(3)})`;
    render();                                              // 触发全量重绘并等待事件结束合成上屏
  });
  document.getElementById("resetBtn").addEventListener("click", () => {
    points.length = 0;
    gl.clear(gl.COLOR_BUFFER_BIT);
  });
}

if (typeof window !== "undefined") window.addEventListener("DOMContentLoaded", main);
if (typeof module !== "undefined") module.exports = { clientToClipSpace, pickQuadrantColor };
