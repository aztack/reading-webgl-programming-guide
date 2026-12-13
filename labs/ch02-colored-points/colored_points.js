const VSHADER_SOURCE = `
  attribute vec4 a_Position;
  attribute float a_PointSize;
  void main() {
    gl_Position = a_Position;
    gl_PointSize = a_PointSize;
  }
`;

const FSHADER_SOURCE = `
  precision mediump float;
  uniform vec4 u_FragColor;
  void main() {
    gl_FragColor = u_FragColor;
  }
`;

function clientToClipSpace(clientX, clientY, rect, width, height) {
  const canvasX = clientX - rect.left;
  const canvasY = clientY - rect.top;
  const clipX = (canvasX - width / 2) / (width / 2);
  const clipY = (height / 2 - canvasY) / (height / 2);
  return { canvasX, canvasY, clipX, clipY };
}

function pickQuadrantColor(x, y) {
  if (x >= 0.0 && y >= 0.0) return [1.0, 0.25, 0.25, 1.0];
  if (x < 0.0 && y < 0.0) return [0.2, 0.9, 0.45, 1.0];
  if (x < 0.0 && y >= 0.0) return [0.35, 0.7, 1.0, 1.0];
  return [1.0, 0.85, 0.25, 1.0];
}

function initProgram(gl, vsSource, fsSource) {
  const compile = (type, src) => {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, src);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      throw new Error(gl.getShaderInfoLog(shader));
    }
    return shader;
  };
  const program = gl.createProgram();
  gl.attachShader(program, compile(gl.VERTEX_SHADER, vsSource));
  gl.attachShader(program, compile(gl.FRAGMENT_SHADER, fsSource));
  gl.linkProgram(program);
  gl.useProgram(program);
  return program;
}

function main() {
  const canvas = document.getElementById("webgl");
  const gl = canvas.getContext("webgl");
  const program = initProgram(gl, VSHADER_SOURCE, FSHADER_SOURCE);

  const a_Position = gl.getAttribLocation(program, "a_Position");
  const a_PointSize = gl.getAttribLocation(program, "a_PointSize");
  const u_FragColor = gl.getUniformLocation(program, "u_FragColor");
  if (a_Position < 0 || a_PointSize < 0 || !u_FragColor) return;

  const points = [];
  gl.clearColor(0.05, 0.08, 0.16, 1.0);
  gl.clear(gl.COLOR_BUFFER_BIT);

  const render = () => {
    if (document.getElementById("autoClear").checked) {
      gl.clear(gl.COLOR_BUFFER_BIT);
    }
    for (const pt of points) {
      gl.vertexAttrib3f(a_Position, pt.x, pt.y, 0.0);
      gl.vertexAttrib1f(a_PointSize, pt.size);
      gl.uniform4f(u_FragColor, ...pt.rgba);
      gl.drawArrays(gl.POINTS, 0, 1);
    }
  };

  canvas.addEventListener("mousedown", (ev) => {
    const rect = canvas.getBoundingClientRect();
    const c = clientToClipSpace(ev.clientX, ev.clientY, rect, canvas.width, canvas.height);
    const size = Number(document.getElementById("pointSize").value);
    points.push({ x: c.clipX, y: c.clipY, size, rgba: pickQuadrantColor(c.clipX, c.clipY) });
    document.getElementById("readout").textContent =
      `Browser: (${ev.clientX}, ${ev.clientY})\nCanvas:  (${c.canvasX.toFixed(0)}, ${c.canvasY.toFixed(0)})\nClip:    (${c.clipX.toFixed(3)}, ${c.clipY.toFixed(3)})`;
    render();
  });
  document.getElementById("resetBtn").addEventListener("click", () => {
    points.length = 0;
    gl.clear(gl.COLOR_BUFFER_BIT);
  });
}

if (typeof window !== "undefined") window.addEventListener("DOMContentLoaded", main);
if (typeof module !== "undefined") module.exports = { clientToClipSpace, pickQuadrantColor };
