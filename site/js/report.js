// 보고 녹화: 문서 한 건이 검토자 방, 작성자 자리, 컴플라이언스, 결재권자 방을 차례로 거치는 모습을 실제 결재 기록대로 이어서 재생한다.
import { esc, kstTime, roleOf, signLog , shortTitle } from './util.js';
import { drawChar } from './chars.js';
import { player, bubble, wrap } from './meeting.js';

const IN = 2.2, OUT = 1.6, WALL = { 검토: '#dfe4ea', 수정: '#e9e1cf', 협조: '#dde7e0', 결재: '#e6dccb', 보고: '#e4dfd2' }, FLOOR = { 검토: '#8d755a', 수정: '#a98a63', 협조: '#7f8a84', 결재: '#6b4632', 보고: '#8a6f52' };
const read = x => 1.5 + x.length * 0.085;

// 결재 기록 → 장면들. 장면마다 들어와서 말하고(또는 고치고) 나간다
const READ = ['과묵함', '조용함', '분석적', '꼼꼼함', '신중함', '완벽주의', '냉철함', '원칙주의', '섬세함'], HEAR = ['열정적', '사교적', '수다쟁이', '직설적', '카리스마', '대담함', '자유분방', '유머러스', '느긋함'];
// 보고받는 방식은 성격이 정한다 (scripts/habits.py takes 와 같은 규칙): 먼저 읽기, 설명 듣기, 읽으면서 듣기
const takes = s => { const p = s?.personality || [], n = p.filter(x => READ.includes(x)).length - p.filter(x => HEAR.includes(x)).length; return n > 0 ? 'read' : n < 0 ? 'hear' : 'along'; };
// 보고는 소리 내어 하는 말이라 글말 끝(~였다, ~한다, ~이다)을 존댓말로 바꾼다
const polite = s => { s = s.trim().replace(/\.$/, ''); if (!s) return ''; const e = s.at(-1) || '', b = s.at(-2) || '', k = b.charCodeAt(0) - 0xAC00, c = k % 28, han = k >= 0 && k <= 11171;
  if (/[\d%)]/.test(e)) return s + '입니다.'; // 숫자에서 말을 끊지 않는다
  if (!s.endsWith('다') || /(니다|시다)$/.test(s)) return s + '.'; // '가져갑시다'는 이미 존댓말이다
  if (!han) return s.slice(0, -1) + '입니다.'; // 52%다
  if (s.endsWith('이다')) return s.slice(0, -2) + '입니다.';
  if (s.endsWith('는다')) return s.slice(0, -2) + '습니다.';
  if (c === 4) return s.slice(0, -2) + String.fromCharCode(b.charCodeAt(0) + 13) + '니다.';
  if (c === 0) return /[크싸르니리쁘프세]다$/.test(s) && !/(자리|거리|머리)다$/.test(s) ? s.slice(0, -2) + String.fromCharCode(b.charCodeAt(0) + 17) + '니다.' : s.slice(0, -1) + '입니다.';
  return s.slice(0, -1) + '습니다.'; };
// 대사 하나에 문장이 여럿이면 문장마다 말끝을 맞춘다 (이미 나간 녹화에도 적용된다)
const spoken = x => String(x).split(/(?<=[.?!])\s+/).map(s => /[.]$/.test(s) && (/다\.$/.test(s) && !/(니다|시다)\.$/.test(s) || /[\d%)]\.$/.test(s)) ? polite(s) : s).join(' ');
const gist = d => (d.draft || d.body || '').replace(/^핵심 요약:\s*/, '').replace(/\s*\[\d+\]/g, '').split(/(?<=다\.)\s/)[0].slice(0, 130);
function script(d, S) {
  const st = [...(d.steps || d.approval)].sort((a, b) => /^전결/.test(a.step) - /^전결/.test(b.step)), au = d.author, rv = d.reviewer || st.find(s => /검토/.test(s.step))?.who, scenes = [], lines = []; let t = .4;
  { const g = gist(d), sc = { role: '기안', step: st[0] || {}, host: au, guest: null, edit: true, s: t, marks: [] }; t += 1; // 기안: 자기 자리에서 초안을 쓴다
    const l = { id: au, text: `초안을 씁니다. ${d.title}`, s: t, e: t + 4 + g.length * .03, sc, mark: { before: '', after: `${d.title}. ${g}` } }; sc.marks.push(l); lines.push(l); t = l.e + .5; sc.out = t; sc.e = t + .4; t = sc.e + .3; scenes.push(sc); }
  for (let s of st) {
    const role = roleOf(s.step, d.kind); if (role === '기안') continue;
    // 말이 남아 있지 않은 옛 기록: 그 단계에 적힌 확인 내용(note)으로 장면을 잇는다
    if (!s.talk?.length && !s.changes?.length) { if (!s.note && !s.result) continue; s = { ...s, talk: s.who === au ? [['author', `${role}합니다. ${s.note || ''}`.trim()]] : [['author', '보고서 올립니다. 확인 부탁드립니다.'], ['x', `${s.note || '확인했습니다'}. ${s.result === '반려' ? '돌려보냅니다.' : '넘기겠습니다.'}`]] }; }
    const who = w => ({ author: au, reviewer: rv, partner: d.partner || s.who, approver: s.who })[w] || s.who, sc0 = { role, step: s, host: role === '수정' ? au : s.who, guest: role === '수정' || s.who === au ? null : au, s: t, marks: [] }; let sc = sc0; t += role === '수정' ? 1 : IN;
    const say = (id, text, mark) => { text = spoken(text); const l = { id, text, s: t, e: t + read(text), sc }; if (mark) { l.mark = mark; sc.marks.push(l); l.e += 1.4; } lines.push(l); t = l.e + .4; };
    const fix = () => { for (const c of s.changes || []) say(au, c.before && c.after ? `이 문장을 고칩니다. ${c.why}` : c.before ? `이 문장은 뺍니다. ${c.why}` : `설명을 보탭니다. ${c.why}`, c); }; if (role === '수정') fix();
    if (role === '수정') { sc.edit = true; const other = (s.talk || []).map(([w]) => who(w)).find(i => i !== au);
      if (other) { sc.out = t; t += .5; sc.e = t; scenes.push(sc); sc = { role, step: s, host: other, guest: au, s: t, marks: [] }; t += IN; } } // 고친 것을 들고 상대의 자리로 간다
    const pages = n => { (sc.reads ||= []).push([t, t + n]); t += n + .3; };
    if (role === '수정' || !s.talk?.length) { for (const [w, x] of s.talk || []) say(who(w), x); }
    else { // 보고서를 건네고, 상대가 읽거나 설명을 들은 다음에 질의가 오간다
      const how = takes(S.get(sc.host)), first = who(s.talk[0][0]) === au, rest = first ? s.talk.slice(1) : s.talk;
      if (first) say(au, s.talk[0][1]); else if (how === 'read') say(au, '보고서 가져왔습니다.');
      if (how === 'read') { say(sc.host, first ? '읽어 보겠습니다.' : '이리 주세요. 먼저 읽고 묻겠습니다.'); pages(4.5); }
      else { if (how === 'along') { say(sc.host, '읽으면서 듣겠습니다. 말씀하세요.'); sc.along = t; } if (!first || how === 'hear') say(au, `요점부터 말씀드리겠습니다. ${polite(gist(d) || d.title)}`); if (how === 'along') { sc.reads = [[sc.along, t]]; if (first) pages(2.5); } }
      for (const [w, x] of rest) say(who(w), x);
    }
    if (role !== '수정') fix();
    if (/결재|전결|협조/.test(role) && s.result !== '보완 요청') { sc.stamp = t; t += 3; }
    sc.out = t; t += OUT; sc.e = t; t += .3; scenes.push(sc);
  }
  return { scenes, P: { lines, end: t } };
}

export function playReport(d, S, from) { // from: 이 단계부터 보인다
  const { scenes, P } = script(d, S), nm = i => S.get(i)?.title || i; if (!scenes.length) return;
  play(d, S, scenes, P, { at: scenes.find(s => s.role === from)?.s, eyebrow: `보고 녹화 · ${kstTime(d.drafted_at || d.approval?.[0]?.at || d.published_at)} 기안`, title: d.title, sub: `${esc(d.kind_name)} · 기안 ${esc(nm(d.author))}${d.stage === '발행' ? ` · 결재 완료, ${kstTime(d.plan['발행'])} 발행 예정` : d.stage ? ` · 지금 ${esc(d.stage)} 차례` : ' · 결재 완료'}`, extra: `<h3 class="ph">결재 기록</h3>${signLog(d, S)}` });
}

// 활동 일지의 보고 한 건 (A가 B에게)
export function playTalk(ev, S, done) { // done: 보고 끝의 결정 (approve, reject)
  const sc = { role: '보고', step: {}, host: ev.target, guest: ev.actor, s: .3, marks: [] }, lines = []; let t = .3 + IN;
  for (const [k, x] of ev.dlg) { lines.push({ id: k === 'A' ? ev.actor : ev.target, text: x, s: t, e: t + read(x), sc }); t += read(x) + .4; }
  if (done) { sc.stamp = t; sc.seal = done === 'reject' ? '보완' : ev.tag === '결재' ? '결재' : '통과'; t += 1.8; }
  sc.out = t; sc.e = t + OUT; play({}, S, [sc], { lines, end: sc.e }, { eyebrow: `보고 녹화 · ${kstTime(ev.t)}`, title: `${S.get(ev.actor)?.title} → ${S.get(ev.target)?.title}`, sub: '', extra: '' });
}

// 고치는 종이의 크기. count(글씨 크기) → [뺀 줄 수, 새 줄 수]. 글이 길면 종이가 길어지고, 화면보다 길면 글씨가 작아진다
export function sheet(count, small) {
  const max = small ? 560 : 440, floor = small ? 646 : 516, base = small ? 330 : 300, big = small ? 17 : 18;
  for (let fs = big; ; fs--) { const lh = Math.round(fs * 1.55), need = 62 + count(fs).reduce((a, b) => a + b, 0) * lh + 14; if (need > max && fs > 13) continue; const ph = Math.max(base, Math.min(max, need)); return { fs, lh, ph, py: Math.min(small ? 150 : 76, floor - ph), room: before => Math.max(1, Math.floor((ph - 62 - before * lh - 8) / lh)) }; }
}

function play(d, S, scenes, P, head) {
  const nm = i => S.get(i)?.title || i, small = window.innerWidth <= 760, W = small ? 600 : 1040, H = small ? 660 : 560, K = small ? 2.5 : 2.7, DX = small ? 420 : 640, GX = small ? 190 : 380, FY = small ? 560 : 470;
  player({ ...head, P, W, H, name: l => nm(l.id), scene });

  function scene(c, t, now, line) {
    const sc = scenes.find(s => t < s.e) || scenes.at(-1), edit = !!sc.edit, p = Math.max(0, Math.min(1, (t - sc.s) / (IN - .4))), q = t > sc.out ? Math.min(1, (t - sc.out) / OUT) : 0;
    // 방
    c.fillStyle = WALL[sc.role] || '#e4dfd2'; c.fillRect(0, 0, W, FY - 190); c.fillStyle = FLOOR[sc.role] || '#8a6f52'; c.fillRect(0, FY - 190, W, H); c.fillStyle = 'rgba(0,0,0,.12)'; c.fillRect(0, FY - 190, W, 6);
    c.strokeStyle = 'rgba(0,0,0,.1)'; c.lineWidth = 1.5; for (let y = FY - 160; y < H; y += 28) { c.beginPath(); c.moveTo(0, y); c.lineTo(W, y); c.stroke(); }
    // 책장과 문
    const bx = W - (small ? 130 : 230), bw = small ? 110 : 190; c.fillStyle = '#5a3c27'; c.fillRect(bx, FY - 370, bw, 180); for (let j = 0; j < 3; j++) { c.fillStyle = '#3f2a1b'; c.fillRect(bx + 6, FY - 364 + j * 58, bw - 12, 50); for (let i = 0; i * 11 < bw - 22; i++) { c.fillStyle = ['#7a2a2f', '#244a3c', '#2c3a55', '#d8cdb5', '#8a6a44'][(i * 7 + j * 3) % 5]; const h = 32 + (i * 13 + j * 5) % 14; c.fillRect(bx + 10 + i * 11, FY - 314 + j * 58 - h, 9, h); } }
    c.fillStyle = '#6e4a30'; c.fillRect(24, FY - 350, 78, 162); c.strokeStyle = '#4a2f1d'; c.lineWidth = 3; c.strokeRect(24, FY - 350, 78, 162); c.fillStyle = '#e2c27a'; c.beginPath(); c.arc(90, FY - 262, 4.5, 0, 7); c.fill();
    // 단계 표시
    const names = scenes.map(s => s.role).filter((x, i, a) => a.indexOf(x) === i), cw = small ? 84 : 92; if (d.kind) names.forEach((x, i) => { const on = x === sc.role, past = names.indexOf(sc.role) > i, X = 20 + i * (cw + 8); c.fillStyle = on ? '#1b4f9c' : past ? '#e6f5ee' : 'rgba(255,255,255,.85)'; c.beginPath(); c.roundRect(X, 16, cw, 32, 16); c.fill(); c.fillStyle = on ? '#fff' : past ? '#137a4b' : '#8b95a1'; c.font = '700 16px "Pretendard Variable"'; c.textAlign = 'center'; c.fillText((past ? '✓ ' : '') + x, X + cw / 2, 38); });
    // 사람과 책상
    const tag = (id, x, y) => { c.font = `600 ${small ? 17 : 16}px "Pretendard Variable"`; const l = shortTitle(nm(id)), w = Math.min(small ? 250 : 340, c.measureText(l).width + 18); c.textAlign = 'center'; c.fillStyle = line?.id === id ? '#1b4f9c' : 'rgba(23,20,15,.78)'; c.beginPath(); c.roundRect(x - w / 2, y, w, 26, 6); c.fill(); c.fillStyle = '#fff'; c.fillText(l, x, y + 18.5, w - 14); };
    const person = (id, x, y, o) => { const s = S.get(id); if (!s) return; c.save(); c.translate(x, y); c.scale(K, K); drawChar(c, s.look, { t: now, mood: line?.id === id ? 'talk' : null, ...o }); c.restore(); };
    const HX = DX;
    person(sc.host, HX, FY - 46, { dir: 'front', sit: true, type: edit });
    c.fillStyle = 'rgba(0,0,0,.2)'; c.fillRect(HX - 122, FY - 22, 250, 14); c.fillStyle = '#6b4a32'; c.beginPath(); c.roundRect(HX - 126, FY - 66, 252, 30, 5); c.fill(); c.fillStyle = '#4f3524'; c.fillRect(HX - 126, FY - 42, 252, 46);
    if (!edit) { c.fillStyle = '#fbfaf6'; if (p >= 1 && !q) { c.save(); c.translate(HX - 66, FY - 54); c.rotate(-.08); c.fillRect(-22, -9, 44, 20); c.fillStyle = '#b9c2cc'; for (let i = 0; i < 3; i++) c.fillRect(-16, -4 + i * 5, 30 - i * 5, 1.8); c.restore(); } }
    if (edit) { // 화면과 자판, 자판을 두드리는 손
      c.fillStyle = '#23272e'; c.beginPath(); c.roundRect(HX - 122, FY - 126, 66, 46, 4); c.fill(); c.fillStyle = '#7fb4e0'; c.fillRect(HX - 58, FY - 121, 2.5, 36); c.fillStyle = '#23272e'; c.fillRect(HX - 93, FY - 80, 8, 14); c.fillRect(HX - 104, FY - 68, 30, 4);
      c.fillStyle = '#d9dde2'; c.beginPath(); c.roundRect(HX - 40, FY - 64, 80, 17, 3); c.fill(); c.fillStyle = '#aab2bb'; for (let j = 0; j < 3; j++) for (let i = 0; i < 11; i++) c.fillRect(HX - 36 + i * 6.7, FY - 61 + j * 4.6, 5, 3);
      const go = line?.mark && t < line.e - .6, hit = k => go ? Math.max(0, Math.sin(now * 17 + k * Math.PI)) * 6 : 0; for (const k of [0, 1]) { const X = HX + (k ? 17 : -17) + (go ? Math.sin(now * 5 + k * 2) * 5 : 0), Y = FY - 64 - hit(k); c.fillStyle = S.get(sc.host)?.look?.skin || '#f3cfb4'; c.beginPath(); c.ellipse(X, Y, 8.5, 6.5, 0, 0, 7); c.fill(); c.strokeStyle = 'rgba(60,40,25,.45)'; c.lineWidth = 1.4; c.stroke(); if (go && hit(k) < .6) { c.fillStyle = '#1b4f9c'; c.fillRect(X - 3, FY - 57, 6, 3); } } }
    const rd = (sc.reads || []).find(([a, b]) => t >= a && t < b); // 보고서를 읽는 중
    if (rd) { const k = (t - rd[0]) % 2.2, turn = k > 1.8 ? (k - 1.8) / .4 : 0; c.save(); c.translate(HX, FY - 84); c.fillStyle = '#fffef9'; c.strokeStyle = '#b9c2cc'; c.lineWidth = 1.4; c.fillRect(-34, -22, 68, 44); c.strokeRect(-34, -22, 68, 44); c.beginPath(); c.moveTo(0, -22); c.lineTo(0, 22); c.stroke(); c.fillStyle = '#b9c2cc'; for (let j = 0; j < 5; j++) { c.fillRect(-29, -15 + j * 7, 22, 2); c.fillRect(6, -15 + j * 7, 22, 2); }
      if (turn) { c.fillStyle = '#f1ede2'; c.fillRect(0, -22, 34 * (1 - turn * 2), 44); } c.restore(); if (!line) { c.fillStyle = 'rgba(23,20,15,.72)'; c.beginPath(); c.roundRect(HX - 52, FY - 232, 104, 28, 14); c.fill(); c.fillStyle = '#fff'; c.textAlign = 'center'; c.font = '600 15px "Pretendard Variable"'; c.fillText('읽는 중' + '.'.repeat(1 + Math.floor(now * 2) % 3), HX, FY - 213); } }
    tag(sc.host, HX, FY + 12);
    if (sc.guest) { const e = p * p * (3 - 2 * p), x = q ? GX - (GX - 62) * q : 62 + (GX - 62) * e, mv = p < 1 || q > 0; if (q < 1) { person(sc.guest, x, FY + 6, { dir: 'side', flip: q > 0, walk: mv ? now * 6 : null, hold: !q && p < 1 }); if (!mv) tag(sc.guest, x, FY + 12); } }
    if (edit) { // 고치는 종이: 뺀 문장은 줄이 그어지고 새 문장이 한 글자씩 적힌다
      const px = small ? 12 : 40, pw = small ? 268 : 440, m = sc.marks.filter(l => t >= l.s).at(-1), k = m ? sc.marks.indexOf(m) + 1 : 0, f = m ? Math.min(1, (t - m.s) / Math.max(1, m.e - m.s - 1)) : 0;
      const at = fs => { c.font = `500 ${fs}px "Pretendard Variable"`; return [m?.mark.before ? wrap(c, m.mark.before, pw - 36).slice(0, 4) : [], m?.mark.after ? wrap(c, m.mark.after, pw - 36) : []]; };
      const Q = sheet(fs => at(fs).map(x => x.length), small), [B, A] = at(Q.fs), py = Q.py, ph = Q.ph;
      c.fillStyle = 'rgba(0,0,0,.18)'; c.fillRect(px + 6, py + 8, pw, ph); c.fillStyle = '#fffef9'; c.fillRect(px, py, pw, ph); c.fillStyle = '#1b4f9c'; c.fillRect(px, py, pw, 5);
      c.textAlign = 'left'; c.fillStyle = '#8b95a1'; c.font = '700 15px "Pretendard Variable"'; c.fillText(sc.role === '기안' ? '초안 쓰는 중' : m ? `수정본 고치는 중 ${k}/${sc.marks.length}` : '수정본', px + 18, py + 32);
      if (m) { let y = py + 62; c.font = `500 ${Q.fs}px "Pretendard Variable"`; for (const l of B) { c.fillStyle = '#a1261d'; c.fillText(l, px + 18, y); c.fillRect(px + 18, y - 6, c.measureText(l).width * Math.min(1, f * 2.2), 2); y += Q.lh; }
        if (A.length) { y += B.length ? 8 : 0; let left = Math.floor(m.mark.after.length * Math.min(1, f * 1.15)); const done = []; for (const l of A) { if (left <= 0) break; done.push(l.slice(0, left)); left -= l.length + 1; } c.fillStyle = '#0f5f3a'; for (const l of done.slice(-Q.room(B.length))) { c.fillText(l, px + 18, y); y += Q.lh; } } }
    }
    if (sc.stamp && t >= sc.stamp && !q) { const z = Math.min(1, (t - sc.stamp) / .28), r = 1 + (1 - z) * 1.4, no = sc.step.result === '반려'; c.save(); c.translate(W / 2 - (small ? 0 : 10), FY - 250); c.rotate(-.14); c.scale(r, r); c.globalAlpha = z; c.fillStyle = 'rgba(255,255,255,.9)'; c.beginPath(); c.arc(0, 0, 58, 0, 7); c.fill(); c.strokeStyle = c.fillStyle = '#c0362c'; c.lineWidth = 5; c.beginPath(); c.arc(0, 0, 54, 0, 7); c.stroke(); c.font = '800 34px "Pretendard Variable"'; c.textAlign = 'center'; c.fillText(sc.seal || (no ? '반려' : sc.role), 0, 12); c.restore(); }
    if (line && !line.mark) bubble(c, line.id === sc.host ? HX : GX, FY - 46 - 50 * K - (line.id === sc.host ? -8 : -36), line.text, small, W);
  }
}
