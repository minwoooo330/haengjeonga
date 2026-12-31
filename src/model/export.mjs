// 모델을 GLB 파일로 내보낸다. npm install, npm run build 뒤에 export.html을 열고 단추를 누른다.
// 받은 파일은 ../render/in에 넣는다.
import * as THREE from "three";
import { GLTFExporter } from "three/examples/jsm/exporters/GLTFExporter.js";
import { buildRoom, buildScreen, buildProps } from "./room.mjs";
import { pouch, KINDS } from "./pouches.mjs";

export const models = { room: (s) => { const r = buildRoom(s); buildScreen(r); buildProps(r); } };
for (const k of KINDS) for (const open of [false, true]) models[`pouch-${k.id}${open ? "-open" : ""}`] = (s) => s.add(pouch(k, open));

async function glb(name) {
  const s = new THREE.Scene(); models[name](s); s.updateMatrixWorld(true);
  return new GLTFExporter().parseAsync(s, { binary: true, maxTextureSize: 4096 });
}
window.exportModel = glb;
document.querySelector("button").addEventListener("click", async () => {
  for (const name of Object.keys(models)) {
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([await glb(name)])); a.download = name + ".glb"; a.click();
    await new Promise((ok) => setTimeout(ok, 400));
  }
});
