// 행정이의 그림일기(1080×1350). 화면에 보이는 것과 저장되는 이미지가 같다.
const Diary = (() => {
  const W = 1080, H = 1350, COLS = 10, ROWS = 5, CELL = 91;
  const X = 85, GRID_Y = 598, INK = "#22284a", LINE = "#7dbb8c", RED = "#d8392b";
  const KID = "Gaegu, sans-serif", BRUSH = "'Yeon Sung', sans-serif";
  let base = null, cells = [];

  const load = (src) => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; });

  // 원고지처럼 한 칸에 한 글자. 줄 첫 칸의 띄어쓰기는 버린다.
  function layout(text) {
    const out = [];
    let n = 0;
    for (const ch of Array.from(text)) {
      if (ch === " " && n % COLS === 0) continue;
      if (n >= COLS * ROWS) break;
      out.push([ch, n++]);
    }
    return out;
  }

  function dateLine() {
    const first = new Date(2027, 0, 1), now = new Date(), d = now > first ? now : first;
    return `${d.getFullYear()}년 ${d.getMonth() + 1}월 ${d.getDate()}일 ${"일월화수목금토"[d.getDay()]}요일`;
  }

  async function prepare(text, closing) {
    cells = layout(text);
    const [scene] = await Promise.all([
      load("img/diary.webp").catch(() => null), // 그림이 안 오면 바탕색만 칠한다
      document.fonts.load(`700 40px Gaegu`, text + closing + "날씨귀가간질년월일요올해는꼭고쳐야겠다행정이씀.: 0123456789"),
      document.fonts.load(`40px 'Yeon Sung'`, "행정아, 올해는 제발 약속"),
      document.fonts.load(`700 40px Pretendard`, "내가바꾸고싶은행정불편한줄"),
    ]);
    base = document.createElement("canvas");
    base.width = W; base.height = H;
    const g = base.getContext("2d");
    g.fillStyle = "#f6bb52"; g.fillRect(0, 0, W, H);
    g.fillStyle = "#fff"; g.beginPath(); g.roundRect(44, 44, W - 88, H - 128, 30); g.fill();

    g.strokeStyle = LINE; g.lineWidth = 4;
    const right = X + CELL * COLS;
    // 날짜와 날씨
    g.fillStyle = INK; g.font = `700 47px ${KID}`; g.textBaseline = "middle";
    g.fillText(dateLine(), X + 8, 104);
    g.textAlign = "right"; g.fillText("날씨: 귀가 간질간질", right - 8, 104); g.textAlign = "left";

    // 그림 칸
    const top = 144, high = 430;
    g.save();
    g.beginPath(); g.rect(X, top, right - X, high); g.clip();
    g.fillStyle = "#bfdae1"; g.fillRect(X, top, right - X, high);
    if (scene) g.drawImage(scene, X, top, right - X, high);
    g.restore();
    g.save();
    g.shadowColor = "rgba(60,40,20,.3)"; g.shadowBlur = 26; g.shadowOffsetY = 12;
    g.fillStyle = "#fff"; g.beginPath(); g.roundRect(X + 420, top + 40, 450, 224, 56); g.fill();
    g.shadowColor = "transparent"; g.beginPath(); g.moveTo(X + 424, top + 128); g.quadraticCurveTo(X + 398, top + 168, X + 372, top + 176); g.quadraticCurveTo(X + 404, top + 190, X + 440, top + 184); g.lineTo(X + 440, top + 128); g.closePath(); g.fill();
    g.restore();
    g.fillStyle = INK; g.font = `92px ${BRUSH}`; g.textAlign = "center";
    g.fillText("행정아,", X + 645, top + 104); g.fillText("올해는 제발", X + 645, top + 202);
    g.strokeStyle = LINE; g.lineWidth = 4; g.strokeRect(X, top, right - X, high);

    // 글자 칸
    g.strokeRect(X, GRID_Y, CELL * COLS, CELL * ROWS);
    g.lineWidth = 2.5; g.beginPath();
    for (let i = 1; i < COLS; i++) { g.moveTo(X + i * CELL, GRID_Y); g.lineTo(X + i * CELL, GRID_Y + CELL * ROWS); }
    for (let i = 1; i < ROWS; i++) { g.moveTo(X, GRID_Y + i * CELL); g.lineTo(right, GRID_Y + i * CELL); }
    g.stroke();

    // 일기 끝 문장
    g.fillStyle = INK; g.textAlign = "left"; g.font = `700 48px ${KID}`;
    g.fillText(closing, X + 8, 1100); g.fillText("올해는 꼭 고쳐야겠다.   행정이 씀", X + 8, 1170);

    g.fillStyle = INK; g.textAlign = "center"; g.font = "700 34px Pretendard, sans-serif";
    g.fillText("내가 바꾸고 싶은 행정 불편 한 줄", W / 2, H - 42);
    return cells.length;
  }

  // written: 지금까지 쓴 글자 수, stamp: 도장 크기(0이면 없음, 1이면 다 찍힘)
  function draw(canvas, written, stamp = 0) {
    const g = canvas.getContext("2d");
    g.drawImage(base, 0, 0);
    g.fillStyle = INK; g.textAlign = "center"; g.textBaseline = "middle"; g.font = `700 80px ${KID}`;
    cells.slice(0, written).forEach(([ch, n]) => {
      g.fillText(ch, X + (n % COLS + .5) * CELL, GRID_Y + (Math.floor(n / COLS) + .5) * CELL + 2);
    });
    if (!stamp) return;
    g.save();
    g.translate(908, 1142); g.rotate(-.2); g.scale(stamp, stamp);
    g.globalCompositeOperation = "multiply";
    g.strokeStyle = g.fillStyle = RED; g.lineWidth = 9;
    g.beginPath(); g.arc(0, 0, 88, 0, 7); g.stroke();
    g.font = `84px ${BRUSH}`; g.fillText("약속", 0, 4);
    g.restore();
  }
  return { prepare, draw };
})();
