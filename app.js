"use strict";

const $ = (id) => document.getElementById(id);
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const glide = calm ? "auto" : "smooth";
const wait = (ms) => new Promise((ok) => setTimeout(ok, calm ? 0 : ms));
const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text;
  return n;
};

/* ── 저장소 ──────────────────────────────────────────────
   체험판은 이 기기(localStorage)에만 저장한다.
   실제 운영에서는 load/save를 서버 API 호출로 바꾸면 된다. */
const store = {
  key: "haengjeonga",
  load() {
    const blank = { mine: [], got: [], agreed: [], hidden: [] };
    try { return { ...blank, ...JSON.parse(localStorage.getItem(this.key)) }; } catch { return blank; }
  },
  save() { try { localStorage.setItem(this.key, JSON.stringify(state)); } catch {} },
};
const state = store.load(); // mine, got: [{text, n, story}] n은 "맞아 맞아" 수, story는 길게 쓴 사연

/* ── 넘겨받는 롤링페이퍼 ─────────────────────────────────
   한마디를 링크의 # 뒤에 담는다. # 뒤는 서버로 전송되지 않는다. 길게 쓴 사연은 담지 않는다.
   받은 사람이 한마디 보태 다시 넘기면 앞사람 말까지 함께 간다. */
const CARRY = 6;
function pack(mark = "p") {
  const list = [...state.mine, ...state.got].slice(0, CARRY).map((t) => [t.text, t.n]);
  const bytes = new TextEncoder().encode(JSON.stringify(list));
  const b64 = btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  return location.href.split("#")[0] + `#${mark}=` + b64;
}
function unpack(hash) {
  const m = /^#[pv]=([\w-]{1,4000})$/.exec(hash);
  if (!m) return [];
  try {
    const raw = atob(m[1].replace(/-/g, "+").replace(/_/g, "/"));
    const list = JSON.parse(new TextDecoder().decode(Uint8Array.from(raw, (c) => c.charCodeAt(0))));
    return list.slice(0, CARRY)
      .filter((t) => Array.isArray(t) && typeof t[0] === "string")
      .map(([text, n]) => ({ text: tidy(text).slice(0, MAX), n: Math.min(999, Math.max(0, Math.floor(Number(n)) || 0)) }))
      .filter((t) => t.text && !findPrivate(t.text));
  } catch { return []; }
}
function receive() {
  const list = unpack(location.hash);
  // #v는 친구에게 보일 화면을 미리 보는 주소라서 저장하지 않고 보여 주기만 한다
  if (list.length && location.hash.startsWith("#v=")) return { ...list[0], label: "친구에게는 이렇게 보여요" };
  const fresh = [];
  list.forEach((t) => {
    if (state.hidden.includes(t.text)) return;
    const known = [...state.mine, ...state.got].find((k) => k.text === t.text);
    if (known) known.n = Math.max(known.n, t.n);
    else fresh.push(t);
  });
  state.got = [...fresh, ...state.got].slice(0, 30);
  store.save();
  // 맨 앞이 링크를 넘긴 사람의 말. 모두 내가 한 말이면 보여 주기만 한다
  const own = list.find((t) => state.mine.some((k) => k.text === t.text));
  return state.got.find((t) => list.some((x) => x.text === t.text)) || (own && { ...own, label: "이 링크에 담긴 한마디" });
}

/* ── 글 살피기 ── */
function tidy(text) { return text.replace(/\s+/g, " ").trim(); }
function findPrivate(text) {
  if (/\d{6}\s*[-–]?\s*[1-8]\d{6}/.test(text)) return "주민등록번호처럼 보이는 숫자는 빼 주세요.";
  if (/(?:\+?82[-.\s]?|0)\d{1,2}[-.\s]?\d{3,4}[-.\s]?\d{4}/.test(text)) return "전화번호처럼 보이는 숫자는 빼 주세요.";
  if (/[\w.+-]+@[\w-]+\.[\w.]+/.test(text)) return "이메일 주소는 빼 주세요.";
  if (/\d{2,6}[-\s]\d{2,6}[-\s]\d{4,}/.test(text)) return "계좌번호처럼 보이는 숫자는 빼 주세요.";
  return "";
}
function setError(msg) {
  $("error").textContent = msg;
  $("tip").hidden = Boolean(msg);
  $("text").setAttribute("aria-invalid", String(Boolean(msg)));
}

/* ── 무대 ── */
let writing = false;
function stageView() {
  const w = $("stage").clientWidth, phone = w < 960; // 좁은 화면에서는 말풍선이 머리 위에 온다
  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  // 1단위의 픽셀 수. 행정이 키는 약 3.4단위. 아주 넓은 화면에서는 방 그림이 끝까지 덮이게 키운다
  const scale = phone ? clamp(w * 0.18, 56, 104) : Math.max(clamp(innerHeight * 0.118, 84, 124), (w / 2 + 200) / 12);
  const fy = (phone ? 95 : 30) + 3.5 * scale;
  const h = Math.round(fy + scale * (15 * Stage.CAM.y * (1 / 12.09 - 1 / 15) + 0.55) + 24);
  const cx = writing && w >= 1200 ? w / 2 - 200 : w / 2; // 일기를 쓸 때는 옆으로 비켜 앉는다
  return { w, h, scale, fy, cx, paper: $("sheet").clientWidth };
}
function fitStage() {
  const v = stageView();
  $("stage").classList.toggle("aside", v.cx < v.w / 2);
  Stage.resize(v);
}

/* ── 행정이 ── */
function kid(mood, sweat, line, move, done) {
  Stage.set(mood, sweat);
  if (move) Stage.move(move, done);
  if (line && line.length > 14) line = line.replace(/([.!?…]) /, "$1\n"); // 두 문장이면 문장 사이에서 줄을 바꾼다
  if (line && $("bubble").textContent !== line) {
    $("bubble").textContent = line;
    $("bubble").classList.remove("pop"); void $("bubble").offsetWidth; $("bubble").classList.add("pop");
  }
}
// 길게 쓸수록 땀을 흘린다
function react() {
  const t = $("text"), n = t.value.trim().length;
  $("count").textContent = t.value.length;
  // 길게 쓰면 글자를 줄이고 칸을 늘린다
  t.classList.toggle("long", t.value.length > MAX);
  t.style.height = "";
  if (t.scrollHeight > t.clientHeight) t.style.height = `${t.scrollHeight + 4}px`;
  t.enterKeyHint = t.value.length > MAX ? "enter" : "done";
  if (story) return;
  if (!n) kid("smile", 0, "저 올해는 뭐부터 고칠까요?");
  else if (n < 10) kid("listen", 1, "네, 듣고 있어요.");
  else if (n < 22) kid("listen", 2, "아… 그거요…");
  else if (n <= MAX) kid("listen", 3, "저 지금 땀나요.");
  else kid("listen", 2, "천천히 다 말씀하세요. 듣고 있어요.");
}

/* ── 길게 쓴 사연 ────────────────────────────────────────
   쪽지 앞면에는 한 줄만 적는다. 길게 쓰면 그 글에서 한 줄을 뽑아 주고, 쓴 사람이 고르거나 고친다.
   사연은 쪽지 뒷면에 그대로 남는다. */
let story = "";
function squeeze(long) {
  story = long.slice(0, LONG);
  const on = Boolean(story), lines = on ? gist(story, MAX) : [], t = $("text");
  t.maxLength = on ? MAX : LONG;
  if (on) t.value = lines[0];
  $("limit").textContent = t.maxLength;
  $("submit").textContent = on ? "네, 그 말이에요" : "한마디 하기";
  $("tip").textContent = on ? "고쳐 써도 돼요." : "길게 써도 한 줄로 뽑아 드려요.";
  $("note").textContent = on ? "긴 사연은 쪽지 뒷면에 그대로 적어 둬요. 친구에게는 앞면 한 줄만 보여요." : "이름이나 연락처는 적지 마세요. 적은 말은 이 기기에만 저장돼요.";
  $("starters").setAttribute("aria-label", on ? "내 사연에서 뽑은 다른 문장" : "골라서 하는 한마디");
  if (on) chips(lines.slice(1), "사연 다시 쓰기", () => { const all = story; squeeze(""); t.value = all; react(); drawStarters(); t.focus({ preventScroll: true }); });
  react();
  if (!on) return;
  kid("listen", 1, "그러니까, 이 말씀이죠?");
  toTop();
  $("submit").focus({ preventScroll: true });
}

/* ── 한마디 하기 ── */
let busy = false, length = 0, current = null, imgUrl = "";
async function say(e) {
  e.preventDefault();
  if (busy) return;
  const raw = $("text").value.trim(), text = tidy(raw);
  const problem = text.length < 4 ? "조금만 더 길게 말해 주세요." : findPrivate(text);
  setError(problem);
  if (problem) { $("text").focus(); return; }
  if (text.length > MAX) { squeeze(raw); return; }
  busy = true;
  $("text").blur();

  const topic = topicOf(text);
  current = state.mine.find((t) => t.text === text) || { text, n: 0, topic: topic.id };
  if (story) current.story = story;
  state.mine = [current, ...state.mine.filter((t) => t !== current)]; // 방금 한 말이 맨 앞에 나온다
  store.save();
  choose(topic);
  draw();
  $("putImg").src = `img/pouch-${topic.img}-open.webp`;
  $("put").style.setProperty("--c", topic.tint);
  $("putText").textContent = `‘${topic.id}’ 주머니에 넣었어요.${story ? " 사연은 뒷면에 적어 뒀어요." : ""}`;
  $("ask").hidden = !story;

  toTop();
  kid("ouch", 3, topic.reply, "flinch");
  try {
    [length] = await Promise.all([Diary.prepare(text, topic.diary), wait(1300)]);
  } catch {
    busy = false;
    toast("일기를 그리지 못했어요. 쪽지는 주머니에 넣어 두었어요.");
    return;
  }
  $("form").hidden = true;
  $("done").hidden = false;
  writing = true; fitStage();
  $("canvas").hidden = false;
  $("diaryImg").hidden = true;
  $("after").hidden = true;
  $("stamp").hidden = false;
  $("stamp").disabled = true;
  $("stamp").textContent = "행정이가 받아 적는 중";
  $("canvas").setAttribute("aria-label", `행정이의 그림일기. “${text}” ${topic.diary} 올해는 꼭 고쳐야겠다.`);
  $("done").focus({ preventScroll: true });
  kid("write", 2, "잠깐만요, 적을게요.");
  $("stamp").scrollIntoView({ block: "nearest", behavior: glide });
  if (!calm) for (let i = 0; i <= length; i++) { Diary.draw($("canvas"), i); await wait(70); }
  Diary.draw($("canvas"), length);
  kid("listen", 1, "다 적었어요. 도장 찍어 주세요!");
  $("stamp").textContent = "약속 도장 꾹 찍기";
  $("stamp").disabled = false;
  busy = false;
}

async function pressStamp() {
  $("stamp").disabled = true;
  if (!calm) for (const s of [1.9, 1.6, 1.3, 1.05, .94]) { Diary.draw($("canvas"), length, s); await wait(28); }
  Diary.draw($("canvas"), length, 1);
  kid("vow", 0, "꼭 고칠게요! 다른 분 얘기도 들려주세요.", "nod");
  // 파일로 바로 연 화면에서는 브라우저가 그림 내보내기를 막는다. 저장만 빼고 그대로 이어 간다
  const blob = await new Promise((ok) => { try { $("canvas").toBlob(ok, "image/png"); } catch { ok(null); } });
  if (blob) {
    URL.revokeObjectURL(imgUrl);
    imgUrl = URL.createObjectURL(blob);
    $("diaryImg").src = imgUrl;
    $("diaryImg").alt = $("canvas").getAttribute("aria-label");
    await $("diaryImg").decode().catch(() => {});
    $("diaryImg").hidden = false;
    $("canvas").hidden = true;
  }
  $("save").disabled = !blob;
  $("stamp").hidden = true;
  $("after").hidden = false;
  $("share").focus({ preventScroll: true });
  $("after").scrollIntoView({ block: "nearest", behavior: glide });
}

function toTop() { scrollTo({ top: 0, behavior: glide }); }
function again() {
  if (busy) { toTop(); return; }
  if (!$("done").hidden) {
    $("done").hidden = true;
    $("form").hidden = false;
    writing = false; fitStage();
    $("text").value = "";
    setError("");
    squeeze("");
    drawStarters();
    showFriend();
  }
  toTop();
  $("text").focus({ preventScroll: true });
}

/* ── 친구네로 세배 보내기 ── */
// 인터넷에 올리기 전에 연 화면의 주소는 다른 사람이 열 수 없다
const LOCAL = !/^https?:$/.test(location.protocol) || /^(localhost|127\.|\[::1\])/.test(location.hostname);
async function copyLink() {
  const box = $("sendLink");
  try { await navigator.clipboard.writeText(box.value); return true; } catch {}
  // 클립보드를 막아 둔 앱 안 브라우저에서는 링크 칸을 골라 옛 방식으로 복사한다. 창이 열려 있어야 칸을 고를 수 있다
  if (!$("send").open) return false;
  box.focus();
  box.setSelectionRange(0, box.value.length);
  return document.execCommand("copy");
}
function showSend(copied) {
  $("sendTitle").textContent = copied ? "링크를 복사했어요" : "링크를 복사해 주세요";
  $("sendText").textContent = LOCAL ? "아직 인터넷에 올리기 전이라 이 컴퓨터에서만 열리는 링크예요."
    : copied ? "카카오톡이나 문자에 붙여 넣으면 행정이가 친구에게 세배하러 가요."
    : "아래 링크를 길게 눌러 복사한 뒤 친구에게 보내 주세요.";
  $("sendCopy").textContent = copied ? "다시 복사" : "복사";
}
async function share() {
  const url = $("sendLink").value = pack(), copying = copyLink();
  $("peek").href = pack("v");
  // 휴대폰에서는 카카오톡과 문자가 있는 공유 창을 바로 연다. 링크도 함께 복사해 둔다
  if (navigator.share && matchMedia("(pointer: coarse)").matches) {
    try {
      await navigator.share({ title: "행정아, 올해는 제발", text: `새해 복 많이 받아! 행정이가 세배하러 간대. 난 “${current.text}”라고 했어. 너도 한마디 해 줘.`, url });
      return;
    } catch (e) {
      if (e.name === "AbortError") { if (await copying) toast("링크는 복사해 두었어요."); return; }
    }
  }
  const copied = await copying;
  if (!$("send").showModal) { toast(copied ? "링크를 복사했어요. 친구에게 붙여 넣어 주세요." : "링크를 복사하지 못했어요."); return; }
  if (!$("send").open) $("send").showModal();
  showSend(copied || await copyLink());
}

/* ── 골라 하는 한마디 ── */
// 주머니마다 앞의 세 가지를 번갈아 보여 준다
const STARTERS = [0, 1, 2].flatMap((i) => TOPICS.map((t) => t.lines[i]?.[0])).filter(Boolean);
let from = 0;
function chips(lines, label, act) {
  const button = (text, fn) => { const b = el("button", "", text); b.type = "button"; b.addEventListener("click", fn); return b; };
  $("starters").replaceChildren(...lines.map((s) => button(s, () => { $("text").value = s; setError(""); react(); })), button(label, act));
}
function drawStarters() {
  chips(STARTERS.slice(from, from + 3), "다른 말 보기", () => { from = from + 3 < STARTERS.length ? from + 3 : 0; drawStarters(); $("starters").lastChild.focus({ preventScroll: true }); });
}

/* ── 친구가 넘긴 말 ── */
let friend = null;
function showFriend() {
  $("friend").hidden = !friend;
  if (!friend) return;
  $("friendText").textContent = friend.text;
  $("friendLabel").textContent = friend.label || "친구가 먼저 남긴 한마디";
  $("friendAgree").hidden = Boolean(friend.label);
  $("friendAgree").setAttribute("aria-pressed", String(state.agreed.includes(friend.text)));
}

/* ── 복주머니 ──────────────────────────────────────────────
   쪽지가 몇 장이든 화면에는 주머니 여섯 개와 쪽지 세 장만 둔다.
   같은 말은 한 장으로 포개고 몇 명이 했는지만 적는다. */
const view = { topic: TOPICS[0], q: "", from: 0 };

const flat = (s) => s.normalize("NFC").toLowerCase().replace(/[^0-9a-z가-힣]/g, "");
const NO = /지\s*(좀\s*)?마|그만|말고|못|(^|\s)안 /;
function shape(text) {
  const key = flat(text);
  return { key, no: NO.test(text), pairs: new Set([...key].slice(1).map((c, i) => key[i] + c)) };
}
// 띄어쓰기만 다르거나, 두 글자씩 끊은 조각이 62% 넘게 겹치면 같은 말로 본다. ‘해 줘’와 ‘하지 마’는 섞지 않는다
function alike(A, B) {
  if (A.key === B.key) return A.key !== "";
  if (A.no !== B.no) return false;
  let both = 0;
  A.pairs.forEach((p) => { if (B.pairs.has(p)) both++; });
  return 2 * both / (A.pairs.size + B.pairs.size) >= .62;
}
const EXAMPLES = TOPICS.flatMap((topic) => topic.lines.map(([text, words]) => ({ text, words, topic, ...shape(text) })));
const known = new Map();
// 견줄 때 쓰는 값은 말마다 한 번만 셈한다. 예시와 같은 말은 그 예시의 주머니로, 나머지는 낱말을 보고 고른 주머니로 간다
function sign(text) {
  if (!known.has(text)) {
    const A = shape(text);
    const example = EXAMPLES.find((e) => e.key === A.key) || EXAMPLES.find((e) => alike(e, A));
    known.set(text, { ...A, topic: example ? example.topic : TOPICS.find((t) => t.words.test(text)) || TOPICS[TOPICS.length - 1] });
  }
  return known.get(text);
}
const topicOf = (text) => sign(text).topic;
const same = (a, b) => topicOf(a) === topicOf(b) && alike(sign(a), sign(b));

// 내 말, 친구 말, 예시 순서. 같은 말을 한 예시는 앞의 쪽지에 포갠다
function pile() {
  const own = ["mine", "got"].flatMap((kind) => state[kind].map((t) => ({ t, kind, topic: topicOf(t.text), words: "" })));
  const rest = [];
  EXAMPLES.forEach(({ text, words, topic }) => {
    const host = own.find((o) => same(o.t.text, text));
    if (host) host.words += " " + words;
    else rest.push({ t: { text }, kind: "sample", topic, words });
  });
  return [...own, ...rest];
}
// 낱말이 쪽지에 그대로 있으면 앞에, 비슷한 말이나 주머니 이름으로 걸리면 뒤에 둔다
function search(all, q) {
  const parts = q.split(" ").map(flat).filter(Boolean);
  if (!parts.length) return [];
  const seen = (s) => sign(s.t.text).key;
  const near = (s) => [seen(s), flat(s.topic.id), ...s.words.split(" ").map(flat)].join("|");
  const hits = all.filter((s) => { const hay = near(s); return parts.every((p) => hay.includes(p)); });
  const plain = (s) => parts.every((p) => seen(s).includes(p));
  return [...hits.filter(plain), ...hits.filter((s) => !plain(s))];
}

const TAG = { mine: "내 한마디", got: "친구가 남긴 한마디", sample: "예시" };
function tagOf({ t, kind, topic }) {
  const me = kind === "mine" || state.agreed.includes(t.text);
  const n = kind === "sample" ? Number(me) : 1 + t.n;
  return [view.q && topic.id, TAG[kind], n > 1 && `${me ? "나까지 " : ""}${n}명이 같은 말`].filter(Boolean).join(" · ");
}

const pouches = TOPICS.map((topic) => {
  const b = el("button", "pouch"), hang = el("span", "hang");
  b.type = "button";
  ["", "-open"].forEach((o) => { const i = el("img"); i.src = `img/pouch-${topic.img}${o}.webp`; i.alt = ""; i.width = 420; i.height = 571; hang.append(i); });
  b.append(hang, el("b", "", topic.id), el("span", "mark"));
  b.addEventListener("click", () => { if (view.topic === topic && !view.q) next(); else openPouch(topic); });
  $("rack").append(b);
  return b;
});
const pouchOf = (topic) => pouches[TOPICS.indexOf(topic)];

let shown = []; // 지금 열린 주머니나 찾은 말의 전체 목록
function draw(out, late = 0) {
  const all = pile();
  TOPICS.forEach((topic, i) => {
    const own = all.find((s) => s.topic === topic && s.kind !== "sample");
    pouches[i].lastChild.textContent = !own ? "" : own.kind === "mine" ? "내 말" : "친구 말";
    pouches[i].setAttribute("aria-pressed", String(!view.q && topic === view.topic));
  });
  shown = view.q ? search(all, view.q) : all.filter((s) => s.topic === view.topic);
  const n = shown.length;
  view.from = Math.max(0, Math.min(view.from, n - 3));
  const title = !view.q ? `‘${view.topic.id}’ 주머니에서 나온 쪽지` : n ? `‘${view.q}’ 쪽지` : `‘${view.q}’ 쪽지는 아직 없어요.`;
  $("slipsTitle").replaceChildren(title, ...(n ? [" ", el("small", "", n > 3 ? `${n}가지 중 ${view.from + 1}~${view.from + 3}번째` : `${n}가지`)] : []));
  $("next").style.visibility = n > 3 ? "" : "hidden";
  $("slips").replaceChildren(...(n ? shown.slice(view.from, view.from + 3).map(slip) : [first()]));
  if (!out) return;
  ($("slips").children[1] || $("slips")).scrollIntoView({ block: "nearest", behavior: glide });
  if (calm) return;
  const a = out.getBoundingClientRect();
  [...$("slips").children].forEach((li, i) => {
    const b = li.getBoundingClientRect();
    li.animate([
      { transform: `translate(${a.x + a.width / 2 - b.x - b.width / 2}px, ${a.y + a.height * .35 - b.y - b.height / 2}px) scale(.15) rotate(-20deg)`, opacity: 0 },
      { opacity: 1, offset: .3 },
      { transform: "none" },
    ], { duration: 420, delay: late + i * 70, easing: "cubic-bezier(.2, .9, .3, 1.1)", fill: "backwards" });
  });
}
// 찾는 말이 없을 때
function first() {
  const li = el("li", "none"), b = el("button", "main", "내가 먼저 쓰기");
  b.type = "button";
  b.addEventListener("click", () => {
    const q = view.q;
    again();
    if (!$("text").value) { $("text").value = q + " "; react(); }
  });
  li.append(b);
  return li;
}
function slip(s) {
  const { t, kind, topic } = s, li = el("li", kind), tag = el("p", "tag", tagOf(s)), said = el("p", "said", t.text), row = el("div", "row");
  li.style.setProperty("--c", topic.tint);
  if (kind !== "mine") {
    const b = el("button", "", "맞아 맞아");
    b.type = "button";
    b.setAttribute("aria-pressed", String(state.agreed.includes(t.text)));
    b.addEventListener("click", () => {
      const on = agree(t);
      b.setAttribute("aria-pressed", String(on));
      tag.textContent = tagOf(s);
      li.classList.remove("nod");
      if (on) { void li.offsetWidth; li.classList.add("nod"); }
    });
    row.append(b);
  }
  if (t.story) {
    const flip = el("button", "", "뒷면 보기");
    flip.type = "button";
    flip.addEventListener("click", () => {
      const back = li.classList.toggle("back");
      flip.textContent = back ? "앞면 보기" : "뒷면 보기";
      tag.textContent = back ? "뒷면에 적은 내 사연" : tagOf(s);
      said.textContent = back ? t.story : t.text;
      if (!calm) li.animate([{ transform: "perspective(60rem) rotateY(90deg)" }, { transform: "none" }], { duration: 240, easing: "ease-out" });
    });
    row.append(flip);
  }
  if (kind !== "sample") {
    const off = el("button", "", "빼기");
    off.type = "button";
    off.addEventListener("click", () => { takeOff(kind, t); $("slipsTitle").focus({ preventScroll: true }); });
    row.append(off);
  }
  li.append(tag, said, row);
  return li;
}
function choose(topic) {
  clearTimeout(typing);
  Object.assign(view, { topic, from: 0, q: "" });
  $("find").value = ""; $("clear").hidden = true;
}
function openPouch(topic, late) { choose(topic); draw(pouchOf(topic), late); }
function next() {
  view.from = view.from + 3 < shown.length ? view.from + 3 : 0;
  draw(view.q ? $("find") : pouchOf(view.topic));
}
let typing;
function find() {
  clearTimeout(typing);
  $("clear").hidden = !$("find").value;
  const q = tidy($("find").value.replace(/[ㄱ-ㅎㅏ-ㅣ]+$/, "")); // 아직 덜 친 글자는 뺀다
  const word = flat(q) ? q : "";
  if (word === view.q) return;
  view.q = word; view.from = 0;
  draw();
}

function agree(t) {
  const i = state.agreed.indexOf(t.text);
  if (i < 0) state.agreed.push(t.text); else state.agreed.splice(i, 1);
  if (t.n !== undefined) t.n = Math.max(0, t.n + (i < 0 ? 1 : -1)); // 건네받은 말은 수를 함께 넘긴다
  store.save();
  if (friend) showFriend();
  return i < 0;
}

function takeOff(kind, t) {
  const list = state[kind], at = list.indexOf(t);
  list.splice(at, 1);
  if (kind === "got") state.hidden.push(t.text);
  const wasFriend = friend === t;
  if (wasFriend) friend = null;
  const redraw = () => { store.save(); draw(); showFriend(); };
  redraw();
  toast("쪽지를 주머니에서 뺐어요.", () => {
    list.splice(at, 0, t);
    state.hidden = state.hidden.filter((x) => x !== t.text);
    if (wasFriend) friend = t;
    redraw();
  });
}

/* ── 알림 ── */
let toastTimer;
function toast(msg, act, label = "되돌리기") {
  $("toastText").textContent = msg;
  $("undo").hidden = !act;
  $("undo").textContent = label;
  $("undo").onclick = () => { $("toast").hidden = true; act(); };
  $("toast").hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $("toast").hidden = true; }, act ? 7000 : 3500);
}

/* ── 연결 ── */
$("form").addEventListener("submit", say);
$("text").addEventListener("input", () => { if ($("error").textContent) setError(""); react(); });
$("text").addEventListener("keydown", (e) => {
  // 한 줄이면 Enter로 말하고, 길게 쓰는 중이면 줄을 바꾼다. 한글 조합 중 Enter는 무시한다
  if (e.key === "Enter" && !e.isComposing && (e.target.value.length <= MAX || e.ctrlKey)) { e.preventDefault(); $("form").requestSubmit(); }
});
$("stamp").addEventListener("click", pressStamp);
$("share").addEventListener("click", share);
$("sendCopy").addEventListener("click", async () => { showSend(await copyLink()); });
$("sendClose").addEventListener("click", () => $("send").close());
$("send").addEventListener("click", (e) => { if (e.target === $("send")) $("send").close(); }); // 창 바깥을 눌러도 닫힌다
$("save").addEventListener("click", () => { const a = el("a"); a.href = imgUrl; a.download = "행정이의_그림일기.png"; a.click(); });
$("again").addEventListener("click", again);
$("toTop").addEventListener("click", again);
$("friendAgree").addEventListener("click", () => {
  const on = agree(friend);
  draw();
  if (on) kid("ouch", 3, "또 같은 말씀을… 뜨끔해요.", "flinch");
  else react();
});
addEventListener("hashchange", () => { friend = receive() || friend; draw(); showFriend(); });

$("find").addEventListener("input", () => { clearTimeout(typing); $("clear").hidden = !$("find").value; typing = setTimeout(find, 250); });
$("find").addEventListener("keydown", (e) => { if (e.key === "Escape" && !e.isComposing) { e.preventDefault(); $("find").value = ""; find(); } });
// 휴대폰에서는 자판이 화면 아래를 덮으므로 찾기 칸을 맨 위로 올린다
$("find").addEventListener("focus", () => { if (innerWidth < 760) setTimeout(() => $("findForm").scrollIntoView({ block: "start", behavior: glide }), 250); });
$("findForm").addEventListener("submit", (e) => { e.preventDefault(); find(); $("find").blur(); });
$("clear").addEventListener("click", () => { $("find").value = ""; find(); $("find").focus(); });
$("next").addEventListener("click", next);
$("putGo").addEventListener("click", () => {
  const topic = topicOf(current.text);
  pouchOf(topic).focus({ preventScroll: true });
  openPouch(topic, 350);
});

let wide = innerWidth;
addEventListener("resize", () => { if (innerWidth !== wide || innerWidth >= 760) { wide = innerWidth; fitStage(); } }); // 휴대폰 주소창이 여닫힐 때는 그대로 둔다

friend = receive();
view.topic = friend ? topicOf(friend.text) : state.mine.length ? topicOf(state.mine[0].text) : TOPICS[0];
drawStarters();
draw();
showFriend();
fitStage();
// 세배하고, 왜 양털 모자를 썼는지 말하고, 물어본다. 그 사이에 쓰기 시작하면 멈춘다
const ready = () => !$("text").value && !busy && $("done").hidden;
kid("smile", 0, friend ? "친구분이 보내서 세배 왔어요!" : "새해 복 많이 받으세요!", "bow", async () => {
  await wait(300);
  if (ready()) kid("smile", 0, "2027년은 양의 해! 그래서 양털 모자 썼어요.");
  await new Promise((ok) => setTimeout(ok, 2400));
  if (ready()) kid(friend ? "listen" : "smile", friend ? 1 : 0, friend ? "친구분은 벌써 한마디 해 주셨어요." : "저 올해는 뭐부터 고칠까요?");
});
