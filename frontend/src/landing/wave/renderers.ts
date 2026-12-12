import { SHEET, waveMvp, type Mat4 } from "./camera";
import { COLS, ROWS, type WaveField } from "./field";

export interface WaveRenderer {
  readonly kind: "webgl" | "canvas";
  resize(width: number, height: number, dpr: number): void;
  draw(field: WaveField, time: number, float: boolean): void;
  dispose(): void;
}

/** Stage palette, as linear-ish 0-1 RGB for the shader. Keep in step with landing.css. */
const hex = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
const TOP = hex("#ffffff");
const SHADE = hex("#7acdf7"); // stage-300
const LINE = hex("#0679a9"); // stage-600

const VS = `#version 300 es
precision highp float;
layout(location = 0) in vec2 a_grid;
uniform sampler2D u_h;
uniform mat4 u_mvp;
uniform float u_frac;
uniform vec3 u_sheet;
out vec3 v_normal;
out vec2 v_uv;
out float v_row;
const vec2 SIZE = vec2(${COLS}.0, ${ROWS}.0);
float H(float c, float r) {
  return texelFetch(u_h, ivec2(clamp(c, 0.0, SIZE.x - 1.0), clamp(r, 0.0, SIZE.y - 1.0)), 0).r;
}
vec3 P(float c, float r) {
  return vec3((c / (SIZE.x - 1.0) - 0.5) * u_sheet.x, H(c, r) * u_sheet.y, -((r + u_frac) / (SIZE.y - 1.0)) * u_sheet.z);
}
void main() {
  float c = a_grid.x, r = a_grid.y;
  vec3 p = P(c, r);
  vec3 dx = P(c + 1.0, r) - P(c - 1.0, r);
  vec3 dz = P(c, r + 1.0) - P(c, r - 1.0);
  v_normal = normalize(cross(dx, dz));
  v_uv = vec2(c / (SIZE.x - 1.0), (r + u_frac) / (SIZE.y - 1.0));
  v_row = r;
  gl_Position = u_mvp * vec4(p, 1.0);
}`;

const FS = `#version 300 es
precision highp float;
in vec3 v_normal;
in vec2 v_uv;
in float v_row;
uniform vec3 u_top;
uniform vec3 u_shade;
uniform vec3 u_line;
out vec4 o;
void main() {
  vec3 n = normalize(gl_FrontFacing ? v_normal : -v_normal);
  float diff = clamp(dot(n, normalize(vec3(-0.5, 0.82, 0.38))), 0.0, 1.0);
  vec3 col = mix(u_shade, u_top, 0.25 + 0.75 * diff);
  float rr = v_row * 0.5;
  float d = abs(fract(rr + 0.5) - 0.5) / max(fwidth(rr), 1e-4);
  float line = 1.0 - clamp(d - 0.35, 0.0, 1.0);
  col = mix(col, u_line, line * (0.62 - 0.32 * v_uv.y));
  float live = 1.0 - clamp(v_row / max(fwidth(v_row) * 1.6, 1e-4), 0.0, 1.0);
  col = mix(col, u_line * 0.45, live * 0.9);
  float a = smoothstep(1.0, 0.45, v_uv.y) * smoothstep(0.02, 0.24, v_uv.x) * smoothstep(0.98, 0.76, v_uv.x);
  o = vec4(col * a, a);
}`;

function compile(gl: WebGL2RenderingContext, type: number, src: string): WebGLShader {
  const s = gl.createShader(type)!;
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) ?? "shader failed");
  return s;
}

/** The 3D wave: a lit, ruled sheet drawn with WebGL2. Throws when WebGL2 is unavailable. */
export function createGlRenderer(canvas: HTMLCanvasElement, onLost: () => void): WaveRenderer {
  const gl = canvas.getContext("webgl2", { alpha: true, antialias: true, premultipliedAlpha: true });
  if (!gl) throw new Error("WebGL2 unavailable");
  const prog = gl.createProgram()!;
  gl.attachShader(prog, compile(gl, gl.VERTEX_SHADER, VS));
  gl.attachShader(prog, compile(gl, gl.FRAGMENT_SHADER, FS));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog) ?? "link failed");

  const grid = new Float32Array(COLS * ROWS * 2);
  for (let r = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++) grid.set([c, r], (r * COLS + c) * 2);
  const idx = new Uint16Array((COLS - 1) * (ROWS - 1) * 6);
  let k = 0;
  for (let r = 0; r < ROWS - 1; r++) {
    for (let c = 0; c < COLS - 1; c++) {
      const i = r * COLS + c;
      idx.set([i, i + 1, i + COLS, i + 1, i + COLS + 1, i + COLS], k);
      k += 6;
    }
  }
  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, grid, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW);

  const tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, COLS, ROWS, 0, gl.RED, gl.FLOAT, null);

  gl.useProgram(prog);
  const u = (name: string) => gl.getUniformLocation(prog, name);
  const uMvp = u("u_mvp");
  const uFrac = u("u_frac");
  gl.uniform1i(u("u_h"), 0);
  gl.uniform3f(u("u_sheet"), SHEET.width, SHEET.height, SHEET.depth);
  gl.uniform3fv(u("u_top"), TOP);
  gl.uniform3fv(u("u_shade"), SHADE);
  gl.uniform3fv(u("u_line"), LINE);
  gl.enable(gl.DEPTH_TEST);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  gl.clearColor(0, 0, 0, 0);

  let aspect = 1;
  const lost = (e: Event) => {
    e.preventDefault();
    onLost();
  };
  canvas.addEventListener("webglcontextlost", lost);

  return {
    kind: "webgl",
    resize(width, height, dpr) {
      canvas.width = Math.max(1, Math.round(width * dpr));
      canvas.height = Math.max(1, Math.round(height * dpr));
      gl.viewport(0, 0, canvas.width, canvas.height);
      aspect = width / Math.max(1, height);
    },
    draw(field, time, float) {
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, COLS, ROWS, gl.RED, gl.FLOAT, field.heights);
      gl.uniformMatrix4fv(uMvp, false, waveMvp(aspect, time, float));
      gl.uniform1f(uFrac, field.frac);
      gl.bindVertexArray(vao);
      gl.drawElements(gl.TRIANGLES, idx.length, gl.UNSIGNED_SHORT, 0);
    },
    dispose() {
      canvas.removeEventListener("webglcontextlost", lost);
      gl.getExtension("WEBGL_lose_context")?.loseContext();
    },
  };
}

function project(m: Mat4, x: number, y: number, z: number, w: number, h: number): [number, number] {
  const cx = m[0] * x + m[4] * y + m[8] * z + m[12];
  const cy = m[1] * x + m[5] * y + m[9] * z + m[13];
  const cw = m[3] * x + m[7] * y + m[11] * z + m[15];
  return [((cx / cw + 1) / 2) * w, ((1 - cy / cw) / 2) * h];
}

/**
 * The flat fallback (phones, no WebGL2): the same history drawn as ruled ridges, back
 * to front, each filled so nearer ridges hide the ones behind.
 */
export function createCanvasRenderer(canvas: HTMLCanvasElement): WaveRenderer {
  const ctx = canvas.getContext("2d");
  let w = 1;
  let h = 1;
  let dpr = 1;
  return {
    kind: "canvas",
    resize(width, height, ratio) {
      dpr = ratio;
      w = width;
      h = height;
      canvas.width = Math.max(1, Math.round(width * dpr));
      canvas.height = Math.max(1, Math.round(height * dpr));
    },
    draw(field, time, float) {
      if (!ctx) return;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);
      const m = waveMvp(w / h, time, float);
      const fade = (x0: number, x1: number, rgb: string) => {
        const g = ctx.createLinearGradient(x0, 0, x1, 0);
        g.addColorStop(0.02, `rgba(${rgb},0)`);
        g.addColorStop(0.24, `rgba(${rgb},1)`);
        g.addColorStop(0.76, `rgba(${rgb},1)`);
        g.addColorStop(0.98, `rgba(${rgb},0)`);
        return g;
      };
      ctx.lineJoin = "round";
      const pts: [number, number][] = new Array(COLS);
      for (let r = ROWS - 2; r >= 0; r -= 2) {
        const v = (r + field.frac) / (ROWS - 1);
        const alpha = Math.min(1, Math.max(0, (1 - v) / 0.55));
        if (alpha <= 0) continue;
        const z = -v * SHEET.depth;
        for (let c = 0; c < COLS; c++) {
          const x = (c / (COLS - 1) - 0.5) * SHEET.width;
          pts[c] = project(m, x, field.heights[r * COLS + c] * SHEET.height, z, w, h);
        }
        const x0 = pts[0][0];
        const x1 = pts[COLS - 1][0];
        const [rx, ry] = project(m, SHEET.width / 2, 0, z, w, h);
        const [lx, ly] = project(m, -SHEET.width / 2, 0, z, w, h);
        ctx.beginPath();
        pts.forEach(([sx, sy], c) => (c === 0 ? ctx.moveTo(sx, sy) : ctx.lineTo(sx, sy)));
        ctx.lineTo(rx, ry);
        ctx.lineTo(lx, ly);
        ctx.closePath();
        ctx.globalAlpha = alpha;
        ctx.fillStyle = fade(x0, x1, "255,255,255");
        ctx.fill();
        ctx.beginPath();
        pts.forEach(([sx, sy], c) => (c === 0 ? ctx.moveTo(sx, sy) : ctx.lineTo(sx, sy)));
        ctx.globalAlpha = r === 0 ? 0.85 : alpha * 0.75;
        ctx.lineWidth = r === 0 ? 1.6 : 1.25;
        ctx.strokeStyle = fade(x0, x1, r === 0 ? "0,25,38" : "6,121,169");
        ctx.stroke();
        ctx.globalAlpha = 1;
      }
    },
    dispose() {},
  };
}
