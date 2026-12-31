// 무대: 방 그림 위에 종이를 펼치고, 행정이 그림을 갈아 끼워 움직인다.
// 그림은 src/render에서 뽑은 3D 렌더링이다. 길이 1은 행정이 자리에서 잰 값이고, 행정이 키는 약 3.4이다.
const Stage = (() => {
  const CAM = { y: 3.9, z: 15 }; // 렌더링할 때 쓴 카메라
  const SWEAT = { listen: [[.57, 2.41], [-.59, 2.36], [.70, 2.20]], ouch: [[.56, 2.51], [-.58, 2.46], [.69, 2.29]], write: [[.59, 1.96], [-.61, 1.91], [.72, 1.81]] }; // 표정마다 땀방울이 맺히는 자리
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const canvas = document.getElementById("kid"), g = canvas.getContext("2d"), floor = document.getElementById("floor");
  const drops = [...document.querySelectorAll(".sweat")];
  const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));
  const upto = (name, n) => Array.from({ length: n }, (_, i) => name + (i + 1));
  const BOW = upto("bow", 11), NOD = upto("nod", 3), WRITE = upto("write", 6);

  /* 그림 부르기 */
  const pics = {};
  function pic(name) {
    if (!pics[name]) {
      const i = pics[name] = new Image();
      i.src = `img/kid/${name}.webp`;
      i.done = i.decode().then(() => { i.ok = true; }, () => {});
    }
    return pics[name];
  }
  let now = "", wish = "", old = null, since = 0, fade = 0, raf = 0;
  function show(name, ms = 0) {
    wish = name;
    const i = pic(name);
    if (!i.ok) { i.done.then(() => { if (i.ok && wish === name) show(name, ms); }); return; } // 늦게 오면 오는 대로 바꾼다
    if (now === name) return;
    old = pics[now]; now = name; since = performance.now(); fade = calm ? 0 : ms;
    paint();
  }
  function paint() {
    cancelAnimationFrame(raf);
    if (!now) return;
    const k = fade ? Math.min(1, (performance.now() - since) / fade) : 1, { width: w, height: h } = canvas;
    g.imageSmoothingQuality = "high";
    g.clearRect(0, 0, w, h);
    if (k < 1 && old) g.drawImage(old, 0, 0, w, h);
    g.globalAlpha = k; g.drawImage(pics[now], 0, 0, w, h); g.globalAlpha = 1;
    if (k < 1) raf = requestAnimationFrame(paint);
  }

  /* 움직임. turn이 바뀌면 하던 동작을 그만둔다 */
  let mood = "smile", turn = 0, acting = false, finish = null, look = 0, goal = 0, timer = 0;
  const face = () => look && /smile|listen/.test(mood) ? `${mood}-${look < 0 ? "l" : "r"}${Math.abs(look)}` : mood === "write" ? "write1" : mood;
  function stop() {
    turn++; acting = false;
    const f = finish; finish = null;
    if (f) f();
    return turn;
  }
  async function run(names, ms, me) {
    for (const n of names) { show(n); await sleep(ms); if (me !== turn) return false; }
    return true;
  }
  async function idle(me) { // 눈 깜빡임과 받아쓰기
    if (calm) return;
    if (mood === "write") while (await run(WRITE, 110, me));
    while (me === turn && /listen|vow/.test(mood)) {
      await sleep(1700 + Math.random() * 2600);
      if (me !== turn || look) continue;
      show(mood + "-blink"); await sleep(120);
      if (me === turn) show(mood);
    }
  }
  const MOVES = {
    async bow(me) {
      await Promise.race([Promise.all(BOW.map((n) => pic(n).done)), sleep(2500)]);
      if (me !== turn) return;
      if (!BOW.every((n) => pics[n].ok)) return sleep(900); // 느린 통신에서는 절을 건너뛴다
      if (await run(BOW, 52, me)) { await sleep(600); if (me === turn) await run([...BOW].reverse(), 62, me); }
    },
    nod: (me) => run([...NOD, ...[...NOD].reverse()], 140, me),
    flinch: () => canvas.animate([{}, { offset: .1, translate: "0 -4%", rotate: "-3deg" }, { offset: .2, translate: "0 -3%", rotate: "3deg" }, { offset: .32, translate: "0", rotate: "-2deg" }, { offset: .46, rotate: "1.2deg" }, { offset: .62, rotate: "-.5deg" }, {}], 900).finished.catch(() => {}),
  };
  async function move(name, done) {
    const me = stop();
    if (calm) { if (done) done(); return; }
    acting = true; finish = done || null;
    show(face(), 90);
    await MOVES[name](me);
    if (me !== turn) return;
    acting = false; show(face(), 90); idle(me);
    const f = finish; finish = null;
    if (f) f();
  }
  function set(next, sweat) {
    if (next !== mood) { mood = next; show(face(), 130); idle(stop()); }
    const at = SWEAT[mood] || SWEAT.listen || [];
    drops.forEach((d, i) => {
      d.classList.toggle("on", i < sweat);
      if (at[i]) { d.style.setProperty("--x", at[i][0]); d.style.setProperty("--y", at[i][1]); }
    });
  }

  /* 마우스가 있으면 고개가 따라간다 */
  if (!calm && matchMedia("(hover: hover) and (pointer: fine)").matches) {
    const step = () => {
      if (look === goal || acting || !/smile|listen/.test(mood)) { clearInterval(timer); timer = 0; return; }
      look += Math.sign(goal - look);
      show(face(), 50);
      canvas.parentNode.style.setProperty("--look", look);
    };
    addEventListener("pointermove", (e) => {
      const b = canvas.getBoundingClientRect();
      goal = Math.max(-3, Math.min(3, Math.round((e.clientX - b.left - b.width / 2) / 170)));
      if (goal !== look && !timer) timer = setInterval(step, 48);
    }, { passive: true });
    addEventListener("load", () => setTimeout(() => ["smile", "listen"].forEach((m) => ["l", "r"].forEach((s) => upto(`${m}-${s}`, 3).forEach(pic))), 3500));
  }

  /* 행정이 앞에 펼친 종이. 바닥에 누웠다가 앞 끝에서 둥글게 꺾여 아래 페이지로 이어진다 */
  function paper({ w, h, scale, fy, paper: width }, dpr) {
    floor.width = w * dpr; floor.height = h * dpr;
    const c = floor.getContext("2d"), near = CAM.z / (CAM.z - 2.91), css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
    const line = [[.98, .03], ...Array.from({ length: 10 }, (_, i) => { const a = i / 9 * Math.PI / 2; return [2.5 + Math.sin(a) * .41, -.38 + Math.cos(a) * .41]; })]
      .map(([z, y]) => { const k = CAM.z / (CAM.z - z); return [width / 2 * k / near, fy - scale * (CAM.y - (CAM.y - y) * k)]; });
    line.push([width / 2, h + 40]);
    c.scale(dpr, dpr);
    const paint = c.createLinearGradient(0, line[0][1], 0, h), at = (i) => (line[i][1] - line[0][1]) / (h - line[0][1]);
    paint.addColorStop(0, "#f3e8d2"); paint.addColorStop(at(1), "#f9f1e1"); paint.addColorStop(at(6), "#fffcf5"); paint.addColorStop(Math.min(1, at(10)), css("--paper"));
    c.fillStyle = paint; c.shadowColor = "rgba(120, 60, 5, .42)"; c.shadowBlur = 14 * dpr; c.shadowOffsetX = 4 * dpr; c.shadowOffsetY = 2 * dpr;
    c.beginPath();
    line.forEach(([x, y]) => c.lineTo(w / 2 + x, y));
    [...line].reverse().forEach(([x, y]) => c.lineTo(w / 2 - x, y));
    c.fill();
  }

  function resize(v) {
    const dpr = Math.min(2, devicePixelRatio || 1), set = document.documentElement.style;
    for (const [k, n] of [["--stage", v.h], ["--unit", v.scale], ["--cx", v.cx], ["--fy", v.fy]]) set.setProperty(k, n + "px");
    const w = Math.min(924, Math.round(4.4 * v.scale * dpr)), h = Math.round(w * 945 / 924);
    if (canvas.width !== w) { canvas.width = w; canvas.height = h; fade = 0; paint(); }
    paper(v, dpr);
  }

  show("smile");
  if (!calm) BOW.forEach(pic);
  addEventListener("load", () => ["listen", "ouch", "vow", "write1", ...(calm ? [] : [...WRITE, ...NOD, "listen-blink", "vow-blink"])].forEach(pic));
  return { CAM, resize, set, move };
})();
