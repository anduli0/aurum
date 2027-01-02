import { api, esc, h, nowKst, todayKst, kstTime, md, tip, staff, loadErr, nowLabel, onFresh, openProfile, popover, personCard, touch, prob, skip5 } from './util.js';
import { gardenStage, roofSvg } from './garden.js';
import { REPLAY, world, timeline, floorSummary, commuters, PACE, mins, hm, hash } from './sim.js';
import { drawChar } from './chars.js';
import { withNew, building, craneSvg } from './works.js';
import { loadWeather, wx, outfit, skySvg, heavens, moonPath, mix, fogSvg, drift } from './weather.js';

let ABOVE = ['13F', 'PH', '12F', '11F', '10F', '9F', '8F', '7F', '6F', '5F', 'F', '3F', '2F', '1F'];
const GROUND = 880, TX = 200, TW = 360, AX = 650, AW = 190;
const FH = id => id === 'PH' ? 64 : id === '1F' ? 70 : Math.round(49 * 12 / (ABOVE.length - 2)); // 옥상정원이 보이게 층 높이를 조금 낮췄다

function marketState(tz, open, close, off = 0) {
  const d = new Date(new Date(Date.now() + off * 60000).toLocaleString('en-US', { timeZone: tz }));
  const m = d.getHours() * 60 + d.getMinutes(), wd = d.getDay();
  // shortcut: 브라우저에서는 주말만 휴장으로 본다. 공휴일 휴장은 운영 화면(status.json)이 정확하다.
  const st = wd === 0 || wd === 6 ? '휴장' : m < open ? '개장 전' : m < close ? '장중' : '마감';
  return { t: `${d.getMonth() + 1}.${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`, st };
}

export async function viewBuilding(main) {
  let floors, roster, summary, days;
  try { [floors, roster, summary, days] = await Promise.all([api('org/floors.json'), api('org/roster.json'), api('summary.json'), api('events/index.json')]); }
  catch (e) { return loadErr(main, e.message); }
  ABOVE = withNew(ABOVE, floors.floors.filter(f => /^\d+F$/.test(f.id))); const works = await api('org/works.json').catch(() => []);
  const W = world(roster, floors), S = await staff();
  const today = todayKst();
  const garden = await api('org/garden.json').catch(() => ({ steps: [] }));
  const load = async d => { const f = d ? await api(`events/${d}.json`).catch(() => ({ real: [], demo: [] })) : { real: [], demo: [] }; return { evf: f, TL: timeline(W, [...f.real, ...f.demo].sort((a, b) => a.t.localeCompare(b.t)), d || today), day: d || today }; };
  await loadWeather();
  let live = await load(today);
  let cur = live, dirAt = 0, here = [0, 0]; // 지금 본부와 연구소에 있는 사람 수

  main.innerHTML = h`
    <div class="eyebrow">본사 · 서울</div>
    <h1 class="title" lang="en">Sharp minds. Honest numbers.</h1><button class="invite-btn" id="invb"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18v12H3zM3 6l9 7 9-7"/></svg>초대 서한 보내기</button>
    <div class="bld-wrap">
      <div><div class="bld-top"><div class="bld-clocks" id="clocks"></div><div class="stage-date" id="sdate"></div></div><div class="bld-frame"><div class="bld-stage"><div id="stage"></div><canvas id="street" aria-hidden="true"></canvas></div></div>
        <div class="play-bar"><button class="btn" id="bk" aria-label="5초 되감기" hidden>${skip5()}</button><button class="btn on" id="bp" hidden>❚❚ 일시정지</button><button class="btn" id="bf" aria-label="5초 앞으로" hidden>${skip5(1)}</button><button class="btn" id="bl" hidden>실시간</button><div class="chips" id="bx" hidden>${[5, 15, 30, 60, 120].map(s => `<button data-s="${s}" class="${s === 15 ? 'on' : ''}">${s}×</button>`)}</div><input type="range" id="bg" min="0" max="1439" step="0.25" aria-label="시점 선택"><details class="acc cat-s" id="bsa"><summary><span><b>장면 보기</b></span><span class="tag" id="bsn">실시간</span></summary><ul class="cat-l">${[['', '지금', '실시간'], [350, '05:50', '출근길'], [640, '10:40', '한낮'], [1174, '19:34', '퇴근길'], [1312, '21:52', '야간조 교대']].map(([t, at, n]) => `<li><button data-t="${t}"><span class="num">${at}</span><b>${n}</b><span></span></button></li>`)}</ul></details></div>
        <div class="scene-bar"><span class="num" id="bt"></span><span id="bs" hidden></span><span class="small faint" id="bw"></span></div><div class="news"><span class="lab">사내 소식</span><ul id="news"></ul></div></div>
      <div class="side-col">
        <div class="panel headline" id="headline"></div>
        <details class="directory" id="dir" ${matchMedia('(min-width: 1000px)').matches ? 'open' : ''}><summary><b>층 안내</b><span class="small faint" id="dirn"></span></summary><div class="co-sets three" role="tablist">${['본부', '연구소', '해외'].map((x, i) => `<button data-g="${i}" class="${i ? '' : 'on'}">${x}</button>`)}</div><div id="dirl"></div></details>
      </div>
    </div>`;

  main.querySelector('#dir .co-sets').onclick = e => { const b = e.target.closest('[data-g]'); if (!b) return; dirAt = +b.dataset.g; b.parentElement.querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b)); draw(); };
  const S_ = { svg: main.querySelector('#stage') }, doorX = id => W.door(W.staff.get(id)).floor === 'A1' ? AX + AW * .68 : TX + TW / 2; // 연구소 사람은 연구소 문으로 드나든다
  renderHeadline(main.querySelector('#headline'), summary, S);
  // 시각: 실시간이거나, 장면 단추나 게이지로 고른 시각부터 sp 배속으로 다시 본다
  let shift = null, last = 0, sp = 15, hold = false;
  const real = () => { const n = nowKst(); return n.getHours() * 60 + n.getMinutes() + (n.getSeconds() + n.getMilliseconds() / 1000) / 60; };
  const scene = t => { let n = '다시 보기'; main.querySelectorAll('#bsa button').forEach(x => { const on = x.dataset.t === t; x.classList.toggle('on', on); if (on) n = x.querySelector('b').textContent; }); main.querySelector('#bsn').textContent = n; };
  const bar = () => { for (const q of ['#bp', '#bk', '#bf', '#bl', '#bx']) main.querySelector(q).hidden = !shift; const p = main.querySelector('#bp'); p.textContent = hold ? '▶ 재생' : '❚❚ 일시정지'; p.classList.toggle('on', !hold); };
  const goLive = () => { shift = null; hold = false; cur = live; REPLAY.at = null; scene(''); bar(); };
  const seek = t => { shift = { t: Math.max(0, t), p: performance.now() }; bar(); };
  const now = () => {
    if (!shift) return real();
    const T = Math.min(1439, shift.t + (hold ? 0 : (performance.now() - shift.p) / 6e4 * sp));
    if (cur.day === today && T >= real()) { goLive(); return real(); } // 지금을 따라잡으면 실시간으로
    return T;
  };
  let drawn = 0;
  const draw = () => {
    drawn = performance.now(); const T = now(), TL = cur.TL, evf = cur.evf, sum = floorSummary(W, TL, T); last = T;
    renderTower(S_.svg, floors, sum, heavens(cur.day, T / 60, wx('SEL', cur.day, T)), roster, T, wx('SEL', cur.day, T), [gardenStage(garden, `${cur.day}T${hm(T)}`), +cur.day.slice(5, 7), building(works, cur.day)]);
    renderDir(main.querySelector('#dirl'), floors, sum, dirAt); main.querySelector('#dirn').textContent = `지금 ${[...sum.values()].reduce((n, f) => n + (f.present || 0), 0)}명`; here = [0, 1].map(k => floors.floors.filter(f => !f.branch && /^A\d$/.test(f.id) === !!k).reduce((n, f) => n + (sum.get(f.id)?.present || 0), 0));
    renderNews(main.querySelector('#news'), [...evf.real, ...evf.demo], T, S, W);
  };
  main.querySelector('#invb').onclick = () => import('./letter.js').then(m => m.sendInvite(true));
  const cv = main.querySelector('#street'), c = cv.getContext('2d');
  main.querySelectorAll('#bsa button').forEach(b => b.onclick = async () => {
    const t = b.dataset.t ? +b.dataset.t : null;
    cur = live;
    if (t != null && t > real()) { const prev = days.filter(d => d < today).pop(); if (prev) cur = await load(prev); } // 아직 오지 않은 시각은 보여 주지 않는다
    hold = true; if (t != null) seek(t); else goLive(); // 고른 장면은 멈춘 채로 보인다. 재생은 단추를 눌러야 시작한다
    scene(b.dataset.t); main.querySelector('#bsa').open = false; draw(); main.querySelector('.bld-frame').scrollIntoView({ behavior: 'smooth', block: 'start' });
  });
  main.querySelector('#bp').onclick = () => { const t = now(); hold = !hold; seek(t); };
  main.querySelector('#bf').onclick = () => { seek(now() + 5 * sp / 60); draw(); };
  main.querySelector('#bk').onclick = () => { seek(now() - 5 * sp / 60); draw(); }; // 지금 속도로 5초 동안 본 만큼
  main.querySelector('#bl').onclick = () => { goLive(); draw(); };
  main.querySelectorAll('#bx button').forEach(b => b.onclick = () => { const t = now(); sp = +b.dataset.s; seek(t); main.querySelectorAll('#bx button').forEach(x => x.classList.toggle('on', x === b)); });
  const gauge = main.querySelector('#bg'); let drag = false;
  gauge.oninput = () => { drag = true; hold = true; seek(cur.day === today ? Math.min(+gauge.value, real() - .05) : +gauge.value); scene(null); };
  gauge.onchange = () => { drag = false; };
  function street() { // 정문 앞 보도: 왼쪽·오른쪽 길 끝과 정문 사이를 걷는다
    if (!document.body.contains(cv)) return;
    const T = now(), TL = cur.TL; if (Math.abs(T - last) > (shift ? 0.4 : 0.25) && performance.now() - drawn > 500) draw(); // 빠르게 볼 때도 탑 전체는 1초에 두 번까지만 다시 그린다
    const w = S_.svg.clientWidth, k = w / 900, dpr = window.devicePixelRatio || 1;
    if (cv.width !== Math.round(w * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(950 * k * dpr); cv.style.width = w + 'px'; cv.style.height = 950 * k + 'px'; }
    c.setTransform(k * dpr, 0, 0, k * dpr, 0, 0); c.clearRect(0, 0, 900, 950);
    if (!drag) gauge.value = T;
    REPLAY.at = shift ? { day: cur.day, T, speed: sp, paused: hold } : null; // 층으로 들어가도 이 시각부터 이어 본다
    PACE.w = shift ? sp : 1; const l = commuters(W, TL, T);
    for (const p of l) {
      const h = hash(p.id), left = h % 2, far = left ? -20 : 920, x = far + (doorX(p.id) - far) * p.f, y = GROUND - 1 + h % 9, toRight = (p.dir === 'in') === !!left;
      c.save(); c.translate(x, y); c.scale(0.95, 0.95); c.globalAlpha = Math.min(1, (1 - p.f) * 12);
      drawChar(c, W.staff.get(p.id).look, { dir: 'side', flip: !toRight, walk: T * 60 * (shift ? 13.5 / sp : 5) + h % 10, mood: 'smile', bag: true, ...outfit(wx('SEL', cur.day, T)) }); c.restore();
    }
    main.querySelector('#bt').textContent = `${md(cur.day)} ${hm(T)}`;
    const go = k => l.filter(p => p.dir === k).length, way = [go('in') && `출근길 ${go('in')}명`, go('out') && `퇴근길 ${go('out')}명`].filter(Boolean); main.querySelector('#bw').textContent = [`본부 ${here[0]}명 · 연구소 ${here[1]}명 근무 중`, ...way].join(' · '); // 거리에 사람이 없으면 출퇴근은 적지 않는다
    requestAnimationFrame(street);
  }
  const tick = () => { const el = main.querySelector('#sdate'); if (!el) return; const n = nowKst(), w = wx('SEL', todayKst(), n.getHours() * 60 + n.getMinutes()); el.textContent = nowLabel() + (w ? ` · 서울 ${w.temp.toFixed(0)}° ${w.name}` : ''); setTimeout(tick, 15000); }; // 오른쪽 아래 현재 날짜·시각 (KST)
  const was = REPLAY.at; // 층에서 다시 보던 시각이 있으면 건물도 그 시각부터
  if (was && days.includes(was.day)) { if (was.day !== cur.day) cur = await load(was.day); sp = was.speed; hold = was.paused; scene(null); seek(was.T); main.querySelectorAll('#bx button').forEach(x => x.classList.toggle('on', +x.dataset.s === sp)); }
  draw(); requestAnimationFrame(street); tick();
  onFresh(cv, async () => { const was = cur === live; live = await load(today); if (was) { cur = live; draw(); } });
  // 거리에서 출퇴근하는 사람을 누르면 그 사람이 뜬다 (뒤의 로비로 들어가지 않는다)
  const hitWalker = e => { const b = S_.svg.getBoundingClientRect(), k = b.width / 900, x = (e.clientX - b.left) / k, y = (e.clientY - b.top) / k; let best = null;
    for (const p of commuters(W, cur.TL, now())) { const h = hash(p.id), far = h % 2 ? -20 : 920, px = far + (doorX(p.id) - far) * p.f, py = GROUND - 1 + h % 9, d = Math.abs(px - x); if (d < 30 && y > py - 62 && y < py + 16 && (!best || d < best.d)) best = { id: p.id, d, dir: p.dir }; } return best; };
  const stg = main.querySelector('.bld-stage');
  stg.addEventListener('click', e => { const p = hitWalker(e); if (!p) return; e.stopPropagation(); e.preventDefault(); const s = W.staff.get(p.id); if (touch()) popover(personCard(s, p.dir === 'in' ? '출근하는 길' : '퇴근하는 길', null, true), e.clientX, e.clientY); else openProfile(p.id); }, true);
  stg.addEventListener('mousemove', e => stg.classList.toggle('on-walker', !!hitWalker(e)));
  { const sg = main.querySelector('.bld-stage'); if (sg.scrollWidth > sg.clientWidth) sg.scrollLeft = sg.scrollWidth; } // 휴대폰: 본관부터 오른쪽 위 지구본과 연구소까지 보이게
}

function renderTower(el, floors, sum, H, roster, T, w, [gStage, gMonth, rising]) {
  const [s1, s2, s3] = H.sky, mode = H.mode, night = mode === 'night';
  const byId = Object.fromEntries(floors.floors.map(f => [f.id, f]));
  let y = GROUND, out = [];
  const pos = {};
  for (const id of [...ABOVE].reverse()) { const fh = FH(id); y -= fh; pos[id] = [TX, y, TW, fh]; }
  pos.B1 = [TX, GROUND + 4, TW, 50];
  pos.A1 = [AX, GROUND - 70, AW, 70]; pos.A2 = [AX, GROUND - 70 - 54, AW, 54]; pos.A3 = [AX, GROUND - 70 - 108, AW, 54]; pos.A4 = [AX, GROUND - 70 - 162, AW, 54];
  const top = pos[ABOVE[0]][1]; // 맨 위층(13F) 지붕

  const win = (x, y, w, hh, lit, act, i, n) => {
    const glass = lit ? (act ? '#ffe3a1' : '#f2cf86') : night ? '#1b2438' : mode === 'day' ? '#9dbcd2' : mix('#6d6f86', s3, .5 * H.glow); // 해 질 녘 유리에 노을이 비친다
    let s = `<rect x="${x}" y="${y}" width="${w}" height="${hh}" rx="2.5" fill="${glass}" ${lit && act ? 'stroke="#fff1c4" stroke-width="1.2"' : ''}/>`; // 흐림 필터 대신 테두리: 창마다 필터를 걸면 화면이 무거워진다
    if (!lit && !night) s += `<path d="M${x + 4} ${y + hh - 3} L${x + w * 0.6} ${y + 3}" stroke="rgba(255,255,255,.35)" stroke-width="3"/>`;
    if (lit) { // 창 안의 작은 실루엣
      const k = Math.min(3, Math.ceil(n / 7) + (i % 2));
      for (let j = 0; j < k && i * 3 + j < n * 1.2; j++) {
        const px = x + 7 + j * (w - 10) / Math.max(1, k), py = y + hh - 4;
        s += `<g><rect x="${px - 3.4}" y="${py - 8}" width="6.8" height="8" rx="2.8" fill="#3b2f25" opacity=".8"/><circle cx="${px}" cy="${py - 11}" r="4" fill="#3b2f25" opacity=".85"/></g>`;
      }
    }
    return s;
  };

  const floorG = (id, [x, y, w, fh], kind) => {
    const f = sum.get(id) || { present: 0, tasks: [] }, lit = f.present > 0, act = f.tasks.length > 0;
    const facade = kind === 'annex' ? '#2a2620' : id === 'PH' ? '#221d17' : '#1e1b17';
    const wn = kind === 'annex' ? 4 : 7, gap = 8, ww = (w - 28 - gap * (wn - 1)) / wn;
    let s = `<g class="floor-hit" data-floor="${id}" tabindex="0" role="link" aria-label="${id} ${esc(byId[id]?.name)}, 현재 ${f.present}명, 진행 업무 ${f.tasks.length}건">
      <rect class="fl-glass" x="${x}" y="${y}" width="${w}" height="${fh}" fill="${facade}" stroke="#3b342a" stroke-width="1"/>
      <rect x="${x}" y="${y + fh - 4}" width="${w}" height="4" fill="#4a3f2e"/>`;
    if (id === '1F' || id === 'A1') { // 본사와 연구소 모두 1층은 유리 로비와 정문
      const lab = id === 'A1', mx = lab ? x + w * .68 : x + w / 2, cw = lab ? 34 : 46, tint = lab ? '#8fb3a0' : '#c9a24b';
      s += `<rect x="${x + 14}" y="${y + 12}" width="${w - 28}" height="${fh - 16}" fill="${lit ? '#f0d08e' : night ? '#1b2438' : '#9dbcd2'}" opacity=".9"/>
        ${[0, 1, 2, 3, 4, 5].map(i => `<line x1="${x + 14 + i * (w - 28) / 6}" y1="${y + 12}" x2="${x + 14 + i * (w - 28) / 6}" y2="${y + fh - 4}" stroke="#2b251d" stroke-width="2"/>`).join('')}
        <path d="M${mx - cw} ${y + 10} h${cw * 2} l8 -8 h-${cw * 2 + 16}z" fill="${tint}"/>
        <text x="${mx}" y="${y + 8}" text-anchor="middle" font-family="Pretendard Variable, sans-serif" font-size="7" font-weight="700" letter-spacing="${lab ? 1 : 3}" fill="#17140f">${lab ? '연구소' : 'AURUM'}</text>
        <g transform="translate(${mx} ${y + fh - 4})"><rect x="-18" y="-34" width="36" height="34" fill="#2b251d"/><rect x="-15" y="-31" width="30" height="31" fill="${lit ? '#ffe7b0' : '#3c4a5c'}" opacity=".85"/>
        <line x1="0" y1="-31" x2="0" y2="0" stroke="${tint}" stroke-width="1.5" class="door-spin"/><circle cx="0" cy="-36" r="2" fill="#c9a24b"/></g>`;
    } else if (id === 'B1') {
      for (let i = 0; i < 9; i++) s += `<rect x="${x + 18 + i * 37}" y="${y + 10}" width="24" height="32" fill="#14181e" stroke="#2d3440"/>` +
        [0, 1, 2].map(j => `<circle class="led" style="animation-delay:${(i * 3 + j) * 0.23}s" cx="${x + 24 + i * 37 + j * 6}" cy="${y + 18 + (i + j) % 3 * 8}" r="1.4" fill="${(i + j) % 4 ? '#5fd39a' : '#e9b85a'}"/>`).join('');
    } else {
      for (let i = 0; i < wn; i++) s += win(x + 14 + i * (ww + gap), y + 9, ww, fh - 18, lit, act, i, f.present);
      if (id === 'PH') s += `<line x1="${x}" y1="${y + 2}" x2="${x + w}" y2="${y + 2}" stroke="#c9a24b" stroke-width="2"/>`;
    }
    // 층 이름표: 본관은 왼쪽, 별관은 건물 위에 어두운 띠를 깔고 층 번호와 이름을 크게 쓴다
    const nm = (byId[id]?.name || '').replace(/ · /g, '·'), short = nm.length > 9 ? nm.slice(0, 9) + '…' : nm; // 이름표가 화면 왼쪽 밖으로 나가지 않게
    if (kind === 'annex') {
      const pw = id === 'A1' ? 84 : w - 8; // 1층은 정문이 보이게 이름표를 줄인다
      s += `<rect x="${x + 4}" y="${y + fh / 2 - 10}" width="${pw}" height="20" rx="3" fill="rgba(12,11,9,.82)" stroke="#8a7440" stroke-width=".6"/>
        <text x="${x + 12}" y="${y + fh / 2 + 4.5}" font-family="Pretendard Variable, sans-serif" font-size="13" font-weight="600" fill="#e2c27a">${id}</text>
        <text x="${x + 40}" y="${y + fh / 2 + 4.5}" font-family="Pretendard Variable, sans-serif" font-size="11.5" fill="#f4eee2">${esc(id === 'A1' ? '로비' : short)}</text>`;
    } else {
      const lw = 46 + short.length * 12.6 + (f.present ? 30 : 0), lx = x - 10 - lw;
      s += `<rect x="${lx}" y="${y + fh / 2 - 11}" width="${lw}" height="22" rx="3" fill="rgba(12,11,9,.78)" stroke="#8a7440" stroke-width=".6"/>
        <text x="${lx + 8}" y="${y + fh / 2 + 5}" font-family="Pretendard Variable, sans-serif" font-size="14" font-weight="600" fill="#e2c27a">${id}</text>
        <text x="${lx + 42}" y="${y + fh / 2 + 4.5}" font-family="Pretendard Variable, sans-serif" font-size="12.5" fill="#f4eee2">${esc(short)}${f.present ? ` <tspan fill="#a39a86" font-size="10.5">${f.present}명</tspan>` : ''}</text>`;
    }
    const t = f.tasks[0];
    if (t && y < GROUND - 330 && kind !== 'annex') {
      const line = `${esc(byId[id].name)} · ${esc(t.iv.ev.text)}`;
      s += `<g opacity=".95"><line x1="${x + w}" y1="${y + fh / 2}" x2="${x + w + 16}" y2="${y + fh / 2}" stroke="#c9a24b" stroke-width=".8"/><circle cx="${x + w + 18}" cy="${y + fh / 2}" r="2" fill="${t.iv.demo ? '#b6a6e0' : '#5fd39a'}"/>
        <text x="${x + w + 26}" y="${y + fh / 2 + 4}" font-size="12" fill="#efe7d6" font-family="Pretendard Variable, sans-serif">${line.length > 30 ? line.slice(0, 30) + '…' : line}</text></g>`;
    }
    return s + '</g>';
  };

  // 하늘, 해·달, 별, 원경
  out.push(`<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${s1}"/><stop offset=".42" stop-color="${s2}"/><stop offset=".72" stop-color="${s3}"/></linearGradient>
    <filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    <linearGradient id="gold" x1="0" x2="1"><stop offset="0" stop-color="#9c7a34"/><stop offset=".5" stop-color="#e8cd85"/><stop offset="1" stop-color="#9c7a34"/></linearGradient></defs>
    <rect width="900" height="1000" fill="url(#sky)"/>`);
  if (H.dark) out.push(`<g opacity="${(H.dark * H.clear).toFixed(2)}">${Array.from({ length: 60 }, (_, i) => `<circle class="twinkle" style="animation-delay:${(i * 0.53) % 4}s" cx="${(i * 137) % 900}" cy="${(i * 71) % 520}" r="${i % 5 ? 0.9 : 1.6}" fill="#fff" opacity=".8"/>`).join('')}</g>`);
  const spot = o => [(40 + o.f * 820).toFixed(1), (660 - Math.sin(o.alt * Math.PI / 180) * 590).toFixed(1)]; // 왼쪽에서 떠서 오른쪽으로 기운다
  const [sx, sy] = spot(H.sun), [mx, my] = spot(H.moon), low = H.glow;
  if (low * H.clear) out.push(`<radialGradient id="dusk" gradientUnits="userSpaceOnUse" cx="${sx}" cy="${Math.min(660, sy)}" r="520"><stop offset="0" stop-color="${mix(s3, '#fff0c8', .5)}" stop-opacity=".95"/><stop offset=".35" stop-color="${s3}" stop-opacity=".5"/><stop offset="1" stop-color="${s3}" stop-opacity="0"/></radialGradient><rect width="900" height="1000" fill="url(#dusk)" opacity="${(low * H.clear).toFixed(2)}"/>`);
  if (H.moon.alt > -3) out.push(`<path transform="translate(${mx} ${my}) rotate(${((H.moon.f - .5) * 70).toFixed(0)})" opacity="${((.3 + .7 * H.dark) * H.clear).toFixed(2)}" d="${moonPath(25, H.moon.phase)}" fill="#f6eed8"/>`);
  if (H.sun.alt > -3) out.push(`<circle cx="${sx}" cy="${sy}" r="${(28 + low * 12).toFixed(1)}" fill="${mix('#fff0b8', '#ff8a4a', low * .75)}" opacity="${(.15 + .82 * H.clear).toFixed(2)}"/>`);
  const tint = mix(mix('#ffffff', s3, .25 + low * .6), s1, H.dark * .8), light = mix(tint, mix('#ffffff', s2, low * .5), .6 * (1 - H.dark)); // 구름은 아래쪽부터 노을에 물든다
  out.push(`<g class="clouds" opacity="${night ? 0.35 : 0.75}">${[[120, 160], [520, 90], [780, 230]].slice(0, w && w.cloud < 15 ? 1 : 3).concat(...[low > .2 ? [[330, 300], [860, 400], [70, 430]] : []]).map(([x, y], i) => `<g ${drift(w, i)}><ellipse cx="${x}" cy="${y}" rx="${i > 2 ? 90 : 48}" ry="${i > 2 ? 6 : 12}" fill="${tint}"/><ellipse cx="${x + 22}" cy="${y - (i > 2 ? 4 : 8)}" rx="${i > 2 ? 50 : 26}" ry="${i > 2 ? 5 : 12}" fill="${light}"/></g>`).join('')}</g>`);
  out.push(skySvg(w, 900, 900, tint, light), fogSvg(w, [300, 420, 560], .8));
  const far = night ? '#121827' : mode === 'day' ? '#a8c2d4' : mix('#3a3450', s2, .35);
  out.push(`<path d="M0 ${GROUND} V700 h50 v-60 h40 v90 h40 v-140 h30 v140 h50 V${GROUND}z M600 ${GROUND} V640 h30 v-70 h40 v130 h40 v-40 h40 v90 h60 v-170 h40 v170 h50 V${GROUND}z" fill="${far}" opacity=".7"/>`);

  // 왕관 장식과 첨탑
  out.push(`<g><rect x="${TX - 6}" y="${top - 10}" width="${TW + 12}" height="10" fill="url(#gold)"/>
    ${[-88, 88].map(d => `<rect x="${TX + TW / 2 + d - 1.5}" y="${top - 46}" width="3" height="36" fill="#2a241d"/>`).join('')}
    ${logoSign(TX + TW / 2, top - 44, night)}
    <line x1="${TX + TW / 2}" y1="${top - 108}" x2="${TX + TW / 2}" y2="${top - 136}" stroke="#c9a24b" stroke-width="2"/>
    <circle class="beacon" cx="${TX + TW / 2}" cy="${top - 138}" r="3" fill="#ff6b5b"/>
    <path d="M${TX + TW / 2} ${top - 132} l20 5.5 l-20 5.5z" fill="#c9a24b" class="flag" style="animation-duration:${Math.max(.35, 16 / (w?.wind ?? 8)).toFixed(2)}s"/></g>`);
  { const f = sum.get('RF') || { present: 0, tasks: [] }, nm = gStage >= 5 ? '옥상정원' : gStage ? '정원 공사 중' : '옥상', lw = 46 + nm.length * 12.6 + (f.present ? 30 : 0), lx = TX - 10 - lw, y0 = top - 42; // 옥상: 누르면 정원으로
    if (byId.RF) out.push(`<g class="floor-hit" data-floor="RF" tabindex="0" role="link" aria-label="RF 옥상정원"><rect x="${TX}" y="${top - 46}" width="${TW}" height="46" fill="transparent"/>${roofSvg(TX, TW, top, gStage, gMonth, night)}
      <rect x="${lx}" y="${y0 + 8}" width="${lw}" height="22" rx="3" fill="rgba(12,11,9,.78)" stroke="#8a7440" stroke-width=".6"/><text x="${lx + 8}" y="${y0 + 24}" font-family="Pretendard Variable, sans-serif" font-size="14" font-weight="600" fill="#e2c27a">RF</text><text x="${lx + 42}" y="${y0 + 23.5}" font-family="Pretendard Variable, sans-serif" font-size="12.5" fill="#f4eee2">${nm}${f.present ? ` <tspan fill="#a39a86" font-size="10.5">${f.present}명</tspan>` : ''}</text></g>`); }

  for (const id of ABOVE) out.push(floorG(id, pos[id]));
  if (rising) out.push(craneSvg(TX, TW, top));
  // 별관과 구름다리
  out.push(`<rect x="${AX - 4}" y="${pos.A4[1] - 8}" width="${AW + 8}" height="8" fill="url(#gold)"/>
    <g transform="translate(${AX + AW / 2} ${pos.A4[1] - 8}) scale(.76)">${logoSign(0, 0, night, true)}</g>
    ${skyBridge(TX + TW, AX, pos.A3[1] + 6, night)}`);
  out.push(floorG('A4', pos.A4, 'annex'), floorG('A3', pos.A3, 'annex'), floorG('A2', pos.A2, 'annex'), floorG('A1', pos.A1, 'annex'));
  out.push(`<text x="${AX + AW * .68}" y="${GROUND + 17}" text-anchor="middle" font-family="Pretendard Variable, sans-serif" font-size="10" font-weight="700" fill="#cfe3d6">연구소 정문</text>`);
  // 해외 지사 지구본: 누르면 세계 지도로 간다
  const gx = 836, gy = 58; // 오른쪽 맨 위
// 해외 지사 지구본: 연구소 위 하늘에 떠 있는 그림의 일부다 (화면을 밀면 건물과 함께 움직인다). 누르면 세계 지도로 간다
  { const gx = 806, gy = 84, R = 62, land = 'M-70 -22 q16 -12 30 -3 t20 9 q-7 14 -23 12 t-27 -18z M-28 8 q18 -5 27 7 q-2 18 -16 25 q-13 -9 -11 -32z M22 -26 q16 -8 30 0 t14 14 q-10 10 -24 6 t-20 -20z M30 12 q14 -2 20 10 q-4 14 -16 16 q-8 -10 -4 -26z';
    out.push(`<a href="#/world" class="globe-link" aria-label="해외 지사 ${floors.floors.filter(f => f.branch).length}곳, 지구본 열기"><g transform="translate(${gx} ${gy})">
      <defs><radialGradient id="gfo" cx="35%" cy="30%"><stop offset="0" stop-color="#3f8fc4"/><stop offset="1" stop-color="#0f2f4f"/></radialGradient><clipPath id="gfc"><circle r="${R - 3}"/></clipPath></defs>
      <circle r="${R}" fill="none" stroke="#e2c27a" stroke-width="3"><animate attributeName="r" values="${R - 2};${R + 26}" dur="2.4s" repeatCount="indefinite"/><animate attributeName="opacity" values=".9;0" dur="2.4s" repeatCount="indefinite"/></circle>
      <circle r="${R}" fill="url(#gfo)" stroke="#e2c27a" stroke-width="3.5"/>
      <g clip-path="url(#gfc)"><g fill="#4f9a6c" transform="scale(1.32)"><g><path d="${land}"/><path d="${land}" transform="translate(162 0)"/><animateTransform attributeName="transform" type="translate" from="0 0" to="-162 0" dur="18s" repeatCount="indefinite"/></g></g></g>
      <ellipse rx="${R}" ry="${R * .34}" fill="none" stroke="rgba(255,255,255,.28)"/><ellipse rx="${R * .4}" ry="${R}" fill="none" stroke="rgba(255,255,255,.28)"/><line x1="${-R}" x2="${R}" stroke="rgba(255,255,255,.28)"/>
      ${[[-26, -24], [6, -32], [26, -8], [38, 14], [-40, 6], [-8, 22]].map(([x, y], i) => `<circle class="beacon" style="animation-delay:${i * .4}s" cx="${x}" cy="${y}" r="4" fill="#ffd27a"/>`).join('')}
      <ellipse cx="-20" cy="-28" rx="22" ry="12" fill="rgba(255,255,255,.18)"/>
      <rect x="-74" y="${R + 12}" width="148" height="30" rx="15" fill="#e2c27a"/><text y="${R + 33}" text-anchor="middle" font-family="Pretendard Variable, sans-serif" font-size="18" font-weight="700" fill="#17140f">해외 지사 ${floors.floors.filter(f => f.branch).length}곳</text>
      <text y="${R + 62}" text-anchor="middle" font-family="Pretendard Variable, sans-serif" font-size="15" font-weight="600" fill="#fff" stroke="rgba(0,0,0,.55)" stroke-width="3" paint-order="stroke">눌러서 세계로</text></g></a>`); }
  out.push(`<text x="${AX + AW + 12}" y="${pos.A2[1] + 32}" font-family="Pretendard Variable, sans-serif" font-size="0"></text>`);
  // 지면
  out.push(`<rect x="0" y="${GROUND}" width="900" height="4" fill="#7b6a4f"/><rect x="0" y="${GROUND + 4}" width="900" height="120" fill="#16130f"/>
    <rect x="0" y="${GROUND - 6}" width="900" height="6" fill="#3a332a"/>`);
  out.push(floorG('B1', pos.B1));
  for (const x of [120, 600, 860]) out.push(`<g><line x1="${x}" y1="${GROUND - 6}" x2="${x}" y2="${GROUND - 66}" stroke="#2b251d" stroke-width="3"/><circle cx="${x}" cy="${GROUND - 68}" r="5" fill="${night || mode === 'dusk' ? '#ffd98a' : '#d8cdb5'}" ${night ? 'filter="url(#glow)"' : ''}/></g>`);
  for (const x of [TX + 36, TX + TW - 36]) out.push(`<rect x="${x - 10}" y="${GROUND - 18}" width="20" height="12" fill="#3a2f24"/><circle cx="${x}" cy="${GROUND - 24}" r="10" fill="#3e6b4a"/>`);

  el.innerHTML = `<svg viewBox="0 0 900 950" role="img" aria-label="AURUM 빌딩 측면도">${out.join('')}${fogSvg(w, [640, 760, 850], .5)}
    </svg>`;
  const nk = nowKst(), off = T - nk.getHours() * 60 - nk.getMinutes(); // 장면 보기에서는 세 도시 시계를 함께 옮긴다
  const ny = marketState('America/New_York', 570, 960, off), pa = marketState('Europe/Paris', 540, 1050, off);
  document.getElementById('clocks').innerHTML = `<div><b>${ny.t}</b><span>뉴욕 · ${ny.st}</span></div><div><b>${pa.t}</b><span>파리 · ${pa.st}</span></div>`;
  el.querySelectorAll('.floor-hit').forEach(g => {
    const id = g.dataset.floor, f = sum.get(id), fl = byId[id];
    const about = `<b>${id} ${esc(fl.name)}</b><br><span class="muted small">${esc(fl.desc)}</span><br>현재 ${f.present}명${f.tasks.length ? ` · 진행 ${f.tasks.length}건<br>${esc(f.tasks[0].iv.ev.text)}${f.tasks[0].iv.demo ? ' <span class="tag demo">시뮬레이션</span>' : ''}` : ''}`;
    g.onclick = e => { if (!touch()) { location.hash = `#/floor/${id}`; return; } tip(null); popover(`${about}<a class="btn on pc-go bld-go" href="#/floor/${id}">이 층으로 이동하기</a>`, e.clientX, e.clientY); };
    g.onkeydown = e => { if (e.key === 'Enter') location.hash = `#/floor/${id}`; };
    g.onmousemove = e => touch() || tip(about, e.clientX, e.clientY);
    g.onmouseleave = () => tip(null);
    g.onmouseenter = () => document.querySelector(`.dir-row[data-floor="${id}"]`)?.classList.add('hl');
    g.addEventListener('mouseleave', () => document.querySelector(`.dir-row[data-floor="${id}"]`)?.classList.remove('hl'));
  });
}

// 본관과 연구소 별관을 잇는 유리 구름다리: 금색 트러스, 아치 지붕, 밤에는 불이 켜진다
function skyBridge(x0, x1, y, night) {
  const w = x1 - x0, h = 34, glass = night ? '#f2cf86' : '#bcd6e6';
  return `<g class="bridge"><path d="M${x0} ${y + 6} Q${x0 + w / 2} ${y - 10} ${x1} ${y + 6} V${y + h} H${x0}z" fill="${glass}" opacity="${night ? .85 : .7}"/>
    <path d="M${x0} ${y + 6} Q${x0 + w / 2} ${y - 10} ${x1} ${y + 6}" fill="none" stroke="#c9a24b" stroke-width="2"/>
    <rect x="${x0}" y="${y + h - 4}" width="${w}" height="5" fill="#3a3128"/><rect x="${x0}" y="${y + h + 1}" width="${w}" height="2" fill="#c9a24b"/>
    ${Array.from({ length: 5 }, (_, i) => { const xx = x0 + (i + 1) * w / 6; return `<line x1="${xx}" y1="${y + 3 - Math.sin((i + 1) / 6 * Math.PI) * 8}" x2="${xx}" y2="${y + h - 4}" stroke="#c9a24b" stroke-width=".9"/>`; }).join('')}
    ${Array.from({ length: 6 }, (_, i) => `<line x1="${x0 + i * w / 6}" y1="${y + h - 4}" x2="${x0 + (i + 1) * w / 6}" y2="${y + 10}" stroke="rgba(201,162,75,.55)" stroke-width=".6"/>`).join('')}
    <text x="${x0 + w / 2}" y="${y - 12}" text-anchor="middle" font-family="Pretendard Variable, sans-serif" font-size="7.5" letter-spacing="2.2" fill="#e2c27a">SKY BRIDGE</text></g>`;
}

// AURUM 로고: 가는 금선 이중 원 안의 세리프 A 모노그램과 넓은 자간의 세리프 워드마크. 옥상 간판은 밤에 은은하게 빛난다
const MARK = c => `<circle cx="20" cy="20" r="18.2" fill="none" stroke="${c}" stroke-width=".7"/><circle cx="20" cy="20" r="16.4" fill="none" stroke="${c}" stroke-width=".35" opacity=".7"/>
  <path d="M20 8.2 L11.6 30.4 M20 8.2 L28.4 30.4" stroke="${c}" stroke-width="1.15" fill="none" stroke-linecap="square"/><path d="M14.3 23.2 H25.7" stroke="${c}" stroke-width=".6"/>
  <path d="M9.4 30.4 H13.8 M26.2 30.4 H30.6" stroke="${c}" stroke-width=".6"/><path d="M20 4.6 l1 1.4 l-1 1.4 l-1 -1.4z" fill="${c}"/>`;
export function logoTile(x, y, k = 1, c = '#d6b86f') { return `<g transform="translate(${x} ${y}) scale(${k})">${MARK(c)}</g>`; }
function logoSign(cx, base, night, lab = false) { // lab: 연구소 간판. 같은 로고에 '연구소'를 크게 단다
  const w = 236, h = 50, x = cx - w / 2, y = base - h - 12, gold = night ? '#f0d79a' : '#d6b86f';
  return `<g class="logo-sign">${[x + 30, x + w - 30].map(px => `<rect x="${px - 1.5}" y="${y + h}" width="3" height="12" fill="#2a241d"/>`).join('')}
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="1" fill="#0d0b09" stroke="${gold}" stroke-width=".8" ${night ? 'filter="url(#glow)"' : ''}/>
    <rect x="${x + 3.5}" y="${y + 3.5}" width="${w - 7}" height="${h - 7}" fill="none" stroke="${gold}" stroke-width=".35" opacity=".6"/>
    ${logoTile(x + 12, y + 6, 0.95, gold)}
    <text x="${x + 146}" y="${y + (lab ? 20 : 29)}" text-anchor="middle" font-family="Cormorant Garamond, serif" font-size="${lab ? 17 : 25}" font-weight="500" letter-spacing="${lab ? 7 : 9}" fill="${gold}">AURUM</text>
    ${lab ? '' : `<path d="M${x + 76} ${y + 36} H${x + 120} M${x + 172} ${y + 36} H${x + 216}" stroke="${gold}" stroke-width=".4" opacity=".7"/>`}
    <text x="${x + 146}" y="${y + 39}" text-anchor="middle" font-family="Pretendard Variable, sans-serif" font-size="5.6" letter-spacing="2.6" fill="#a39a86">${lab ? '' : 'EST. MMXXVI'}</text>${lab ? `<text x="${x + 148}" y="${y + 42.5}" text-anchor="middle" font-family="Pretendard Variable, sans-serif" font-size="21" font-weight="700" letter-spacing="9" fill="#fff">연구소</text>` : ''}</g>`;
}

function renderDir(el, floors, sum, at) { // at: 0 본부, 1 연구소, 2 해외
  const order = [['RF', '13F', 'PH', '12F', '11F', '10F', '9F', '8F', '7F', '6F', '5F', 'F', '3F', '2F', '1F', 'B1'], ['A4', 'A3', 'A2', 'A1'], floors.floors.filter(f => f.branch).map(f => f.id)][at];
  const by = Object.fromEntries(floors.floors.map(f => [f.id, f]));
  el.innerHTML = order.filter(id => by[id]).map(id => {
    const f = sum.get(id), fl = by[id];
    return `<div class="dir-row" data-floor="${id}" role="link" tabindex="0"><span class="fl">${id}</span><span>${esc(fl.name)}</span>
      <span class="cnt">${f.present}명${f.tasks.length ? ` · <b>${f.tasks.length}건</b>` : ''}</span></div>`;
  }).join('');
  el.querySelectorAll('.dir-row').forEach(r => {
    const go = () => location.hash = `#/floor/${r.dataset.floor}`;
    r.onclick = go; r.onkeydown = e => e.key === 'Enter' && go();
    r.onmouseenter = () => document.querySelector(`.floor-hit[data-floor="${r.dataset.floor}"]`)?.classList.add('hl');
    r.onmouseleave = () => document.querySelector(`.floor-hit[data-floor="${r.dataset.floor}"]`)?.classList.remove('hl');
  });
}

function renderHeadline(el, sm, S) {
  const hl = sm.headline;
  const li = x => `<li><a href="#/stock/${x.ticker}">${esc(x.name)}</a><span class="num">${prob(x.p_up)}</span></li>`;
  el.innerHTML = `<div class="eyebrow">오늘의 헤드라인 · ${esc(sm.date)} (${esc(sm.weekday)})</div>
    ${hl ? `<a class="ttl" href="#/report/${hl.id}">${esc(hl.title)}</a><div class="small muted" style="margin:-8px 0 14px">${esc(hl.kind_name)} · ${kstTime(hl.published_at)} 발행 · ${esc(S.get(hl.author)?.title || '')}</div>` : '<p class="muted">오늘 발행된 리포트 없음</p>'}
    
    <div class="mini-rank"><div><div class="eyebrow" style="color:var(--up)">12개월 후 오를 확률이 높은 종목</div><ol>${sm.top.map(li).join('')}</ol></div>
    <div><div class="eyebrow" style="color:var(--down)">12개월 후 오를 확률이 낮은 종목</div><ol>${sm.bottom.map(li).join('')}</ol></div></div>
    <hr class="rule" style="margin:18px 0 12px"><div class="eyebrow">새로 나온 리포트</div>
    ${sm.notes.length ? `<ul class="nl">${sm.notes.map(r => `<li><a href="#/report/${r.id}">${esc(r.title)}</a></li>`).join('')}</ul>` : '<p class="small muted" style="margin:8px 0 0">아직 없습니다. 다음 실행 때 발행됩니다.</p>'}`;
}

function renderNews(el, evs, T, S, W) {
  const past = evs.filter(e => mins(e.t) <= T && ['approve', 'reject', 'praise', 'reprimand', 'promotion', 'demotion', 'forecast_publish', 'report_publish', 'client_request', 'meeting', 'alert'].includes(e.type))
    .sort((a, b) => b.t.localeCompare(a.t)).slice(0, 12);
  if (!past.length) { el.innerHTML = '<li>오늘은 아직 소식이 없습니다.</li>'; return; }
  el.innerHTML = past.map(e => {
    const a = S.get(e.actor), fl = W.seatOf(e.actor)?.floor;
    return `<li data-f="${fl}" data-a="${e.actor}"><span class="tm">${kstTime(e.t)}</span>${esc(a?.title || '')} · ${esc(e.text)}${e.demo ? ' <span class="tag demo">시뮬레이션</span>' : ''}</li>`;
  }).join('');
  el.querySelectorAll('li[data-f]').forEach(li => li.onclick = () => location.hash = `#/floor/${li.dataset.f}?hl=${li.dataset.a}`);
}
