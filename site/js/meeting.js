// 회의 녹화 재생: 회의실에 들어와 앉고, 주재자가 열고, 차례로 말하고, 마치고 나가는 모습을 처음부터 끝까지 보여 준다.
// 녹화 자료는 그날의 회의 이벤트(참석자, 회의실, 발언 순서와 발언 내용)다.
import { api, esc, kstTime, openModal, shortTitle, skip5 } from './util.js';
import { drawChar } from './chars.js';
import { drawGarden, gardenLife, ribbon } from './garden.js';
import { THEME, FLOORPAT, floorPattern } from './local.js';

const WALK = 2.6;
let W = 1040, H = 560, K = 2; // 화면 구도. 휴대폰에서는 세로로 길게 잡아 사람과 글씨를 키운다
export const wrap = (c, s, max) => { const out = []; let l = ''; for (const w of s.split(' ')) { const n = l ? l + ' ' + w : w; if (l && c.measureText(n).width > max) { out.push(l); l = w; } else l = n; } if (l) out.push(l); return out; };

// 대본을 시간표로: 입장 → 발언들 → 마무리
export function schedule(ev) {
  let t = WALK + 0.8; const lines = (ev.dlg || []).map(([who, text]) => { const d = 1.5 + text.length * 0.085, x = { who, text, s: t, e: t + d }; t += d + 0.45; return x; });
  return { lines, out: t + 0.8, end: t + 0.8 + WALK };
}

// 녹화 재생기: 큰 화면, 재생 위치, 속도, 발언 목록(누르면 그 자리로)
export function player({ eyebrow, title, sub, P, W, H, name, scene, extra, at = 0 }) {
  openModal(`<div class="mt-play"><div class="eyebrow">${esc(eyebrow)}</div><h2>${esc(title)}</h2>
    <p class="small muted">${sub} <span class="tag demo">시뮬레이션</span></p>
    <div class="mt-stage"><canvas id="mtc" aria-label="녹화 화면. 발언 내용은 아래 목록에 글로 있습니다."></canvas><button class="mt-big" aria-label="재생">▶</button></div>
    <div class="mt-bar"><button class="btn" id="mtb" aria-label="5초 뒤로">${skip5()}</button><button class="btn on" id="mtp">❚❚ 일시정지</button><button class="btn" id="mtf" aria-label="5초 앞으로">${skip5(1)}</button><button class="btn" id="mtr" aria-label="처음부터 다시 재생">처음부터</button><button class="btn" id="mtx">1.5배</button><input type="range" id="mts" min="0" max="${P.end.toFixed(1)}" step="0.1" value="0" aria-label="재생 위치"><span class="num" id="mtt"></span></div>
    <ol class="mt-lines">${P.lines.map((l, i) => `<li data-i="${i}"><button><span class="num">${fmt(l.s)}</span><b>${esc(name(l))}</b><span>${esc(l.text)}</span></button></li>`).join('')}</ol>
    ${extra || ''}</div>`, sheet => {
    sheet.classList.add('wide');
    const cv = sheet.querySelector('#mtc'), c = cv.getContext('2d'), dpr = Math.min(2, window.devicePixelRatio || 1); cv.width = W * dpr; cv.height = H * dpr;
    const st = { t: at, play: true, sp: 1.5, last: performance.now() }, bar = sheet.querySelector('#mts'), pb = sheet.querySelector('#mtp'), big = sheet.querySelector('.mt-big'), xs = sheet.querySelector('#mtx'), items = [...sheet.querySelectorAll('.mt-lines li')];
    const set = p => { if (p && st.t >= P.end) st.t = 0; st.play = p; pb.textContent = p ? '❚❚ 일시정지' : '▶ 재생'; big.hidden = p; };
    sheet.querySelector('#mtb').onclick = () => { st.t = Math.max(0, st.t - 5); };
    sheet.querySelector('#mtf').onclick = () => { st.t = Math.min(P.end - .1, st.t + 5); };
    sheet.querySelector('#mtr').onclick = () => { st.t = 0; set(true); };
    pb.onclick = big.onclick = cv.onclick = () => set(!st.play);
    xs.onclick = () => { st.sp = { 1: 1.5, 1.5: 2, 2: 3, 3: 1 }[st.sp]; xs.textContent = st.sp + '배'; }; // 지난 장면은 조금 빠르게 본다
    bar.oninput = () => { st.t = +bar.value; };
    items.forEach(li => li.onclick = () => { st.t = P.lines[+li.dataset.i].s; set(true); });
    let cur = -2;
    const frame = now => {
      if (!cv.isConnected) return;
      const dt = Math.min(.1, (now - st.last) / 1000); st.last = now;
      if (st.play) { st.t += dt * st.sp; if (st.t >= P.end) { st.t = P.end; set(false); } }
      const i = P.lines.findIndex(l => st.t >= l.s && st.t < l.e);
      c.setTransform(dpr, 0, 0, dpr, 0, 0); scene(c, st.t, now / 1000, i < 0 ? null : P.lines[i]);
      if (document.activeElement !== bar || st.play) bar.value = st.t; sheet.querySelector('#mtt').textContent = `${fmt(st.t)} / ${fmt(P.end)}`;
      if (i !== cur) { cur = i; items.forEach((li, k) => li.classList.toggle('on', k === i)); if (i >= 0) { const ol = items[i].parentNode; ol.scrollTop = items[i].offsetTop - ol.offsetTop - ol.clientHeight / 2 + 20; } }
      requestAnimationFrame(frame);
    };
    set(true); requestAnimationFrame(frame);
  });
}

export function playMeeting(ev, S, info = {}) {
  const att = (ev.with || []).filter(i => S.get(i)), chair = ev.actor, P = schedule(ev), who = k => k === 'A' ? chair : k === 'B' ? ev.target : (ev.with || [])[+k];
  const nm = i => S.get(i)?.title || '';
  const T = THEME[(ev.target || '').slice(0, 3).toUpperCase()], fp = T && FLOORPAT[(ev.target || '').slice(0, 3).toUpperCase()]?.meeting;
  const small = window.innerWidth <= 760; [W, H, K] = small ? [600, 640, 1.9] : [1040, 560, 2];
  const most = small ? 10 : 14, CX = small ? W / 2 + 22 : 560, Y1 = small ? 330 : 272, Y2 = small ? 512 : 452, YT = small ? 336 : 278;
  const n = Math.min(att.length, most), up = Math.ceil(n / 2), dn = n - up, gap = Math.min(small ? 96 : 108, (small ? 440 : 720) / Math.max(1, up)), tw = Math.max(260, up * gap + 40), tx = CX - tw / 2;
  const door = [W - 30, H - 46];
  const iv = info.cand, seats = [{ id: chair, x: tx - (small ? 26 : 50), y: YT + 58, dir: 'side' }]; // 면접: 면접위원은 책상 뒤에 나란히, 지원자는 그 앞에 책상 없이 의자에만 앉는다
  if (iv) { const pn = [chair, ...att.filter(i => !iv.has(i))], cd = att.filter(i => iv.has(i)), row = (L, y, dir, g) => L.map((id, k) => ({ id, x: CX + (k - (L.length - 1) / 2) * g, y, dir }));
    seats.splice(0, 1, ...row(pn, Y1, 'front', small ? 110 : 130), ...row(cd, Y2 + 24, 'back', small ? 130 : 160)); }
  else att.slice(0, most).forEach((id, i) => { const top = i % 2 === 0, k = i >> 1, m = top ? up : dn; seats.push({ id, x: CX + (k - (m - 1) / 2) * gap, y: top ? Y1 : Y2, dir: top ? 'front' : 'back' }); });
  player({ eyebrow: `${info.kind || '회의 녹화'} · ${kstTime(ev.t)}${ev.dur ? ` · ${ev.dur}분` : ''}`, title: ev.title || info.title || '회의', sub: `${esc(info.room || '')} · 주재 ${esc(nm(chair))} · 참석 ${att.length}명${att.length > most ? ` (화면에는 ${most}명까지)` : ''}`,
    P, W, H, name: l => nm(who(l.who)), scene, extra: info.minutes?.length ? `<h3 class="ph">${info.head || '회의록'}</h3><ol class="minutes">${info.minutes.map(x => `<li>${esc(x)}</li>`).join('')}</ol>` : '' });

  function scene(c, t, now, line) {
    // 방: 벽, 창, 화면, 바닥
    c.fillStyle = T?.wall || '#e7e0d2'; c.fillRect(0, 0, W, 170);
    const h = +(ev.t || '').slice(11, 13), day = h >= 7 && h < 18;
    for (let i = 0; i < (small ? 1 : 3); i++) { c.fillStyle = '#cbbfa8'; c.fillRect(40 + i * 92, 28, 78, 88); c.fillStyle = day ? '#a9cbe2' : '#22304d'; c.fillRect(45 + i * 92, 33, 68, 78); c.fillStyle = 'rgba(255,255,255,.35)'; c.fillRect(77 + i * 92, 33, 3, 78); }
    const sx = small ? 340 : 580, sw2 = small ? 400 : 420; c.fillStyle = '#1c2733'; c.fillRect(sx - sw2 / 2, 18, sw2, 128); c.strokeStyle = '#c9a24b'; c.lineWidth = 2; c.strokeRect(sx - sw2 / 2, 18, sw2, 128);
    c.fillStyle = '#fff'; c.textAlign = 'center'; c.font = '700 24px "Pretendard Variable"'; c.fillText(ev.title || '회의', sx, 76, sw2 - 28);
    c.font = '500 16px "Pretendard Variable"'; c.fillStyle = '#b9c7dd'; c.fillText(line ? `발언: ${shortTitle(nm(who(line.who)))}` : t < WALK + .8 ? '입장' : t >= P.out ? '회의를 마쳤습니다' : '', sx, 108);
    const pal = T?.meeting || ['#8a6a4c', '#7c5d41'];
    if (fp) floorPattern(c, fp, 0, 170, W, H - 170, pal); else { c.fillStyle = pal[0]; c.fillRect(0, 170, W, H - 170); c.fillStyle = pal[1]; for (let y = 170, k = 0; y < H; y += 22, k++) { c.fillRect(0, y, W, 1.5); for (let x = (k % 2) * 60; x < W; x += 120) c.fillRect(x, y, 1.5, 22); } }
    c.fillStyle = 'rgba(0,0,0,.16)'; c.fillRect(0, 170, W, 6);
    c.fillStyle = '#6e4a30'; c.beginPath(); c.roundRect(W - 58, H - 132, 52, 96, 3); c.fill(); c.fillStyle = '#e2c27a'; c.beginPath(); c.arc(W - 48, H - 84, 3, 0, 7); c.fill();
    c.fillStyle = 'rgba(40,60,90,.22)'; c.beginPath(); c.ellipse(CX - 12, YT + 48, tw / 2 + (small ? 60 : 140), small ? 170 : 146, 0, 0, 7); c.fill(); // 러그
    // 사람: 뒷줄 → 주재자 → 탁자 → 앞줄 순서로 겹쳐 그린다
    const place = (s, i) => { const inn = Math.max(0, Math.min(1, (t - i * .09) / (WALK - .6))), out = t >= P.out ? Math.max(0, Math.min(1, (t - P.out - (seats.length - i) * .05) / (WALK - .8))) : 0, f = out ? 1 - out : inn, e = f * f * (3 - 2 * f);
      return { x: door[0] + (s.x - door[0]) * e, y: door[1] + (s.y - door[1]) * e, f, moving: f > 0 && f < 1, back: out > 0 }; };
    const speak = line && who(line.who);
    const tg = [], person = (s, i) => { const p = place(s, i); if (p.f <= 0) return; const me = speak === s.id; c.save(); c.translate(p.x, p.y); c.scale(K, K);
      drawChar(c, S.get(s.id).look, { dir: p.moving ? 'side' : s.dir, flip: p.moving ? !p.back : false, walk: p.moving ? now * 6 + i : null, sit: !p.moving, t: now + i, mood: p.moving ? null : me ? 'talk' : t >= P.out - .8 ? 'smile' : null }); c.restore();
      if (!p.moving) tg.push({ text: S.get(s.id).title, x: p.x, y: s.dir === 'back' ? p.y + 6 : s.dir === 'front' ? p.y - 50 * K - 6 : p.y + 8, up: s.dir === 'front', me }); };
    const ord = seats.map((s, i) => [s, i]);
    ord.filter(([s]) => s.dir === 'front').forEach(([s, i]) => person(s, i));
    if (!iv) person(seats[0], 0);
    const th = iv ? 58 : 108, tr = iv ? 8 : 38;
    c.fillStyle = 'rgba(0,0,0,.22)'; c.beginPath(); c.roundRect(tx + 4, YT + 14, tw, th - 4, tr); c.fill();
    c.fillStyle = T?.table?.[0] || '#4a2e1e'; c.beginPath(); c.roundRect(tx, YT, tw, th, tr); c.fill(); c.fillStyle = T?.table?.[1] || '#6e4a30'; c.beginPath(); c.roundRect(tx + 7, YT + 4, tw - 14, th - 18, Math.max(4, tr - 6)); c.fill();
    (iv ? seats.filter(s => s.dir === 'front') : seats.slice(1)).forEach(s => { const y = YT + (s.dir === 'front' ? 18 : 62); c.fillStyle = '#f7f4ec'; c.fillRect(s.x - 11, y, 22, 14); c.fillStyle = '#b9c2cc'; for (let k = 0; k < 3; k++) c.fillRect(s.x - 8, y + 3 + k * 3.6, 14 - k * 3, 1.2); });
    ord.filter(([s]) => s.dir === 'back').forEach(([s, i]) => { person(s, i); if (iv && place(s, i).f >= 1) { c.fillStyle = '#5b3d28'; c.beginPath(); c.roundRect(s.x - 15 * K, s.y - 27 * K, 30 * K, 22 * K, 6); c.fill(); c.fillStyle = '#7a5538'; c.beginPath(); c.roundRect(s.x - 12 * K, s.y - 24 * K, 24 * K, 15 * K, 4); c.fill(); c.fillStyle = '#3d2a1c'; for (const d of [-13, 11]) c.fillRect(s.x + d * K, s.y - 5 * K, 2 * K, 7 * K); } }); // 의자 등받이
    nameTags(c, tg, small ? 14 : 13);
    if (line && speak) { const s = seats.find(x => x.id === speak); if (s) bubble(c, s.x, s.y - 50 * K - (s.dir === 'front' ? 12 : -4), line.text, small, W); }
  }
}
// 이름표: 직함을 끝까지 적는다. 옆 사람 것과 겹치면 한 줄 비켜 단다 (up 이면 위로, 아니면 아래로)
function nameTags(c, L, px, W = c.canvas.width / c.getTransform().a) {
  const done = []; c.font = `600 ${px}px "Pretendard Variable"`; c.textAlign = 'center'; const h = px + 6;
  for (const g of L) { const tx = shortTitle(g.text), w = c.measureText(tx).width + 10, x = Math.max(w / 2 + 6, Math.min(W - w / 2 - 6, g.x)); let y = g.y;
    while (done.some(([a, b, d]) => Math.abs(a - x) < (d + w) / 2 + 3 && Math.abs(b - y) < h + 2)) y += (g.up ? -1 : 1) * (h + 3);
    done.push([x, y, w]); c.fillStyle = g.me ? '#1b4f9c' : 'rgba(23,20,15,.8)'; c.beginPath(); c.roundRect(x - w / 2, y, w, h, 5); c.fill(); c.fillStyle = '#fff'; c.fillText(tx, x, y + px + .5); }
}

// 이벤트 하나를 알맞은 영상으로: 행사는 강당, 면접은 지원자가 나오는 면접 녹화, 나머지는 회의
export async function playEvent(ev, S, info = {}) {
  if (ev.type === 'ceremony') return playCeremony(ev, S, info);
  const x = ev.kind === '면접' && ev.rec && await api(`interviews/${ev.rec}.json`).catch(() => null);
  if (!x) return playMeeting(ev, S, info);
  playMeeting(x.rounds[0], new Map([...S, ...x.cast.map(c => [c.id, c])]), { ...info, minutes: x.rounds[0].minutes, kind: '면접 녹화', head: '면접 기록', cand: new Set(x.cast.map(c => c.id)) });
}

// 행사 영상: 강당의 단상과 객석. 시상식은 이름이 불린 사람이 앞으로 나와 상패를 받고, 환영식과 시무식은 단상의 사람들이 차례로 말한다
export function playCeremony(ev, S, info = {}) {
  const all = (ev.with || ev.with_ || []).filter(i => S.get(i)), n = Math.min(ev.winners ?? 3, all.length), up = all.slice(0, n), crowd = all.slice(n), chair = ev.actor, P = schedule({ dlg: ev.dlg });
  const small = window.innerWidth <= 760, W = small ? 600 : 1040, H = small ? 680 : 580, K = small ? 2 : 2.1, KC = small ? 1.45 : 1.5, award = /시상/.test(ev.title || ''), nm = i => S.get(i)?.title || '';
  const who = k => k === 'A' ? chair : k === '*' ? null : (ev.with || ev.with_ || [])[+k], FY = small ? 330 : 318, cx = W / 2;
  const gap = Math.min(small ? 112 : 150, (W - (small ? 210 : 300)) / Math.max(1, n)), x0 = cx - gap * (n - 1) / 2 + (small ? 62 : 80), pos = up.map((_, k) => x0 + k * gap), podium = small ? 78 : 170;
  // 옥상에서 연 행사: 강당 대신 옥상의 잔디 마당이 뒤로 보인다. 그날의 달과 시각을 쓴다
  const roof = (ev.target || '').startsWith('roof'), bg = roof && Object.assign(document.createElement('canvas'), { width: W * 2, height: H * 2 }), gr = { id: 'roof_terrace', rect: [0, 0, W / 1.5, H / 1.5], spots: {} }, go = { stage: 5, day: ev.t.slice(0, 10), at: +ev.t.slice(11, 13) + ev.t.slice(14, 16) / 60, month: +ev.t.slice(5, 7), hour: +ev.t.slice(11, 13), style: '숲', fire: true, grill: /바비큐/.test(ev.title || '') };
  if (roof) { const b = bg.getContext('2d'); b.scale(3, 3); drawGarden(b, gr, go); }
  const call = P.lines.map((l, i) => { const m = award && l.who === 'A' && l.text.match(/^(금상|은상|동상),/); return m ? [i, ['금상', '은상', '동상'].indexOf(m[1])] : null; }).filter(Boolean); // 이름이 불리는 대목
  player({ eyebrow: `행사 영상 · ${kstTime(ev.t)}${ev.dur ? ` · ${ev.dur}분` : ''}`, title: ev.title || '행사', sub: `${esc(roof ? 'RF 옥상정원' : info.room || '11F AURUM 홀')} · 진행 ${esc(nm(chair))} · 객석 ${crowd.length}명`, P, W, H, name: l => l.who === '*' ? '모두' : nm(who(l.who)), scene });

  function scene(c, t, now, line) {
    const inn = Math.max(0, Math.min(1, t / (WALK - .4))), out = t >= P.out ? Math.min(1, (t - P.out) / (WALK - .6)) : 0, ease = x => x * x * (3 - 2 * x), cheer = line?.who === '*', li = line ? P.lines.indexOf(line) : P.lines.findLastIndex(l => t >= l.e);
    const g = c.createLinearGradient(0, 0, 0, FY); g.addColorStop(0, '#141d33'); g.addColorStop(1, '#25345a'); c.fillStyle = g; c.fillRect(0, 0, W, H);
    if (roof) { c.drawImage(bg, 0, 0, W, H); c.save(); c.scale(1.5, 1.5); gardenLife(c, gr, now, go); c.restore(); }
    else for (const s of [0, 1]) { c.fillStyle = '#6d2328'; c.fillRect(s ? W - 46 : 0, 0, 46, FY); c.fillStyle = 'rgba(0,0,0,.22)'; for (let k = 0; k < 3; k++) c.fillRect((s ? W - 46 : 0) + 6 + k * 15, 0, 5, FY); } // 막
    c.fillStyle = award ? '#7a2a2f' : '#1b2a4d'; c.beginPath(); c.roundRect(62, 24, W - 124, 62, 6); c.fill(); c.strokeStyle = '#e2c27a'; c.lineWidth = 2; c.stroke();
    c.fillStyle = '#f4e3b0'; c.textAlign = 'center'; c.font = `700 ${small ? 27 : 30}px "Pretendard Variable"`; c.fillText(ev.title || '행사', cx, 65, W - 150);
    for (let i = 66, k = 0; i < W - 80; i += 30, k++) { c.fillStyle = (award ? ['#e2c27a', '#f4ecd6'] : ['#e2c27a', '#9fb4d8', '#f4ecd6'])[k % (award ? 2 : 3)]; c.beginPath(); c.moveTo(i, 90); c.lineTo(i + 20, 90); c.lineTo(i + 10, 106 + Math.sin(now * 1.6 + k) * 1.5); c.fill(); }
    const sp = line && line.who !== '*' ? (line.who === 'A' ? podium : pos[up.indexOf(who(line.who))]) : null; // 말하는 사람에게 조명
    if (sp != null) { const q = c.createRadialGradient(sp, FY - 50, 10, sp, FY - 50, 190); q.addColorStop(0, 'rgba(255,238,180,.38)'); q.addColorStop(1, 'rgba(255,238,180,0)'); c.fillStyle = q; c.fillRect(0, 100, W, FY); }
    c.fillStyle = roof ? '#a8764b' : '#8a3a3c'; c.fillRect(0, FY - 26, W, 46); c.fillStyle = roof ? '#bb8a5d' : '#a8484a'; c.fillRect(0, FY - 26, W, 5); c.fillStyle = '#e2c27a'; for (let i = 14; i < W; i += 40) c.fillRect(i, FY + 12, 22, 2.4); // 단상
    const cup = (x, y, k) => { c.save(); c.translate(x, y); c.scale(k, k); c.fillStyle = '#e8b84a'; c.beginPath(); c.moveTo(-7, -14); c.lineTo(7, -14); c.quadraticCurveTo(6, -3, 0, -2); c.quadraticCurveTo(-6, -3, -7, -14); c.fill(); c.strokeStyle = '#e8b84a'; c.lineWidth = 2; for (const s of [-1, 1]) { c.beginPath(); c.arc(s * 8, -10, 3.4, 0, 7); c.stroke(); } c.fillRect(-1.5, -3, 3, 5); c.fillStyle = '#4b3424'; c.fillRect(-6, 2, 12, 4); c.restore(); };
    const tg = [], person = (id, x, k, o) => { c.save(); c.translate(x, FY); c.scale(k, k); drawChar(c, S.get(id).look, { t: now + x, ...o }); c.restore(); tg.push({ text: nm(id), x, y: FY + 18, me: line && who(line.who) === id }); };
    const cur = call.filter(([i]) => i <= li).at(-1), got = k => call.some(([i, w]) => w === k && i < li), walk = f => f > 0 && f < 1;
    up.forEach((id, k) => { const f = ease(out ? 1 - out : Math.max(0, Math.min(1, inn * 1.25 - k * .06))); if (f <= 0) return; const front = cur && cur[1] === k && !out;
      person(id, W + 40 + (pos[k] - W - 40) * f, K * (front ? 1.08 : 1), { dir: walk(f) ? 'side' : 'front', flip: walk(f) && !out, walk: walk(f) ? now * 6 + k : null, mood: line && who(line.who) === id ? 'talk' : 'smile', cheer: cheer && !front });
      if (got(k) && !walk(f)) cup(pos[k] + 20, FY - 24, small ? 1.7 : 1.9); });
    { const f = ease(out ? 1 - out : inn), tx = cur && !out && up[cur[1]] && li - cur[0] < 3 && li >= cur[0] && line?.who !== 'A' ? pos[cur[1]] - gap * .52 : podium, prev = scene.x ?? podium; scene.x = Math.abs(tx - prev) < 2 ? tx : prev + (tx - prev) * .07; // 상을 건네러 그 사람 앞으로 간다
      const mv = Math.abs(tx - scene.x) > 3; if (f > 0) person(chair, -40 + (scene.x + 40) * f, K, { dir: walk(f) || mv ? 'side' : 'front', flip: mv ? tx < scene.x : !!out, walk: walk(f) || mv ? now * 6 : null, mood: line?.who === 'A' ? 'talk' : 'smile' }); }
    c.fillStyle = '#4b3424'; c.beginPath(); c.roundRect(podium - 30, FY - 34, 60, 50, 4); c.fill(); c.fillStyle = '#6e4a30'; c.fillRect(podium - 34, FY - 38, 68, 8); c.fillStyle = '#e2c27a'; c.font = '700 20px "Cormorant Garamond", serif'; c.textAlign = 'center'; c.fillText('A', podium, FY - 4); // 연단
    const tape = /개소식/.test(ev.title || '') && P.lines.findIndex(l => /테이프/.test(l.text)); // 테이프 커팅: 말이 끝날 무렵 다 같이 자르고, 잘린 테이프가 양쪽으로 떨어진다
    if (tape !== false && tape >= 0 && !out) { const at_ = P.lines[tape].e - .35, f = t < at_ ? 0 : (t - at_) / .9; ribbon(c, small ? 120 : 250, W - 26, FY - 10, f, pos.filter(() => inn > .9), now, small ? 1.15 : 1.1);
      if (f > 0 && f < 3.4) for (let i = 0; i < 60; i++) { const q = (i * 97) % 101 / 101, y2 = ((now * (110 + i % 5 * 26) + i * 53) % (FY + 60)) - 20; c.save(); c.translate((i * 61 + Math.sin(now * 2 + i) * 24) % W, y2); c.rotate(now * 3 + i); c.fillStyle = ['#e2c27a', '#d9364a', '#ffffff', '#8fb3f0'][i % 4]; c.fillRect(-4, -2.4, 8 * (.6 + q), 4.6); c.restore(); } }
    // 객석: 뒷모습. 박수칠 때 들썩인다
    c.fillStyle = roof ? '#6f9a5a' : '#1a1512'; c.fillRect(0, FY + 20 + (roof ? 0 : 28), W, H - FY); const cols = small ? 8 : 15, rows = Math.ceil((H - FY - 60) / (small ? 62 : 56));
    for (let r = 0; r < rows; r++) for (let k = 0; k < cols; k++) { const i = r * cols + k, x = (k + .5) * W / cols + (r % 2 ? W / cols / 2 : 0) - W / cols / 4, y = FY + 118 + r * (small ? 62 : 56), id = crowd[i];
      c.fillStyle = roof ? '#e9e3d6' : '#4b181c'; c.beginPath(); c.roundRect(x - 24, y - 26, 48, 40, 8); c.fill(); if (!id || inn < .15 + (i % 7) * .08) continue;
      c.save(); c.translate(x, y + (cheer ? -Math.abs(Math.sin(now * 7 + i)) * 7 : 0)); c.scale(KC, KC); drawChar(c, S.get(id).look, { dir: 'back', t: now + i, cheer, sit: !cheer }); c.restore(); }
    nameTags(c, tg, 14);
    if (cheer || (t >= P.out - .8 && !out)) for (let i = 0; i < 46; i++) { const y = ((now * (90 + i % 5 * 24) + i * 53) % (H + 40)) - 20, x = (i * 97 + Math.sin(now * 2 + i) * 26) % W; c.save(); c.translate(x, y); c.rotate(now * 3 + i); c.fillStyle = ['#e2c27a', '#f4ecd6', '#d9534f', '#9fb4d8'][i % 4]; c.fillRect(-4, -2, 8, 4); c.restore(); } // 색종이
    if (line && sp != null && line.who !== 'A' && /켜 보겠|치겠습니다|틀겠습니다|부르겠/.test(line.text)) for (let i = 0; i < 9; i++) { const q = (now * .45 + i / 9) % 1; c.globalAlpha = 1 - q; c.fillStyle = ['#e2c27a', '#ffffff', '#f3b6cf'][i % 3]; c.font = `700 ${22 + i % 3 * 6}px serif`; c.textAlign = 'center'; c.fillText(i % 2 ? '♪' : '♫', sp + Math.sin(i * 2.1 + now) * 46 + (i - 4) * 9, FY - 30 - q * 130); c.globalAlpha = 1; }
    if (cheer) { c.font = `700 ${small ? 30 : 32}px "Pretendard Variable"`; c.textAlign = 'center'; const w = c.measureText(line.text).width + 44; c.fillStyle = '#fff3cf'; c.strokeStyle = '#c9a24b'; c.lineWidth = 2; c.beginPath(); c.roundRect(cx - w / 2, H - 96, w, 56, 28); c.fill(); c.stroke(); c.fillStyle = '#5a3a12'; c.fillText(line.text, cx, H - 58); }
    else if (line && sp != null) bubble(c, line.who === 'A' ? scene.x : sp, FY - 52 * K, line.text, small, W);
  }
}

// 말풍선: x는 말하는 사람, tip은 머리 위 높이
export function bubble(c, px, tip, text, small, W) {
  c.font = `600 ${small ? 24 : 21}px "Pretendard Variable"`; const L = wrap(c, text, small ? 420 : 400), LH = small ? 32 : 28, w = Math.max(...L.map(l => c.measureText(l).width)) + 30, h = L.length * LH + 20;
  const x = Math.max(12, Math.min(W - w - 12, px - w / 2)), y = Math.max(6, tip - h - 10), bx = Math.max(x + 18, Math.min(x + w - 18, px));
  c.fillStyle = '#fff'; c.strokeStyle = '#1b4f9c'; c.lineWidth = 2; c.beginPath(); c.roundRect(x, y, w, h, 12); c.fill(); c.stroke();
  c.beginPath(); c.moveTo(bx - 8, y + h - 1); c.lineTo(px, y + h + 11); c.lineTo(bx + 8, y + h - 1); c.fill(); c.beginPath(); c.moveTo(bx - 8, y + h); c.lineTo(px, y + h + 11); c.lineTo(bx + 8, y + h); c.stroke();
  c.fillStyle = '#191f28'; c.textAlign = 'left'; L.forEach((l, i) => c.fillText(l, x + 15, y + LH + 3 + i * LH));
}
const fmt = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
