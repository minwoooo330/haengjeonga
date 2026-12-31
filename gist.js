// 길게 쓴 사연에서 쪽지 앞면에 적을 한 줄을 뽑는다. 쓴 사람의 말을 바꾸지 않고, 그 안에서 고르기만 한다.
// 실제 운영에서 생성형 AI로 줄이고 싶으면 이 함수만 바꾸면 된다. 뽑은 줄은 쓴 사람이 고쳐서 확정한다.
const gist = (() => {
  // 마침표를 안 찍고 이어 쓴 글도 말끝을 보고 끊는다
  const END = /([.!?…]+["'”’)]?)\s+|\n+|((?:[어아해예에네군]요|세요|죠|지요|니다|[했었았겠한된있없같렸졌]다|[아어해] ?줘|지 ?마))\s+(?=\S)/g;
  const JOIN = /(는데|은데|인데|한데|던데|더니|다가|면서|지만|니까|라서|어서|아서|해서|길래|거나|(?<![신공광사창참재최])고)(,?)\s+/g;
  const TIGHT = /((?:[어아해예에네]요|세요|죠|습니다|니까))(?=\S)/g; // 띄어쓰기 없이 쓴 글
  const LEAD = /^(그래서|그런데|근데|그리고|그러니까|그러다|하지만|그러나|그렇지만|그랬더니|그러면|아니|또|결국은?|아무튼|암튼|일단|사실|음|저는|제가)[,\s]+/;
  const WANT = [ // 바라는 말, 겪은 불편, 그냥 하는 인사
    [/(줘|주라|주세요|주십시오|주시[면길]|주셨으면|주면 (?:좋|안)|달라)/, 5],
    [/지 ?(?:좀 ?)?(?:마|말)(?:$|[세아라고았]|시)/, 5],
    [/(?:으면|하면|다면) (?:좋겠|합니다|해요|해)|바랍니다|바라요|부탁/, 4],
    [/필요|개선|고쳐야|바꿔야|없애야|줄여야|있어야|해야 (?:합|하지 않)|안 되나요|안 될까요/, 3],
    [/\d|(?:한|두|세|네|다섯|여섯|몇|여러) ?(?:번|시간|군데|곳|장|개|달|주|명)|하루|며칠|매번|또 |다시|계속|맨날/, 1.5],
    [/안 ?[돼됐되열나]|못 |없[어었는다]|어렵|힘들|불편|복잡|답답|느리|늦|오래|헛걸음|반차|튕|꺼[져졌]|날아|오류/, 1.5],
    [/안녕|수고|감사|민원 ?(?:드|넣|남)|문의드|말씀드리/, -6],
  ];
  const clean = (s) => { s = s.replace(/\s+/g, " ").trim(); while (LEAD.test(s)) s = s.replace(LEAD, ""); return s.replace(/[.,…~\s]+$/, ""); };
  const cut = (s, re) => s.replace(re, (m) => m + "\u0000").split("\u0000").map((x) => x.trim()).filter(Boolean);

  return function gist(text, max = 40) {
    const picks = [];
    const add = (s, bonus) => {
      s = clean(s);
      if (s.length < 6 || s.length > max || picks.some((p) => p.s === s)) return;
      picks.push({ s, score: bonus + WANT.reduce((sum, [re, w]) => sum + (re.test(s) ? w : 0), 0) + (s.length < 10 ? -2 : 0) + s.length / 60 });
    };
    const all = cut(text, text.split(/\s/).length * 15 < text.length ? TIGHT : END);
    all.forEach((sentence, i) => {
      const late = i / all.length; // 바라는 점은 대개 뒤에 적는다
      if (clean(sentence).length <= max) return add(sentence, late);
      // 긴 문장은 이음말에서 끊고, 끝에서부터 40자 안에 드는 만큼만 잇는다. 그래야 말끝이 살아 있다
      const parts = cut(sentence, JOIN);
      for (let k = 1; k < parts.length; k++) add(parts.slice(k).join(" "), late);
      if (parts.length < 2 || clean(parts[parts.length - 1]).length > max) {
        const words = clean(sentence).split(" ");
        while (words.join(" ").length > max && words.length > 1) words.shift();
        add(words.join(" "), late - 1.5);
      }
    });
    picks.sort((a, b) => b.score - a.score);
    const out = [];
    for (const { s } of picks) if (!out.some((o) => o.includes(s) || s.includes(o))) out.push(s);
    return out.length ? out.slice(0, 3) : [clean(text).slice(0, max).trim()];
  };
})();
