// 방, 병풍, 소품의 모양. 모든 물체를 코드로 만든다. 외부 모델이나 사진을 쓰지 않는다.
// 재질 이름(clay#색, gloss#색, art)을 보고 ../render/stage.py가 나무, 종이, 사기 같은 재질을 입힌다.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";

export const V = (x, y, z) => new THREE.Vector3(x, y, z);
const C = {
  wall: "#a9d3ee", floor: "#f2b33d", ink: "#2a2747",
  red: "#e0392b", blue: "#3f6fc6", yellow: "#ffcf4a", pink: "#f794ad", green: "#5bb277",
};
const EDGE = 2.5, BEND = 0.38;           // 바닥 앞 끝, 접히는 둥글기
const FRONT = EDGE + BEND;               // 아래로 떨어지는 면의 z

let seed = 7;
const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;

/* ── 재질과 도구 ── */
export function clay(color, o = {}) {
  return new THREE.MeshPhysicalMaterial({ name: "clay" + color, color, roughness: 0.58, sheen: 0.5, sheenRoughness: 0.45, sheenColor: new THREE.Color(color).lerp(new THREE.Color("#fff"), 0.55), ...o });
}
export const gloss = (color, o = {}) => new THREE.MeshPhysicalMaterial({ name: "gloss" + color, color, roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.12, ...o });
export function mesh(geo, mat, p, parent, shadow = true) {
  const m = new THREE.Mesh(geo, mat);
  if (p) m.position.copy(p);
  m.castShadow = m.receiveShadow = shadow;
  if (parent) parent.add(m);
  return m;
}
export const ball = (r, mat, p, parent, s) => { const m = mesh(new THREE.SphereGeometry(r, 48, 32), mat, p, parent); if (s) m.scale.set(...s); return m; };
export const box = (w, h, d, r, mat, p, parent) => mesh(new RoundedBoxGeometry(w, h, d, 5, r), mat, p, parent);
function lathe(points, mat, parent) {
  const curve = new THREE.SplineCurve(points.map(([x, y]) => new THREE.Vector2(x, y)));
  return mesh(new THREE.LatheGeometry(curve.getPoints(60), 72), mat, null, parent);
}
export function canvasTex(w, h, draw) {
  const c = document.createElement("canvas"); c.width = w; c.height = h;
  draw(c.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
}

// 굵기가 변하는 관: 전화기 손잡이, 소반 다리, 복주머니 끈
export class Sweep {
  constructor(n, m, mat, parent) {
    this.n = n; this.m = m;
    const g = new THREE.BufferGeometry(), idx = [], uv = [];
    for (let i = 0; i <= n; i++) for (let j = 0; j <= m; j++) uv.push(i / n, j / m);
    for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const a = i * (m + 1) + j, b = a + m + 1; idx.push(a, a + 1, b, b, a + 1, b + 1); }
    g.setIndex(idx);
    g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
    g.setAttribute("position", new THREE.Float32BufferAttribute((n + 1) * (m + 1) * 3, 3));
    g.setAttribute("normal", new THREE.Float32BufferAttribute((n + 1) * (m + 1) * 3, 3));
    this.mesh = mesh(g, mat, null, parent);
    this.mesh.frustumCulled = false;
  }
  set(curve, radius) {
    const { n, m } = this, f = curve.computeFrenetFrames(n), P = this.mesh.geometry.attributes.position, N = this.mesh.geometry.attributes.normal;
    const p = V(), v = V();
    for (let i = 0, k = 0; i <= n; i++) {
      curve.getPointAt(i / n, p);
      const r = radius(i / n), slope = (radius(Math.min(1, i / n + 0.02)) - radius(Math.max(0, i / n - 0.02))) / (0.04 * curve.getLength());
      for (let j = 0; j <= m; j++, k++) {
        const a = (j / m) * Math.PI * 2;
        v.copy(f.normals[i]).multiplyScalar(Math.cos(a)).addScaledVector(f.binormals[i], Math.sin(a));
        P.setXYZ(k, p.x + v.x * r, p.y + v.y * r, p.z + v.z * r);
        v.addScaledVector(f.tangents[i], -slope).normalize();
        N.setXYZ(k, v.x, v.y, v.z);
      }
    }
    P.needsUpdate = N.needsUpdate = true;
  }
}
export const curveOf = (pts) => new THREE.CatmullRomCurve3(pts, false, "centripetal");

/* ── 방 ── */
export function buildRoom(scene) {
  const room = new THREE.Group(); scene.add(room);
  const wide = 60;
  mesh(new THREE.PlaneGeometry(wide, 22), clay(C.wall, { roughness: 0.9, sheen: 0 }), V(0, 11, -2.9), room).name = "wall";
  box(wide, 0.3, 0.14, 0.05, clay("#fff4df", { sheen: 0 }), V(0, 0.15, -2.84), room);

  // 바닥은 앞 끝에서 둥글게 접혀 아래로 이어진다
  const floorMat = clay(C.floor, { roughness: 0.7, sheen: 0.2, side: THREE.DoubleSide });
  strip(wide, floorMat, -2.9, 0, room).name = "floor";
  return room;
}
function strip(width, mat, back, lift, parent) {
  const r = BEND + lift, prof = [[back, lift, 0, 1]];
  for (let i = 0; i <= 14; i++) { const a = (i / 14) * Math.PI / 2; prof.push([EDGE + Math.sin(a) * r, -BEND + Math.cos(a) * r, Math.sin(a), Math.cos(a)]); }
  prof.push([FRONT + lift, -30, 1, 0]);
  const pos = [], nor = [], idx = [], uv = [];
  let len = 0;
  prof.forEach(([z, y, nz, ny], i) => {
    if (i) len += Math.hypot(z - prof[i - 1][0], y - prof[i - 1][1]);
    for (const s of [-0.5, 0.5]) { pos.push(s * width, y, z); nor.push(0, ny, nz); uv.push(s + 0.5, len); }
    if (i) { const a = i * 2; idx.push(a - 2, a, a - 1, a - 1, a, a + 1); }
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  return mesh(g, mat, null, parent);
}

// 해와 산이 그려진 여섯 폭 병풍
export function buildScreen(parent) {
  const N = 6, w = 1.24, h = 3.5;
  const art = canvasTex(1536, 720, (g, W, H) => {
    g.fillStyle = "#fff3d9"; g.fillRect(0, 0, W, H);
    const sun = g.createRadialGradient(1130, 190, 20, 1130, 190, 92); sun.addColorStop(0, "#ff6b4a"); sun.addColorStop(1, "#e8402c");
    g.fillStyle = sun; g.beginPath(); g.arc(1130, 190, 92, 0, 7); g.fill();
    const hill = (color, base, peaks) => {
      g.fillStyle = color; g.beginPath(); g.moveTo(0, H); g.lineTo(0, base);
      peaks.forEach(([x, y, s]) => { g.lineTo(x - s, base); g.bezierCurveTo(x - s * 0.45, base - 10, x - s * 0.42, y, x, y); g.bezierCurveTo(x + s * 0.42, y, x + s * 0.45, base - 10, x + s, base); });
      g.lineTo(W, base); g.lineTo(W, H); g.fill();
    };
    hill("#a9d6d3", 480, [[250, 210, 210], [640, 150, 230], [1010, 300, 170], [1360, 230, 200]]);
    hill("#5fae9d", 560, [[90, 330, 180], [450, 290, 210], [850, 340, 200], [1220, 370, 190], [1500, 330, 160]]);
    hill("#2f7f86", 640, [[270, 460, 210], [690, 440, 230], [1090, 480, 200], [1450, 470, 180]]);
    g.fillStyle = "#fff"; g.globalAlpha = 0.95;
    for (const [x, y, s] of [[180, 130, 1], [860, 110, 0.8], [1390, 330, 0.9], [560, 430, 0.8]]) {
      g.beginPath(); for (const [dx, dy, r] of [[-58, 8, 26], [-22, -10, 36], [24, -6, 32], [60, 10, 24]]) { g.moveTo(x + dx * s + r * s, y + dy * s); g.arc(x + dx * s, y + dy * s, r * s, 0, 7); } g.fill();
      g.beginPath(); g.roundRect(x - 84 * s, y + 8 * s, 168 * s, 26 * s, 13 * s); g.fill();
    }
    g.globalAlpha = 1; g.strokeStyle = "#f3fbfb"; g.lineWidth = 7; g.lineCap = "round";
    for (let r = 0; r < 3; r++) for (let x = -30 + (r % 2) * 48; x < W + 50; x += 96) { g.beginPath(); g.arc(x, 718 - r * 26, 40, Math.PI * 1.08, Math.PI * 1.92); g.stroke(); }
  });
  const group = new THREE.Group(); parent.add(group);
  const frame = clay("#7b3b2a", { sheen: 0.2 }), tilt = 0.3, step = w * Math.cos(tilt);
  for (let i = 0; i < N; i++) {
    const p = new THREE.Group(); group.add(p);
    p.position.set((i - (N - 1) / 2) * step, h / 2 + 0.06, 0); p.rotation.y = i % 2 ? -tilt : tilt;
    box(w * 1.0, h, 0.09, 0.035, frame, null, p);
    const geo = new THREE.PlaneGeometry(w - 0.16, h - 0.2), uv = geo.attributes.uv;
    for (let k = 0; k < uv.count; k++) uv.setX(k, (i + uv.getX(k)) / N);
    const face = mesh(geo, new THREE.MeshPhysicalMaterial({ name: "art", map: art, roughness: 0.75 }), V(0, 0, 0.05), p);
    face.castShadow = false;
  }
  group.position.z = -2.15;
}

export function buildProps(parent) {
  // 왼쪽: 행정이가 쌓아 둔 서류와 전화기
  const L = new THREE.Group(); L.name = "left"; L.position.set(-5.35, 0, -1.1); parent.add(L);
  const sheet = clay("#fffdf8", { sheen: 0 }), covers = [C.blue, C.red, C.green, C.yellow, C.pink].map((c) => clay(c));
  const stack = (x, z, n, yaw) => {
    let y = 0;
    for (let i = 0; i < n; i++) {
      const thick = 0.09 + rnd() * 0.09, g = new THREE.Group(); L.add(g);
      g.position.set(x + (rnd() - 0.5) * 0.12, y + thick / 2, z + (rnd() - 0.5) * 0.08); g.rotation.y = yaw + (rnd() - 0.5) * 0.3;
      box(1.02, thick * 0.7, 1.24, 0.015, sheet, null, g);
      const c = covers[i % 5];
      box(1.1, 0.022, 1.32, 0.01, c, V(0, thick / 2 - 0.012, 0), g); box(1.1, 0.022, 1.32, 0.01, c, V(0, -thick / 2 + 0.012, 0), g);
      y += thick + 0.004;
    }
    return y;
  };
  stack(-0.62, -0.3, 13, 0.2); const top = stack(0.62, 0.25, 6, -0.15);
  const phone = new THREE.Group(); phone.position.set(0.62, top, 0.25); phone.rotation.y = 0.35; L.add(phone);
  const red = gloss(C.red, { roughness: 0.32 });
  const body = lathe([[0.001, 0], [0.42, 0], [0.45, 0.06], [0.36, 0.22], [0.24, 0.34], [0.001, 0.36]], red, phone); body.scale.z = 0.86;
  const dial = mesh(new THREE.CylinderGeometry(0.19, 0.2, 0.05, 40), gloss("#fff8ea"), V(0, 0.2, 0.27), phone); dial.rotation.x = 0.95;
  for (let i = 0; i < 9; i++) { const a = (i / 11) * Math.PI * 2; const d = ball(0.026, clay(C.ink), V(Math.cos(a) * 0.13, 0.03, Math.sin(a) * 0.13), dial); d.scale.y = 0.4; }
  const hs = new Sweep(30, 16, red, phone); hs.set(curveOf([V(-0.46, 0.42, 0), V(-0.3, 0.5, 0), V(0.3, 0.5, 0), V(0.46, 0.42, 0)]), () => 0.065);
  ball(0.14, red, V(-0.46, 0.4, 0), phone, [1, 0.8, 1]); ball(0.14, red, V(0.46, 0.4, 0), phone, [1, 0.8, 1]);

  // 오른쪽: 떡국 한 그릇과 귤을 올린 소반
  const T = new THREE.Group(); T.name = "table"; T.position.set(5.3, 0, -0.95); parent.add(T);
  const wood = gloss("#8d4a2b", { roughness: 0.38, clearcoat: 0.5 });
  const plate = lathe([[0.001, 0.66], [1.24, 0.66], [1.34, 0.7], [1.36, 0.78], [1.31, 0.79], [1.27, 0.74], [0.001, 0.74]], wood, T);
  plate.receiveShadow = false; // 얇은 테두리에 점선 그림자가 생기지 않게 하고, 그림자는 상판이 받는다
  mesh(new THREE.CylinderGeometry(1.265, 1.265, 0.012, 72), wood, V(0, 0.746, 0), T).castShadow = false;
  for (let i = 0; i < 4; i++) { const a = Math.PI / 4 + (i * Math.PI) / 2; const leg = new Sweep(16, 12, wood, T); leg.set(curveOf([V(Math.cos(a) * 0.85, 0.68, Math.sin(a) * 0.85), V(Math.cos(a) * 1.05, 0.36, Math.sin(a) * 1.05), V(Math.cos(a) * 0.95, 0.04, Math.sin(a) * 0.95)]), (t) => 0.1 - t * 0.03); }
  const bowl = new THREE.Group(); bowl.position.set(-0.45, 0.74, 0.12); T.add(bowl);
  const china = gloss("#fdfdff");
  lathe([[0.001, 0], [0.26, 0], [0.28, 0.07], [0.52, 0.28], [0.6, 0.5], [0.565, 0.51], [0.5, 0.34], [0.001, 0.3]], china, bowl).receiveShadow = false;
  const band = mesh(new THREE.TorusGeometry(0.585, 0.02, 12, 64), gloss(C.blue), V(0, 0.42, 0), bowl); band.rotation.x = Math.PI / 2;
  const soup = mesh(new THREE.CylinderGeometry(0.552, 0.552, 0.02, 64), gloss("#f7e8c4"), V(0, 0.42, 0), bowl);
  for (let i = 0; i < 11; i++) { const a = i * 2.4, r = 0.13 * Math.sqrt(i); const s = ball(0.13, clay("#fffefa"), V(Math.cos(a) * r, 0.45 + rnd() * 0.02, Math.sin(a) * r), bowl, [1.25, 0.26, 0.85]); s.rotation.set(rnd() * 0.3, a, rnd() * 0.3); }
  for (let i = 0; i < 9; i++) { const a = rnd() * 6.3, r = rnd() * 0.32; const o = mesh(new THREE.TorusGeometry(0.036, 0.014, 8, 20), clay("#4fae5a"), V(Math.cos(a) * r, 0.5, Math.sin(a) * r), bowl); o.rotation.x = 1.5; }
  for (let i = 0; i < 5; i++) { const y = box(0.24, 0.02, 0.04, 0.008, clay("#ffc93b"), V(-0.05 + rnd() * 0.16, 0.505, -0.08 + rnd() * 0.16), bowl); y.rotation.y = rnd() * 3; }
  const orange = clay("#ff8f1f", { roughness: 0.42, clearcoat: 0.35 }), leaf = clay("#3f9a4d");
  const mandarin = (x, y, z, r = 0.235) => { const g = new THREE.Group(); g.position.set(x, y, z); g.rotation.set(rnd() * 0.5 - 0.1, rnd() * 6, rnd() * 0.4 - 0.2); T.add(g); ball(r, orange, null, g, [1, 0.84, 1]); ball(r * 0.2, leaf, V(0, r * 0.84, 0), g, [1, 0.35, 1]); };
  mandarin(0.42, 0.94, 0.32); mandarin(0.84, 0.94, 0.12); mandarin(0.5, 0.94, -0.16); mandarin(0.6, 1.28, 0.1);
}
