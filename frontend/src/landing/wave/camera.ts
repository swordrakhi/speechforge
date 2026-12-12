/** Minimal column-major 4x4 matrix helpers for the wave (no 3D library needed). */
export type Mat4 = Float32Array;

export function multiply(a: Mat4, b: Mat4): Mat4 {
  const o = new Float32Array(16);
  for (let c = 0; c < 4; c++) {
    for (let r = 0; r < 4; r++) {
      let s = 0;
      for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k];
      o[c * 4 + r] = s;
    }
  }
  return o;
}

export function perspective(fovy: number, aspect: number, near: number, far: number): Mat4 {
  const f = 1 / Math.tan(fovy / 2);
  const nf = 1 / (near - far);
  return new Float32Array([f / aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, (far + near) * nf, -1, 0, 0, 2 * far * near * nf, 0]);
}

export function lookAt(eye: number[], target: number[], up: number[]): Mat4 {
  const z = norm([eye[0] - target[0], eye[1] - target[1], eye[2] - target[2]]);
  const x = norm(cross(up, z));
  const y = cross(z, x);
  return new Float32Array([
    x[0], y[0], z[0], 0,
    x[1], y[1], z[1], 0,
    x[2], y[2], z[2], 0,
    -dot(x, eye), -dot(y, eye), -dot(z, eye), 1,
  ]);
}

export function rotateY(a: number): Mat4 {
  const c = Math.cos(a);
  const s = Math.sin(a);
  return new Float32Array([c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0, 0, 0, 0, 1]);
}

export function rotateZ(a: number): Mat4 {
  const c = Math.cos(a);
  const s = Math.sin(a);
  return new Float32Array([c, s, 0, 0, -s, c, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
}

export function translate(x: number, y: number, z: number): Mat4 {
  return new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1]);
}

const cross = (a: number[], b: number[]) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a: number[], b: number[]) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const norm = (a: number[]) => {
  const l = Math.hypot(a[0], a[1], a[2]) || 1;
  return [a[0] / l, a[1] / l, a[2] / l];
};

/** Sheet size in world units: width, height scale, depth. */
export const SHEET = { width: 3.1, height: 0.95, depth: 2.0 };

/**
 * The wave's pose: tilted toward the viewer and turned a little, like an object
 * photographed at an angle, with a slow float when motion is allowed.
 */
export function waveMvp(aspect: number, time: number, float: boolean): Mat4 {
  // Keep the whole sheet in frame on narrow screens by widening the lens.
  const fit = Math.max(1, 1.9 / aspect);
  const fovy = 2 * Math.atan(Math.tan((27 * Math.PI) / 360) * fit);
  const proj = perspective(fovy, aspect, 0.1, 40);
  const view = lookAt([0, 1.75, 3.55], [0, -0.05, 0], [0, 1, 0]);
  const bob = float ? Math.sin(time * 0.9) * 0.035 : 0;
  const sway = float ? Math.sin(time * 0.37) * 0.03 : 0;
  const model = multiply(
    translate(0, bob, 0),
    multiply(rotateY(-0.38 + sway), multiply(rotateZ(-0.07), translate(0, 0, SHEET.depth / 2))),
  );
  return multiply(proj, multiply(view, model));
}
