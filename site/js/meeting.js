// 회의 녹화 재생: 회의실에 들어와 앉고, 주재자가 열고, 차례로 말하고, 마치고 나가는 모습을 처음부터 끝까지 보여 준다.
// 녹화 자료는 그날의 회의 이벤트(참석자, 회의실, 발언 순서와 발언 내용)다.
import { esc, kstTime, openModal } from './util.js';
import { drawChar } from './chars.js';
import { THEME, FLOORPAT, floorPattern } from './local.js';

const W = 960, H = 500, K = 1.75, WALK = 2.6;
const wrap = (c, s, max) => { const out = []; let l = ''; for (const w of s.split(' ')) { const n = l ? l + ' ' + w : w; if (l && c.measureText(n).width > max) { out.push(l); l = w; } else l = n; } if (l) out.push(l); return out; };

// 대본을 시간표로: 입장 → 발언들 → 마무리
export function schedule(ev) {
  let t = WALK + 0.8; const lines = (ev.dlg || []).map(([who, text]) => { const d = 1.5 + text.length * 0.085, x = { who, text, s: t, e: t + d }; t += d + 0.45; return x; });
  return { lines, out: t + 0.8, end: t + 0.8 + WALK };
}

export function playMeeting(ev, S, info = {}) {
  const att = (ev.with || []).filter(i => S.get(i)), chair = ev.actor, P = schedule(ev), who = k => k === 'A' ? chair : k === 'B' ? ev.target : (ev.with || [])[+k];
  const nm = i => S.get(i)?.title || '';
  const T = THEME[(ev.target || '').slice(0, 3).toUpperCase()], fp = T && FLOORPAT[(ev.target || '').slice(0, 3).toUpperCase()]?.meeting;
  const n = Math.min(att.length, 14), up = Math.ceil(n / 2), dn = n - up, gap = Math.min(92, 640 / Math.max(1, up)), tw = Math.max(260, up * gap + 40), tx = 520 - tw / 2;
  const door = [W - 30, H - 46];
  const seats = [{ id: chair, x: tx - 44, y: 300, dir: 'side' }];
  att.slice(0, 14).forEach((id, i) => { const top = i % 2 === 0, k = i >> 1, m = top ? up : dn; seats.push({ id, x: 520 + (k - (m - 1) / 2) * gap, y: top ? 246 : 402, dir: top ? 'front' : 'back' }); });
  openModal(`<div class="mt-play"><div class="eyebrow">회의 녹화 · ${kstTime(ev.t)}${ev.dur ? ` · ${ev.dur}분` : ''}</div><h2>${esc(ev.title || info.title || '회의')}</h2>
    <p class="small muted">${esc(info.room || '')} · 주재 ${esc(nm(chair))} · 참석 ${att.length}명${att.length > 14 ? ' (화면에는 14명까지)' : ''} <span class="tag demo">시뮬레이션</span></p>
    <div class="mt-stage"><canvas id="mtc" aria-label="회의 진행 모습. 발언 내용은 아래 목록에 글로 있습니다."></canvas><button class="mt-big" aria-label="재생">▶</button></div>
    <div class="mt-bar"><button class="btn on" id="mtp">일시정지</button><input type="range" id="mts" min="0" max="${P.end.toFixed(1)}" step="0.1" value="0" aria-label="재생 위치"><span class="num" id="mtt"></span><button class="btn" id="mtx">1배</button></div>
    <ol class="mt-lines">${P.lines.map((l, i) => `<li data-i="${i}"><button><span class="num">${fmt(l.s)}</span><b>${esc(nm(who(l.who)))}</b><span>${esc(l.text)}</span></button></li>`).join('')}</ol>
    ${info.minutes?.length ? `<h3 class="ph">회의록</h3><ol class="minutes">${info.minutes.map(x => `<li>${esc(x)}</li>`).join('')}</ol>` : ''}</div>`, sheet => {
    sheet.classList.add('wide');
    const cv = sheet.querySelector('#mtc'), c = cv.getContext('2d'), dpr = Math.min(2, window.devicePixelRatio || 1); cv.width = W * dpr; cv.height = H * dpr;
    const st = { t: 0, play: true, sp: 1, last: performance.now() }, bar = sheet.querySelector('#mts'), pb = sheet.querySelector('#mtp'), big = sheet.querySelector('.mt-big'), xs = sheet.querySelector('#mtx'), items = [...sheet.querySelectorAll('.mt-lines li')];
    const set = p => { if (p && st.t >= P.end) st.t = 0; st.play = p; pb.textContent = p ? '일시정지' : st.t >= P.end ? '처음부터' : '재생'; big.hidden = p; };
    pb.onclick = big.onclick = cv.onclick = () => set(!st.play);
    xs.onclick = () => { st.sp = st.sp === 1 ? 2 : st.sp === 2 ? .5 : 1; xs.textContent = st.sp + '배'; };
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

  function scene(c, t, now, line) {
    // 방: 벽, 창, 화면, 바닥
    c.fillStyle = T?.wall || '#e7e0d2'; c.fillRect(0, 0, W, 150);
    const h = +(ev.t || '').slice(11, 13), day = h >= 7 && h < 18;
    for (let i = 0; i < 3; i++) { c.fillStyle = '#cbbfa8'; c.fillRect(40 + i * 92, 28, 78, 88); c.fillStyle = day ? '#a9cbe2' : '#22304d'; c.fillRect(45 + i * 92, 33, 68, 78); c.fillStyle = 'rgba(255,255,255,.35)'; c.fillRect(77 + i * 92, 33, 3, 78); }
    c.fillStyle = '#1c2733'; c.fillRect(360, 18, 330, 112); c.strokeStyle = '#c9a24b'; c.lineWidth = 2; c.strokeRect(360, 18, 330, 112);
    c.fillStyle = '#fff'; c.textAlign = 'center'; c.font = '700 19px "Pretendard Variable"'; c.fillText((ev.title || '회의').slice(0, 20), 525, 66);
    c.font = '500 13px "Pretendard Variable"'; c.fillStyle = '#b9c7dd'; c.fillText(line ? `발언: ${nm(who(line.who))}` : t < WALK + .8 ? '입장' : t >= P.out ? '회의를 마쳤습니다' : '', 525, 94);
    const pal = T?.meeting || ['#8a6a4c', '#7c5d41'];
    if (fp) floorPattern(c, fp, 0, 150, W, H - 150, pal); else { c.fillStyle = pal[0]; c.fillRect(0, 150, W, H - 150); c.fillStyle = pal[1]; for (let y = 150, k = 0; y < H; y += 22, k++) { c.fillRect(0, y, W, 1.5); for (let x = (k % 2) * 60; x < W; x += 120) c.fillRect(x, y, 1.5, 22); } }
    c.fillStyle = 'rgba(0,0,0,.16)'; c.fillRect(0, 150, W, 6);
    c.fillStyle = '#6e4a30'; c.beginPath(); c.roundRect(W - 58, H - 132, 52, 96, 3); c.fill(); c.fillStyle = '#e2c27a'; c.beginPath(); c.arc(W - 48, H - 84, 3, 0, 7); c.fill();
    c.fillStyle = 'rgba(40,60,90,.22)'; c.beginPath(); c.ellipse(500, 326, tw / 2 + 130, 128, 0, 0, 7); c.fill(); // 러그
    // 사람: 뒷줄 → 주재자 → 탁자 → 앞줄 순서로 겹쳐 그린다
    const place = (s, i) => { const inn = Math.max(0, Math.min(1, (t - i * .09) / (WALK - .6))), out = t >= P.out ? Math.max(0, Math.min(1, (t - P.out - (seats.length - i) * .05) / (WALK - .8))) : 0, f = out ? 1 - out : inn, e = f * f * (3 - 2 * f);
      return { x: door[0] + (s.x - door[0]) * e, y: door[1] + (s.y - door[1]) * e, f, moving: f > 0 && f < 1, back: out > 0 }; };
    const speak = line && who(line.who);
    const person = (s, i) => { const p = place(s, i); if (p.f <= 0) return; const me = speak === s.id; c.save(); c.translate(p.x, p.y); c.scale(K, K);
      drawChar(c, S.get(s.id).look, { dir: p.moving ? 'side' : s.dir, flip: p.moving ? !p.back : false, walk: p.moving ? now * 6 + i : null, sit: !p.moving, t: now + i, mood: p.moving ? null : me ? 'talk' : t >= P.out - .8 ? 'smile' : null }); c.restore();
      if (!p.moving) { const l = S.get(s.id).title.slice(0, 11); c.font = '600 11.5px "Pretendard Variable"'; c.textAlign = 'center'; const w = c.measureText(l).width + 10, y = s.dir === 'back' ? p.y + 8 : s.dir === 'front' ? p.y - 92 : p.y + 8; c.fillStyle = me ? '#1b4f9c' : 'rgba(23,20,15,.72)'; c.beginPath(); c.roundRect(p.x - w / 2, y, w, 16, 4); c.fill(); c.fillStyle = '#fff'; c.fillText(l, p.x, y + 12); } };
    const ord = seats.map((s, i) => [s, i]);
    ord.filter(([s]) => s.dir === 'front').forEach(([s, i]) => person(s, i));
    person(seats[0], 0);
    c.fillStyle = 'rgba(0,0,0,.22)'; c.beginPath(); c.roundRect(tx + 4, 262, tw, 92, 34); c.fill();
    c.fillStyle = T?.table?.[0] || '#4a2e1e'; c.beginPath(); c.roundRect(tx, 248, tw, 96, 34); c.fill(); c.fillStyle = T?.table?.[1] || '#6e4a30'; c.beginPath(); c.roundRect(tx + 7, 252, tw - 14, 78, 28); c.fill();
    seats.slice(1).forEach(s => { const y = s.dir === 'front' ? 268 : 306; c.fillStyle = '#f7f4ec'; c.fillRect(s.x - 11, y, 22, 14); c.fillStyle = '#b9c2cc'; for (let k = 0; k < 3; k++) c.fillRect(s.x - 8, y + 3 + k * 3.6, 14 - k * 3, 1.2); });
    ord.filter(([s]) => s.dir === 'back').forEach(([s, i]) => person(s, i));
    if (line && speak) { const s = seats.find(x => x.id === speak); if (s) bubble(c, s, line.text); }
  }
  function bubble(c, s, text) {
    c.font = '600 17px "Pretendard Variable"'; const L = wrap(c, text, 250), w = Math.max(...L.map(l => c.measureText(l).width)) + 30, h = L.length * 23 + 18, tip = s.y - (s.dir === 'front' ? 96 : 84);
    const x = Math.max(12, Math.min(W - w - 12, s.x - w / 2)), y = Math.max(6, tip - h - 10);
    c.fillStyle = '#fff'; c.strokeStyle = '#1b4f9c'; c.lineWidth = 2; c.beginPath(); c.roundRect(x, y, w, h, 12); c.fill(); c.stroke();
    const bx = Math.max(x + 18, Math.min(x + w - 18, s.x)); c.beginPath(); c.moveTo(bx - 8, y + h - 1); c.lineTo(s.x, y + h + 11); c.lineTo(bx + 8, y + h - 1); c.fill(); c.beginPath(); c.moveTo(bx - 8, y + h); c.lineTo(s.x, y + h + 11); c.lineTo(bx + 8, y + h); c.stroke();
    c.fillStyle = '#191f28'; c.textAlign = 'left'; L.forEach((l, i) => c.fillText(l, x + 15, y + 27 + i * 23));
  }
}
const fmt = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
