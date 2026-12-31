// 보고 녹화: 문서 한 건이 검토자 방, 작성자 자리, 컴플라이언스, 결재권자 방을 차례로 거치는 모습을 실제 결재 기록대로 이어서 재생한다.
import { esc, kstTime, roleOf, signLog } from './util.js';
import { drawChar } from './chars.js';
import { player, bubble, wrap } from './meeting.js';

const IN = 2.2, OUT = 1.6, WALL = { 검토: '#dfe4ea', 수정: '#e9e1cf', 협조: '#dde7e0', 결재: '#e6dccb', 보고: '#e4dfd2' }, FLOOR = { 검토: '#8d755a', 수정: '#a98a63', 협조: '#7f8a84', 결재: '#6b4632', 보고: '#8a6f52' };
const read = x => 1.5 + x.length * 0.085;

// 결재 기록 → 장면들. 장면마다 들어와서 말하고(또는 고치고) 나간다
function script(d) {
  const st = d.steps || d.approval, au = d.author, rv = d.reviewer || st.find(s => /검토/.test(s.step))?.who, scenes = [], lines = []; let t = .4;
  for (const s of st) {
    const role = roleOf(s.step, d.kind); if (role === '기안' || (!s.talk?.length && !s.changes?.length)) continue;
    const who = w => ({ author: au, reviewer: rv, partner: 'comp_1', approver: s.who })[w] || s.who, sc0 = { role, step: s, host: role === '수정' ? au : s.who, guest: role === '수정' ? null : au, s: t, marks: [] }; let sc = sc0; t += role === '수정' ? 1 : IN;
    const say = (id, text, mark) => { const l = { id, text, s: t, e: t + read(text), sc }; if (mark) { l.mark = mark; sc.marks.push(l); l.e += 1.4; } lines.push(l); t = l.e + .4; };
    for (const c of s.changes || []) say(au, c.before && c.after ? `이 문장을 고칩니다. ${c.why}` : c.before ? `이 문장은 뺍니다. ${c.why}` : `설명을 보탭니다. ${c.why}`, c);
    if (role === '수정') { sc.edit = true; const other = (s.talk || []).map(([w]) => who(w)).find(i => i !== au);
      if (other) { sc.out = t; t += .5; sc.e = t; scenes.push(sc); sc = { role, step: s, host: other, guest: au, s: t, marks: [] }; t += IN; } } // 고친 것을 들고 상대의 자리로 간다
    for (const [w, x] of s.talk || []) say(who(w), x);
    if (/결재|협조/.test(role) && s.result !== '보완 요청') { sc.stamp = t; t += 1.8; }
    sc.out = t; t += OUT; sc.e = t; t += .3; scenes.push(sc);
  }
  return { scenes, P: { lines, end: t } };
}

export function playReport(d, S) {
  const { scenes, P } = script(d), nm = i => S.get(i)?.title || i; if (!scenes.length) return;
  play(d, S, scenes, P, { eyebrow: `보고 녹화 · ${kstTime(d.drafted_at || d.approval?.[0]?.at || d.published_at)} 기안`, title: d.title, sub: `${esc(d.kind_name)} · 기안 ${esc(nm(d.author))}${d.stage ? ` · 지금 ${esc(d.stage)} 차례` : ' · 결재 완료'}`, extra: `<h3 class="ph">결재 기록</h3>${signLog(d, S)}` });
}

// 활동 일지의 보고 한 건 (A가 B에게)
export function playTalk(ev, S) {
  const sc = { role: '보고', step: {}, host: ev.target, guest: ev.actor, s: .3, marks: [] }, lines = []; let t = .3 + IN;
  for (const [k, x] of ev.dlg) { lines.push({ id: k === 'A' ? ev.actor : ev.target, text: x, s: t, e: t + read(x), sc }); t += read(x) + .4; }
  sc.out = t; sc.e = t + OUT; play({}, S, [sc], { lines, end: sc.e }, { eyebrow: `보고 녹화 · ${kstTime(ev.t)}`, title: `${S.get(ev.actor)?.title} → ${S.get(ev.target)?.title}`, sub: '', extra: '' });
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
    const names = ['기안', ...scenes.map(s => s.role)].filter((x, i, a) => a.indexOf(x) === i), cw = small ? 84 : 92; if (d.kind) names.forEach((x, i) => { const on = x === sc.role, past = names.indexOf(sc.role) > i, X = 20 + i * (cw + 8); c.fillStyle = on ? '#1b4f9c' : past ? '#e6f5ee' : 'rgba(255,255,255,.85)'; c.beginPath(); c.roundRect(X, 16, cw, 32, 16); c.fill(); c.fillStyle = on ? '#fff' : past ? '#137a4b' : '#8b95a1'; c.font = '700 16px "Pretendard Variable"'; c.textAlign = 'center'; c.fillText((past ? '✓ ' : '') + x, X + cw / 2, 38); });
    // 사람과 책상
    const tag = (id, x, y) => { c.font = `600 ${small ? 17 : 16}px "Pretendard Variable"`; const l = nm(id).slice(0, 16), w = c.measureText(l).width + 18; c.textAlign = 'center'; c.fillStyle = line?.id === id ? '#1b4f9c' : 'rgba(23,20,15,.78)'; c.beginPath(); c.roundRect(x - w / 2, y, w, 26, 6); c.fill(); c.fillStyle = '#fff'; c.fillText(l, x, y + 18.5); };
    const person = (id, x, y, o) => { const s = S.get(id); if (!s) return; c.save(); c.translate(x, y); c.scale(K, K); drawChar(c, s.look, { t: now, mood: line?.id === id ? 'talk' : null, ...o }); c.restore(); };
    const HX = DX;
    person(sc.host, HX, FY - 46, { dir: 'front', sit: true });
    c.fillStyle = 'rgba(0,0,0,.2)'; c.fillRect(HX - 122, FY - 22, 250, 14); c.fillStyle = '#6b4a32'; c.beginPath(); c.roundRect(HX - 126, FY - 66, 252, 30, 5); c.fill(); c.fillStyle = '#4f3524'; c.fillRect(HX - 126, FY - 42, 252, 46);
    if (!edit) { c.fillStyle = '#fbfaf6'; if (p >= 1 && !q) { c.save(); c.translate(HX - 66, FY - 54); c.rotate(-.08); c.fillRect(-22, -9, 44, 20); c.fillStyle = '#b9c2cc'; for (let i = 0; i < 3; i++) c.fillRect(-16, -4 + i * 5, 30 - i * 5, 1.8); c.restore(); } }
    tag(sc.host, HX, FY + 12);
    if (sc.guest) { const e = p * p * (3 - 2 * p), x = q ? GX - (GX - 62) * q : 62 + (GX - 62) * e, mv = p < 1 || q > 0; if (q < 1) { person(sc.guest, x, FY + 6, { dir: 'side', flip: q > 0, walk: mv ? now * 6 : null, hold: !q && p < 1 }); if (!mv) tag(sc.guest, x, FY + 12); } }
    if (edit) { // 고치는 종이: 뺀 문장은 줄이 그어지고 새 문장이 한 글자씩 적힌다
      const px = small ? 12 : 40, pw = small ? 268 : 440, py = small ? 150 : 76, ph = small ? 330 : 300; c.fillStyle = 'rgba(0,0,0,.18)'; c.fillRect(px + 6, py + 8, pw, ph); c.fillStyle = '#fffef9'; c.fillRect(px, py, pw, ph); c.fillStyle = '#1b4f9c'; c.fillRect(px, py, pw, 5);
      const m = sc.marks.filter(l => t >= l.s).at(-1), k = m ? sc.marks.indexOf(m) + 1 : 0, f = m ? Math.min(1, (t - m.s) / Math.max(1, m.e - m.s - 1)) : 0; c.textAlign = 'left'; c.fillStyle = '#8b95a1'; c.font = '700 15px "Pretendard Variable"'; c.fillText(m ? `2안 고치는 중 ${k}/${sc.marks.length}` : '2안', px + 18, py + 32);
      if (m) { let y = py + 62; c.font = `500 ${small ? 17 : 18}px "Pretendard Variable"`; if (m.mark.before) for (const l of wrap(c, m.mark.before, pw - 36).slice(0, 4)) { c.fillStyle = '#a1261d'; c.fillText(l, px + 18, y); c.fillRect(px + 18, y - 6, c.measureText(l).width * Math.min(1, f * 2.2), 2); y += 27; }
        if (m.mark.after) { y += m.mark.before ? 8 : 0; const all = wrap(c, m.mark.after, pw - 36); let left = Math.floor(m.mark.after.length * Math.min(1, f * 1.15)); for (const l of all.slice(0, 9)) { if (left <= 0) break; c.fillStyle = '#0f5f3a'; c.fillText(l.slice(0, left), px + 18, y); left -= l.length + 1; y += 27; } } }
    }
    if (sc.stamp && t >= sc.stamp && !q) { const z = Math.min(1, (t - sc.stamp) / .28), r = 1 + (1 - z) * 1.4, no = sc.step.result === '반려'; c.save(); c.translate(W / 2 - (small ? 0 : 10), FY - 250); c.rotate(-.14); c.scale(r, r); c.globalAlpha = z; c.fillStyle = 'rgba(255,255,255,.9)'; c.beginPath(); c.arc(0, 0, 58, 0, 7); c.fill(); c.strokeStyle = c.fillStyle = '#c0362c'; c.lineWidth = 5; c.beginPath(); c.arc(0, 0, 54, 0, 7); c.stroke(); c.font = '800 34px "Pretendard Variable"'; c.textAlign = 'center'; c.fillText(no ? '반려' : sc.role, 0, 12); c.restore(); }
    if (line && !line.mark) bubble(c, line.id === sc.host ? HX : GX, FY - 46 - 50 * K - (line.id === sc.host ? -8 : -36), line.text, small, W);
  }
}
