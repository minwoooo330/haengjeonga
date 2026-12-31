// 복주머니 여섯 가지의 모양. 닫힌 것과 열린 것이 있다
import * as THREE from "three";
import { V, clay, gloss, mesh, ball, box, canvasTex, Sweep, curveOf } from "./room.mjs";

export const KINDS = [
  { id: "paper", cloth: "#e0392b", trim: "#ffcf4a", cord: "#2f63c4" },
  { id: "online", cloth: "#3f6fc6", trim: "#ffd564", cord: "#e0392b" },
  { id: "call", cloth: "#f0a51e", trim: "#fff6df", cord: "#d23a2c" },
  { id: "wait", cloth: "#4aa56b", trim: "#ffe07a", cord: "#e0567c" },
  { id: "word", cloth: "#ee7f9d", trim: "#fff3d0", cord: "#4a9f70" },
  { id: "etc", cloth: "#8468c4", trim: "#ffd564", cord: "#f0a51e" },
];
const ICONS = { // 금실 자수. 200×200 칸에 선으로 그린다
  paper: (g) => { g.roundRect(48, 26, 104, 148, 12); g.moveTo(72, 70); g.lineTo(128, 70); g.moveTo(72, 100); g.lineTo(128, 100); g.moveTo(72, 130); g.lineTo(108, 130); },
  online: (g) => { g.roundRect(56, 18, 88, 164, 18); g.moveTo(90, 156); g.lineTo(110, 156); g.moveTo(78, 88); g.lineTo(95, 106); g.lineTo(124, 72); },
  call: (g) => { g.moveTo(52, 44); g.bezierCurveTo(34, 60, 44, 104, 76, 134); g.bezierCurveTo(108, 164, 146, 170, 160, 150); g.lineTo(136, 122); g.lineTo(116, 132); g.bezierCurveTo(98, 124, 82, 106, 74, 88); g.lineTo(84, 70); g.closePath(); g.moveTo(112, 40); g.quadraticCurveTo(156, 44, 162, 90); },
  wait: (g) => { g.arc(100, 100, 74, 0, 7); g.moveTo(100, 54); g.lineTo(100, 102); g.lineTo(132, 120); },
  word: (g) => { g.moveTo(40, 34); g.lineTo(160, 34); g.quadraticCurveTo(176, 34, 176, 50); g.lineTo(176, 118); g.quadraticCurveTo(176, 134, 160, 134); g.lineTo(104, 134); g.lineTo(70, 168); g.lineTo(72, 134); g.lineTo(40, 134); g.quadraticCurveTo(24, 134, 24, 118); g.lineTo(24, 50); g.quadraticCurveTo(24, 34, 40, 34); g.moveTo(58, 84); g.lineTo(60, 84); g.moveTo(99, 84); g.lineTo(101, 84); g.moveTo(140, 84); g.lineTo(142, 84); },
  etc: (g) => { g.moveTo(100, 164); g.bezierCurveTo(20, 112, 24, 40, 68, 40); g.bezierCurveTo(88, 40, 100, 56, 100, 68); g.bezierCurveTo(100, 56, 112, 40, 132, 40); g.bezierCurveTo(176, 40, 180, 112, 100, 164); },
};

function sack(profile, pleat, mat, parent) { // 주름 잡힌 주머니
  const curve = new THREE.SplineCurve(profile.map(([r, y]) => new THREE.Vector2(r, y))), N = 90, M = 180;
  const pos = [], uv = [], idx = [];
  for (let i = 0; i <= N; i++) {
    const p = curve.getPoint(i / N), a = pleat(i / N, p.y);
    for (let j = 0; j <= M; j++) {
      const t = (j / M) * Math.PI * 2 - Math.PI, r = Math.max(0.0005, p.x * (1 + a * Math.cos(t * 13) + a * 0.35 * Math.cos(t * 5 + 1)));
      pos.push(Math.sin(t) * r, p.y + a * 0.16 * Math.sin(t * 13 + 0.7), Math.cos(t) * r * 0.78); uv.push(j / M, p.y / 2);
    }
  }
  for (let i = 0; i < N; i++) for (let j = 0; j < M; j++) { const a = i * (M + 1) + j, b = a + M + 1; idx.push(a, a + 1, b, b, a + 1, b + 1); }
  const g = new THREE.BufferGeometry(); g.setIndex(idx);
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); g.computeVertexNormals();
  return mesh(g, mat, null, parent);
}

export function pouch(kind, open) {
  const P = new THREE.Group();
  const tex = canvasTex(2048, 1024, (g, w, h) => {
    g.fillStyle = kind.cloth; g.fillRect(0, 0, w, h);
    g.globalAlpha = 0.13; g.fillStyle = "#fff"; // 비단 무늬
    for (let y = 0; y < 9; y++) for (let x = 0; x < 20; x++) { const cx = x * 104 + (y % 2) * 52, cy = y * 118 + 30; for (let k = 0; k < 5; k++) { const a = k * 1.2566; g.beginPath(); g.ellipse(cx + Math.cos(a) * 13, cy + Math.sin(a) * 13, 11, 8, a, 0, 7); g.fill(); } }
    g.globalAlpha = 1; g.fillStyle = kind.trim; g.fillRect(0, h - 40, w, 14); g.fillRect(0, h - 66, w, 6);
    g.save(); g.translate(w / 2 - 130, h * 0.7 - 190); g.scale(1.3, 1.9); // 옆으로 펴지는 만큼 미리 좁게 그린다
    g.lineCap = g.lineJoin = "round";
    g.beginPath(); ICONS[kind.id](g); g.strokeStyle = "rgba(60,20,0,.28)"; g.lineWidth = 19; g.stroke(); g.strokeStyle = kind.trim; g.lineWidth = 13; g.stroke();
    g.setLineDash([3, 5]); g.strokeStyle = "rgba(255,255,255,.5)"; g.lineWidth = 4; g.stroke();
    g.restore();
  });
  const cloth = clay("#fff", { map: tex, roughness: 0.42, sheen: 1, sheenRoughness: 0.35, sheenColor: new THREE.Color(kind.cloth).lerp(new THREE.Color("#fff"), 0.6), side: THREE.DoubleSide });
  const cord = clay(kind.cord, { roughness: 0.45 }), gold = gloss(kind.trim, { roughness: 0.3 });
  const line = (pts, r) => { const s = new Sweep(60, 16, cord, P); s.set(curveOf(pts), typeof r === "function" ? r : () => r); };
  const body = open
    ? [[0.001, 0.02], [0.5, 0.0], [0.93, 0.24], [1.06, 0.62], [0.98, 1.0], [0.76, 1.3], [0.66, 1.46], [0.78, 1.66], [0.95, 1.82], [0.9, 1.84], [0.7, 1.64], [0.56, 1.4], [0.6, 1.0]]
    : [[0.001, 0.02], [0.5, 0.0], [0.93, 0.24], [1.06, 0.62], [0.97, 1.0], [0.66, 1.32], [0.3, 1.52], [0.27, 1.6], [0.42, 1.8], [0.62, 1.98], [0.58, 1.99], [0.36, 1.78], [0.2, 1.6]];
  sack(body, (t, y) => (y < 0.75 ? 0 : Math.min(open ? 0.05 : 0.1, (y - 0.75) * (open ? 0.07 : 0.14))) * (t > 0.86 ? 0.8 : 1), cloth, P);
  const ny = open ? 1.46 : 1.55, nr = open ? 0.7 : 0.33;
  for (const d of [-0.045, 0.045]) { const ring = mesh(new THREE.TorusGeometry(nr, 0.05, 16, 80), cord, V(0, ny + d, 0), P); ring.rotation.x = Math.PI / 2; ring.scale.y = 0.8; }
  // 매듭과 늘어진 끈
  const z = nr * 0.8 + 0.06;
  ball(0.105, cord, V(0, ny, z + 0.02), P, [1.1, 0.9, 0.8]);
  for (const s of [-1, 1]) {
    line([V(0, ny, z), V(s * 0.24, ny + 0.17, z + 0.1), V(s * 0.46, ny + 0.08, z + 0.1), V(s * 0.36, ny - 0.1, z + 0.12), V(0, ny - 0.01, z + 0.03)], 0.048);
    const ex = s * (open ? 0.74 : 0.66), ey = 1.06, ez = open ? 0.68 : 0.66;
    line([V(0, ny, z), V(s * 0.13, ny - 0.2, z + 0.16), V(ex * 0.72, (ny + ey) / 2 - 0.02, (z + ez) / 2 + 0.14), V(ex, ey, ez)], 0.042);
    ball(0.075, gold, V(ex, ey - 0.02, ez), P);
    const tassel = new Sweep(20, 20, cord, P); tassel.set(curveOf([V(ex, ey - 0.05, ez), V(ex * 1.03, ey - 0.17, ez + 0.05), V(ex * 1.05, ey - 0.3, ez + 0.07)]), (t) => 0.05 + t * 0.045);
  }
  // 걸어 두는 끈
  line([V(-nr * 0.9, ny + 0.02, 0), V(-nr * 0.9 - 0.06, ny + 0.5, -0.05), V(-0.1, 2.78, -0.05), V(0, 2.92, -0.05), V(0.1, 2.78, -0.05), V(nr * 0.9 + 0.06, ny + 0.5, -0.05), V(nr * 0.9, ny + 0.02, 0)], 0.04);
  if (open) { // 삐져나온 쪽지
    [["#fff6df", -0.36, 0.34, 0.02], ["#ffc9d3", 0.34, -0.3, 0.06], ["#ffe07a", -0.02, 0.05, 0.16], ["#b9def8", 0.1, -0.1, -0.14]].forEach(([c, x, r, dz], i) => {
      const slip = box(0.56, 0.8, 0.035, 0.016, clay(c, { sheen: 0 }), V(x, 1.84 + (i % 2) * 0.09, dz), P); slip.rotation.set(-0.12, r * 0.5, -r);
    });
  }
  return P;
}
