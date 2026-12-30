import { api, esc, h, nowKst, todayKst, kstTime, tip, staff, loadErr } from './util.js';
import { world, timeline, floorSummary, commuters, mins, hm, hash } from './sim.js';
import { drawChar } from './chars.js';

const ABOVE = ['PH', '11F', '10F', '9F', '8F', '7F', '6F', '5F', '4F', '3F', '2F', '1F'];
const GROUND = 880, TX = 200, TW = 360, AX = 650, AW = 190;
const FH = id => id === 'PH' ? 64 : id === '1F' ? 70 : 52;

function sky(hour) {
  if (hour < 5 || hour >= 20) return ['#070b18', '#18213a', 'night'];
  if (hour < 7) return ['#272c4a', '#e3a27c', 'dawn'];
  if (hour < 17) return ['#5f97c8', '#cfe2ee', 'day'];
  return ['#2f2b4e', '#e7895a', 'dusk'];
}

function marketState(tz, open, close, off = 0) {
  const d = new Date(new Date(Date.now() + off * 60000).toLocaleString('en-US', { timeZone: tz }));
  const m = d.getHours() * 60 + d.getMinutes(), wd = d.getDay();
  // shortcut: 브라우저에서는 주말만 휴장으로 본다. 공휴일 휴장은 운영 화면(status.json)이 정확하다.
  const st = wd === 0 || wd === 6 ? '휴장' : m < open ? '개장 전' : m < close ? '장중' : '마감';
  return { t: `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`, st };
}

export async function viewBuilding(main) {
  let floors, roster, summary, days;
  try { [floors, roster, summary, days] = await Promise.all([api('org/floors.json'), api('org/roster.json'), api('summary.json'), api('events/index.json')]); }
  catch (e) { return loadErr(main, e.message); }
  const W = world(roster, floors), S = await staff();
  const today = todayKst(), day = days.includes(today) ? today : null;
  const evf = day ? await api(`events/${day}.json`) : { real: [], demo: [] };
  const TL = timeline(W, [...evf.real, ...evf.demo].sort((a, b) => a.t.localeCompare(b.t)), day || today);

  main.innerHTML = h`
    <div class="eyebrow">AURUM TOWER · 서울</div>
    <h1 class="title">최고의 인재가, 최고의 기준으로</h1>
    <p class="lede">PROBATUM AURUM, 시험을 거친 금만 남는다. 층을 누르면 그 층으로 들어갑니다. 거리에는 지금 출근하거나 퇴근하는 직원만 보입니다. 결재·회의 장면은 <span class="tag demo">시연</span> 시나리오로 보입니다.</p>
    <div class="bld-wrap">
      <div><div class="bld-stage"><div id="stage"></div><canvas id="street" aria-hidden="true"></canvas></div>
        <div class="scene-bar"><span class="num" id="bt"></span><div class="chips" id="bs"><button data-t="" class="on">실시간</button><button data-t="350">출근길</button><button data-t="640">한낮</button><button data-t="1112">퇴근길</button><button data-t="1312">야간조 교대</button></div><span class="small faint" id="bw"></span></div><div class="news"><span class="lab">사내 소식</span><ul id="news"></ul></div></div>
      <div class="side-col">
        <div class="directory" id="dir"></div>
        <div class="panel headline" id="headline"></div>
      </div>
    </div>`;

  const S_ = { svg: main.querySelector('#stage') };
  renderHeadline(main.querySelector('#headline'), summary, S);
  // 시각: 실시간이거나, 장면 단추를 누르면 그 시각부터 6배속
  let shift = null, last = 0;
  const now = () => { const n = nowKst(); return shift ? Math.min(1439, shift.t + (performance.now() - shift.p) / 10000) : n.getHours() * 60 + n.getMinutes() + n.getSeconds() / 60; };
  const draw = () => {
    const T = now(), sum = floorSummary(W, TL, T); last = T;
    renderTower(S_.svg, floors, sum, Math.floor(T / 60), roster, T);
    renderDir(main.querySelector('#dir'), floors, sum);
    renderNews(main.querySelector('#news'), [...evf.real, ...evf.demo], T, S, W);
  };
  const cv = main.querySelector('#street'), c = cv.getContext('2d');
  main.querySelectorAll('#bs button').forEach(b => b.onclick = () => {
    shift = b.dataset.t ? { t: +b.dataset.t, p: performance.now() } : null;
    main.querySelectorAll('#bs button').forEach(x => x.classList.toggle('on', x === b)); draw();
  });
  function street() { // 정문 앞 보도: 왼쪽·오른쪽 길 끝과 정문 사이를 걷는다
    if (!document.body.contains(cv)) return;
    const T = now(); if (Math.abs(T - last) > (shift ? 0.4 : 0.25)) draw();
    const w = S_.svg.clientWidth, k = w / 900, dpr = window.devicePixelRatio || 1;
    if (cv.width !== Math.round(w * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(950 * k * dpr); cv.style.width = w + 'px'; cv.style.height = 950 * k + 'px'; }
    c.setTransform(k * dpr, 0, 0, k * dpr, 0, 0); c.clearRect(0, 0, 900, 950);
    const l = commuters(W, TL, T), door = TX + TW / 2;
    for (const p of l) {
      const h = hash(p.id), left = h % 2, far = left ? -20 : 920, x = far + (door - far) * p.f, y = GROUND - 1 + h % 9, toRight = (p.dir === 'in') === !!left;
      c.save(); c.translate(x, y); c.scale(0.95, 0.95); c.globalAlpha = Math.min(1, (1 - p.f) * 12);
      drawChar(c, W.staff.get(p.id).look, { dir: 'side', flip: !toRight, walk: T * 60 * (shift ? 0.9 : 5) + h % 10, mood: 'smile' }); c.restore();
    }
    main.querySelector('#bt').textContent = hm(T);
    main.querySelector('#bw').textContent = l.length ? `지금 ${l.filter(p => p.dir === 'in').length}명 출근, ${l.filter(p => p.dir === 'out').length}명 퇴근 중` : '지금 거리를 오가는 직원은 없습니다';
    requestAnimationFrame(street);
  }
  draw(); requestAnimationFrame(street);
}

function renderTower(el, floors, sum, hour, roster, T) {
  const [s1, s2, mode] = sky(hour), night = mode === 'night';
  const byId = Object.fromEntries(floors.floors.map(f => [f.id, f]));
  let y = GROUND, out = [];
  const pos = {};
  for (const id of [...ABOVE].reverse()) { const fh = FH(id); y -= fh; pos[id] = [TX, y, TW, fh]; }
  pos.B1 = [TX, GROUND + 4, TW, 50];
  pos.A1 = [AX, GROUND - 70, AW, 70]; pos.A2 = [AX, GROUND - 70 - 54, AW, 54];
  const top = pos.PH[1];

  const win = (x, y, w, hh, lit, act, i, n) => {
    const glass = lit ? (act ? '#ffe3a1' : '#f2cf86') : night ? '#1b2438' : mode === 'day' ? '#9dbcd2' : '#6d6f86';
    let s = `<rect x="${x}" y="${y}" width="${w}" height="${hh}" rx="2.5" fill="${glass}" ${lit && act ? 'filter="url(#glow)"' : ''}/>`;
    if (!lit && !night) s += `<path d="M${x + 4} ${y + hh - 3} L${x + w * 0.6} ${y + 3}" stroke="rgba(255,255,255,.35)" stroke-width="3"/>`;
    if (lit) { // 창 안의 작은 실루엣
      const k = Math.min(3, Math.ceil(n / 7) + (i % 2));
      for (let j = 0; j < k && i * 3 + j < n * 1.2; j++) {
        const px = x + 7 + j * (w - 10) / Math.max(1, k), py = y + hh - 4;
        s += `<g class="ppl" style="animation-delay:${(i * 3 + j) * 0.37 % 3}s"><rect x="${px - 3.4}" y="${py - 8}" width="6.8" height="8" rx="2.8" fill="#3b2f25" opacity=".8"/><circle cx="${px}" cy="${py - 11}" r="4" fill="#3b2f25" opacity=".85"/></g>`;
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
    if (id === '1F') {
      s += `<rect x="${x + 14}" y="${y + 12}" width="${w - 28}" height="${fh - 16}" fill="${lit ? '#f0d08e' : night ? '#1b2438' : '#9dbcd2'}" opacity=".9"/>
        ${[0, 1, 2, 3, 4, 5].map(i => `<line x1="${x + 14 + i * (w - 28) / 6}" y1="${y + 12}" x2="${x + 14 + i * (w - 28) / 6}" y2="${y + fh - 4}" stroke="#2b251d" stroke-width="2"/>`).join('')}
        <path d="M${x + w / 2 - 46} ${y + 10} h92 l10 -8 h-112z" fill="#c9a24b"/>
        <text x="${x + w / 2}" y="${y + 7}" text-anchor="middle" font-family="Jost" font-size="7" letter-spacing="3" fill="#17140f">AURUM</text>
        <g transform="translate(${x + w / 2} ${y + fh - 4})"><rect x="-18" y="-34" width="36" height="34" fill="#2b251d"/><rect x="-15" y="-31" width="30" height="31" fill="${lit ? '#ffe7b0' : '#3c4a5c'}" opacity=".85"/>
        <line x1="0" y1="-31" x2="0" y2="0" stroke="#c9a24b" stroke-width="1.5" class="door-spin"/><circle cx="0" cy="-36" r="2" fill="#c9a24b"/></g>`;
    } else if (id === 'B1') {
      for (let i = 0; i < 9; i++) s += `<rect x="${x + 18 + i * 37}" y="${y + 10}" width="24" height="32" fill="#14181e" stroke="#2d3440"/>` +
        [0, 1, 2].map(j => `<circle class="led" style="animation-delay:${(i * 3 + j) * 0.23}s" cx="${x + 24 + i * 37 + j * 6}" cy="${y + 18 + (i + j) % 3 * 8}" r="1.4" fill="${(i + j) % 4 ? '#5fd39a' : '#e9b85a'}"/>`).join('');
    } else {
      for (let i = 0; i < wn; i++) s += win(x + 14 + i * (ww + gap), y + 9, ww, fh - 18, lit, act, i, f.present);
      if (id === 'PH') s += `<line x1="${x}" y1="${y + 2}" x2="${x + w}" y2="${y + 2}" stroke="#c9a24b" stroke-width="2"/>`;
    }
    s += `<text x="${kind === 'annex' ? x + w + 10 : x - 12}" y="${y + fh / 2 + 5}" text-anchor="${kind === 'annex' ? 'start' : 'end'}" font-family="Jost" font-size="15" font-weight="500" fill="#e2c27a">${id}</text>`;
    const t = f.tasks[0];
    if (t && y < GROUND - 140 && kind !== 'annex') {
      const line = `${esc(byId[id].name)} · ${esc(t.iv.ev.text)}`;
      s += `<g opacity=".95"><line x1="${x + w}" y1="${y + fh / 2}" x2="${x + w + 16}" y2="${y + fh / 2}" stroke="#c9a24b" stroke-width=".8"/><circle cx="${x + w + 18}" cy="${y + fh / 2}" r="2" fill="${t.iv.demo ? '#b6a6e0' : '#5fd39a'}"/>
        <text x="${x + w + 26}" y="${y + fh / 2 + 4}" font-size="12" fill="#efe7d6" font-family="Noto Serif KR">${line.length > 30 ? line.slice(0, 30) + '…' : line}</text></g>`;
    }
    return s + '</g>';
  };

  // 하늘, 해·달, 별, 원경
  out.push(`<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${s1}"/><stop offset="1" stop-color="${s2}"/></linearGradient>
    <filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    <linearGradient id="gold" x1="0" x2="1"><stop offset="0" stop-color="#9c7a34"/><stop offset=".5" stop-color="#e8cd85"/><stop offset="1" stop-color="#9c7a34"/></linearGradient></defs>
    <rect width="900" height="1000" fill="url(#sky)"/>`);
  if (night) for (let i = 0; i < 60; i++) out.push(`<circle class="twinkle" style="animation-delay:${(i * 0.53) % 4}s" cx="${(i * 137) % 900}" cy="${(i * 71) % 520}" r="${i % 5 ? 0.9 : 1.6}" fill="#fff" opacity=".8"/>`);
  const frac = Math.max(0, Math.min(1, (hour - 6) / 13));
  if (night || mode === 'dawn') out.push(`<circle cx="760" cy="110" r="26" fill="#f4ecd6"/><circle cx="772" cy="102" r="24" fill="${s1}"/>`);
  else out.push(`<circle cx="${100 + frac * 700}" cy="${260 - Math.sin(frac * Math.PI) * 190}" r="30" fill="#ffe3a0" opacity=".95"/>`);
  out.push(`<g class="clouds" opacity="${night ? 0.12 : 0.7}">${[[120, 160], [520, 90], [780, 230]].map(([x, y], i) => `<g style="animation-duration:${80 + i * 30}s"><ellipse cx="${x}" cy="${y}" rx="48" ry="12" fill="#fff"/><ellipse cx="${x + 22}" cy="${y - 8}" rx="26" ry="12" fill="#fff"/></g>`).join('')}</g>`);
  const far = night ? '#121827' : mode === 'day' ? '#a8c2d4' : '#4d4560';
  out.push(`<path d="M0 ${GROUND} V700 h50 v-60 h40 v90 h40 v-140 h30 v140 h50 V${GROUND}z M600 ${GROUND} V640 h30 v-70 h40 v130 h40 v-40 h40 v90 h60 v-170 h40 v170 h50 V${GROUND}z" fill="${far}" opacity=".7"/>`);

  // 왕관 장식과 첨탑
  out.push(`<g><rect x="${TX - 6}" y="${top - 10}" width="${TW + 12}" height="10" fill="url(#gold)"/>
    <path d="M${TX + 40} ${top - 10} L${TX + TW / 2} ${top - 64} L${TX + TW - 40} ${top - 10}z" fill="#1e1b17" stroke="#c9a24b" stroke-width="1.5"/>
    <circle cx="${TX + TW / 2}" cy="${top - 36}" r="9" fill="none" stroke="#c9a24b" stroke-width="1.5"/><text x="${TX + TW / 2}" y="${top - 32}" text-anchor="middle" font-family="Jost" font-size="10" fill="#e2c27a">A</text>
    <line x1="${TX + TW / 2}" y1="${top - 64}" x2="${TX + TW / 2}" y2="${top - 110}" stroke="#c9a24b" stroke-width="2"/>
    <circle class="beacon" cx="${TX + TW / 2}" cy="${top - 112}" r="3" fill="#ff6b5b"/>
    <path d="M${TX + TW / 2} ${top - 104} l22 6 l-22 6z" fill="#c9a24b" class="flag"/>
    ${[TX + 14, TX + 34, TX + TW - 34, TX + TW - 14].map(x => `<rect x="${x - 4}" y="${top - 18}" width="8" height="8" fill="#5b4632"/><circle cx="${x}" cy="${top - 24}" r="9" fill="#3e6b4a"/><circle cx="${x - 3}" cy="${top - 27}" r="4" fill="#5d8f63"/>`).join('')}</g>`);

  for (const id of ABOVE) out.push(floorG(id, pos[id]));
  // 별관과 구름다리
  out.push(`<rect x="${AX - 4}" y="${pos.A2[1] - 8}" width="${AW + 8}" height="8" fill="url(#gold)"/>
    <text x="${AX + AW / 2}" y="${pos.A2[1] - 14}" text-anchor="middle" font-family="Jost" font-size="10" letter-spacing="3" fill="#e2c27a">RESEARCH ANNEX</text>
    <g><rect x="${TX + TW}" y="${pos.A2[1] + 10}" width="${AX - TX - TW}" height="30" fill="${night ? '#24314a' : '#a9c6d8'}" opacity=".75" stroke="#c9a24b"/>
    ${[1, 2, 3].map(i => `<line x1="${TX + TW + i * (AX - TX - TW) / 4}" y1="${pos.A2[1] + 10}" x2="${TX + TW + i * (AX - TX - TW) / 4}" y2="${pos.A2[1] + 40}" stroke="#c9a24b" stroke-width=".8"/>`).join('')}</g>`);
  out.push(floorG('A2', pos.A2, 'annex'), floorG('A1', pos.A1, 'annex'));
  out.push(`<text x="${AX + AW + 12}" y="${pos.A2[1] + 32}" font-family="Jost" font-size="0"></text>`);
  // 지면
  out.push(`<rect x="0" y="${GROUND}" width="900" height="4" fill="#7b6a4f"/><rect x="0" y="${GROUND + 4}" width="900" height="120" fill="#16130f"/>
    <rect x="0" y="${GROUND - 6}" width="900" height="6" fill="#3a332a"/>`);
  out.push(floorG('B1', pos.B1));
  for (const x of [120, 600, 860]) out.push(`<g><line x1="${x}" y1="${GROUND - 6}" x2="${x}" y2="${GROUND - 66}" stroke="#2b251d" stroke-width="3"/><circle cx="${x}" cy="${GROUND - 68}" r="5" fill="${night || mode === 'dusk' ? '#ffd98a' : '#d8cdb5'}" ${night ? 'filter="url(#glow)"' : ''}/></g>`);
  for (const x of [TX + 36, TX + TW - 36]) out.push(`<rect x="${x - 10}" y="${GROUND - 18}" width="20" height="12" fill="#3a2f24"/><circle cx="${x}" cy="${GROUND - 24}" r="10" fill="#3e6b4a"/>`);

  el.innerHTML = `<svg viewBox="0 0 900 950" role="img" aria-label="AURUM 빌딩 측면도">${out.join('')}
    </svg><div class="bld-clocks" id="clocks"></div>`;
  const nk = nowKst(), off = T - nk.getHours() * 60 - nk.getMinutes(); // 장면 보기에서는 세 도시 시계를 함께 옮긴다
  const ny = marketState('America/New_York', 570, 960, off), pa = marketState('Europe/Paris', 540, 1050, off);
  el.querySelector('#clocks').innerHTML = `<div><b>${hm(T)}</b><span>서울 KST</span></div><div><b>${ny.t}</b><span>뉴욕 · ${ny.st}</span></div><div><b>${pa.t}</b><span>파리 · ${pa.st}</span></div>`;
  el.querySelectorAll('.floor-hit').forEach(g => {
    const id = g.dataset.floor, f = sum.get(id), fl = byId[id];
    g.onclick = () => location.hash = `#/floor/${id}`;
    g.onkeydown = e => { if (e.key === 'Enter') location.hash = `#/floor/${id}`; };
    g.onmousemove = e => tip(`<b>${id} ${esc(fl.name)}</b><br><span class="muted small">${esc(fl.desc)}</span><br>현재 ${f.present}명${f.tasks.length ? ` · 진행 ${f.tasks.length}건<br>${esc(f.tasks[0].iv.ev.text)}${f.tasks[0].iv.demo ? ' <span class="tag demo">시연</span>' : ''}` : ''}`, e.clientX, e.clientY);
    g.onmouseleave = () => tip(null);
    g.onmouseenter = () => document.querySelector(`.dir-row[data-floor="${id}"]`)?.classList.add('hl');
    g.addEventListener('mouseleave', () => document.querySelector(`.dir-row[data-floor="${id}"]`)?.classList.remove('hl'));
  });
}

function renderDir(el, floors, sum) {
  const order = ['PH', '11F', '10F', '9F', '8F', '7F', '6F', '5F', '4F', '3F', '2F', '1F', 'B1', 'A2', 'A1'];
  const by = Object.fromEntries(floors.floors.map(f => [f.id, f]));
  el.innerHTML = `<h3>FLOOR DIRECTORY<small>층 안내</small></h3>` + order.map(id => {
    const f = sum.get(id), fl = by[id];
    return `<div class="dir-row" data-floor="${id}" role="link" tabindex="0"><span class="fl">${id.replace('A2', '별관 A2').replace('A1', '별관 A1')}</span><span>${esc(fl.name)}</span>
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
  const li = x => `<li><a href="#/stock/${x.ticker}">${esc(x.name)}</a><span class="num">${x.p_up}%</span></li>`;
  el.innerHTML = `<div class="eyebrow">오늘의 헤드라인 · ${esc(sm.date)} (${esc(sm.weekday)})</div>
    ${hl ? `<a class="ttl" href="#/report/${hl.id}">${esc(hl.title)}</a><div class="small muted" style="margin:-8px 0 14px">${esc(hl.kind_name)} · ${kstTime(hl.published_at)} 발행 · ${esc(S.get(hl.author)?.title || '')}</div>` : '<p class="muted">오늘 발행된 리포트 없음</p>'}
    <p class="small faint" style="margin:0 0 14px">${esc(sm.daily_note)}</p>
    <div class="mini-rank"><div><div class="eyebrow" style="color:var(--up)">12개월 상승 확률 상위</div><ol>${sm.top.map(li).join('')}</ol></div>
    <div><div class="eyebrow" style="color:var(--down)">12개월 상승 확률 하위</div><ol>${sm.bottom.map(li).join('')}</ol></div></div>
    <hr class="rule" style="margin:18px 0 12px"><div class="eyebrow">새로 나온 리포트</div>
    ${sm.notes.length ? `<ul class="nl">${sm.notes.map(r => `<li><a href="#/report/${r.id}">${esc(r.title)}</a></li>`).join('')}</ul>` : '<p class="small muted" style="margin:8px 0 0">아직 없습니다. 다음 실행 때 발행됩니다.</p>'}`;
}

function renderNews(el, evs, T, S, W) {
  const past = evs.filter(e => mins(e.t) <= T && ['approve', 'reject', 'praise', 'reprimand', 'promotion', 'demotion', 'forecast_publish', 'report_publish', 'client_request', 'meeting', 'alert'].includes(e.type))
    .sort((a, b) => b.t.localeCompare(a.t)).slice(0, 12);
  if (!past.length) { el.innerHTML = '<li>오늘은 아직 소식이 없습니다.</li>'; return; }
  el.innerHTML = past.map(e => {
    const a = S.get(e.actor), fl = W.seatOf(e.actor)?.floor;
    return `<li data-f="${fl}" data-a="${e.actor}"><span class="tm">${kstTime(e.t)}</span>${esc(a?.title || '')} · ${esc(e.text)}${e.demo ? ' <span class="tag demo">시연</span>' : ''}</li>`;
  }).join('');
  el.querySelectorAll('li[data-f]').forEach(li => li.onclick = () => location.hash = `#/floor/${li.dataset.f}?hl=${li.dataset.a}`);
}
