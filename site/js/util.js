import { portrait } from './chars.js';

// 저장소 주소: 0단계에서 공개 저장소를 만든 뒤 채운다. 비어 있으면 요청 버튼은 안내만 한다.
export const REPO_URL = 'https://github.com/anduli0/aurum';

const cache = new Map();
export async function api(path) {
  if (!cache.has(path)) cache.set(path, fetch(`api/${path}`, { cache: 'no-cache' }).then(r => { if (!r.ok) throw new Error(`${path} ${r.status}`); return r.json(); }).catch(e => { cache.delete(path); throw e; }));
  return cache.get(path);
}

export const $ = (s, el = document) => el.querySelector(s);
export const $$ = (s, el = document) => [...el.querySelectorAll(s)];
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const h = (strings, ...v) => strings.reduce((a, s, i) => a + s + (i < v.length ? (Array.isArray(v[i]) ? v[i].join('') : (v[i] ?? '')) : ''), '');

export const cur = c => c === 'EUR' ? '€' : '$';
export const price = (v, c) => v == null ? '—' : `${cur(c)}${Number(v).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
export const pct = (v, d = 1) => v == null ? '—' : `${v > 0 ? '+' : v < 0 ? '−' : '±'}${Math.abs(v).toFixed(d)}%`;
export const arrow = v => v > 0 ? '▲' : v < 0 ? '▼' : '·';
export const dirCls = v => v > 0 ? 'up' : v < 0 ? 'down' : '';
export const chg = (v, d = 1) => `<span class="num ${dirCls(v)}">${arrow(v)} ${pct(v, d)}</span>`;
export const kstTime = iso => iso ? iso.slice(11, 16) : '—';
export const kstDate = iso => {
  if (!iso) return '—';
  const d = new Date(iso.length <= 10 ? iso + 'T12:00:00+09:00' : iso);
  return `${iso.slice(0, 10)} (${'일월화수목금토'[new Date(d.toLocaleString('en-US', { timeZone: 'Asia/Seoul' })).getDay()]})`;
};
export const nowKst = () => { const d = new Date(new Date().toLocaleString('en-US', { timeZone: 'Asia/Seoul' })); return d; };
export const todayKst = () => { const d = nowKst(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };

export function loadErr(main, what, last) {
  main.innerHTML = `<div class="err"><b>데이터를 불러오지 못했습니다.</b> 마지막 정상 기준: ${esc(last || '확인 불가')}<br><span class="small">${esc(what)}</span></div>`;
}

// ---------- 직원 ----------
let W = null;
export async function staff() {
  if (!W) { const r = await api('org/roster.json'); W = new Map(r.staff.map(s => [s.id, s])); W.note = r.power_note; }
  return W;
}
export const face = (s, cls = '') => s ? `<span class="face ${cls}" style="background-image:url(${portrait(s.look, s.id)})" aria-hidden="true"></span>` : '';
export const who = s => s ? `<button class="facebtn" data-staff="${s.id}">${face(s)}<span>${esc(s.title)}</span></button>` : '';

// ---------- 팝업 ----------
const modal = () => document.getElementById('modal');
let lastFocus = null;
export function openModal(html, onMount) {
  const m = modal(); lastFocus = document.activeElement;
  m.innerHTML = `<div class="sheet" role="dialog" aria-modal="true"><button class="x" aria-label="닫기" data-close>×</button>${html}</div>`;
  m.hidden = false;
  m.querySelector('[data-close]').focus();
  onMount && onMount(m.querySelector('.sheet'));
}
export function closeModal() { const m = modal(); m.hidden = true; m.innerHTML = ''; lastFocus && lastFocus.focus && lastFocus.focus(); }
document.addEventListener('click', e => {
  if (e.target.closest('[data-close]') || e.target.id === 'modal') closeModal();
  const sb = e.target.closest('[data-staff]');
  if (sb) { e.preventDefault(); openProfile(sb.dataset.staff); }
});
document.addEventListener('keydown', e => { if (e.key === 'Escape' && !modal().hidden) closeModal(); });

const tipEl = () => document.getElementById('tip');
export function tip(html, x, y) {
  const t = tipEl(); if (!html) { t.hidden = true; return; }
  t.innerHTML = html; t.hidden = false;
  const w = t.offsetWidth, hh = t.offsetHeight;
  t.style.left = Math.min(window.innerWidth - w - 8, x + 14) + 'px';
  t.style.top = Math.min(window.innerHeight - hh - 8, y + 14) + 'px';
}

// 직원 행적: 불러온 날짜들의 이벤트에서 찾는다
async function history(id) {
  const days = await api('events/index.json').catch(() => []);
  const out = [];
  for (const d of days.slice(-6).reverse()) {
    const f = await api(`events/${d}.json`).catch(() => null); if (!f) continue;
    for (const e of [...f.real, ...f.demo].sort((a, b) => b.t.localeCompare(a.t)))
      if (e.actor === id || e.target === id || (e.with || []).includes(id)) out.push(e);
    if (out.length >= 20) break;
  }
  return out.slice(0, 20);
}

// 이름, 직함, 업무 키워드, 학교, 전공, 경력, 성격, 종목으로 찾는다. 단어를 여러 개 적으면 모두 맞는 사람만 남긴다
let INDEX = null;
export async function searchStaff(q) {
  const S = await staff(), uni = await api('universe.json');
  if (!INDEX) {
    const nm = Object.fromEntries(uni.stocks.map(s => [s.ticker, [s.ticker, s.name, s.en, uni.desks.find(d => d.id === s.desk)?.name]]));
    INDEX = [...S.values()].map(s => ({ s, main: [s.title, s.name, s.dept, s.rank, ...s.keywords, ...s.cover.flatMap(t => nm[t] || [])].join(' ').toLowerCase(),
      all: [s.career, s.bio, ...s.edu.flatMap(e => [e.school, e.degree, e.major]), ...s.career_list.map(c => c.org), ...s.awards, ...s.personality, ...s.hobby].join(' ').toLowerCase() }));
  }
  const ws = q.toLowerCase().split(/\s+/).filter(Boolean); if (!ws.length) return [];
  return INDEX.map(({ s, main, all }) => { let p = 0; for (const w of ws) { if (s.title.toLowerCase().includes(w)) p += 5; else if (main.includes(w)) p += 3; else if (all.includes(w)) p += 1; else return null; } return { s, p, hit: s.keywords.filter(k => ws.some(w => k.toLowerCase().includes(w))) }; })
    .filter(Boolean).sort((a, b) => b.p - a.p || b.s.power - a.s.power);
}
export function openSearch(q0 = '') {
  const HINT = ['유가', '트럼프', '반도체', '금리', '회계', '통계학 교수', '금융감독', '스타트업', '하버드', '신약'];
  openModal(`<div class="sheet-body"><div class="eyebrow">PEOPLE</div><h2 class="title" style="font-size:22px;margin:4px 0 12px">직원 찾기</h2>
    <input class="search-in" id="sq" type="search" placeholder="이름, 업무, 종목, 학교, 경력으로 찾기" aria-label="직원 검색" value="${esc(q0)}">
    <div class="chips" style="margin:12px 0">${HINT.map(x => `<button data-hint="${x}">${x}</button>`).join('')}</div><div id="sr" aria-live="polite"></div></div>`, el => {
    const i = el.querySelector('#sq'), out = el.querySelector('#sr');
    const run = async () => {
      const l = await searchStaff(i.value), v = i.value.trim();
      out.innerHTML = !v ? '<p class="small muted">맡은 업무로도 찾을 수 있습니다. 예: 유가, 채점, 임상, 발언 분석</p>'
        : l.length ? `<p class="small muted">${l.length}명</p>` + l.slice(0, 40).map(({ s, hit }) => `<button class="sr-row" data-staff="${s.id}">${face(s)}<span><b>${esc(s.title)}</b> <span class="num faint small">${esc(s.name)}</span><br><span class="small muted">${esc(s.edu[0].school)} · ${esc(s.career)}${hit.length ? ' · ' + hit.slice(0, 3).map(k => `<mark>${esc(k)}</mark>`).join(' ') : ''}</span></span></button>`).join('')
        : `<div class="empty"><b>"${esc(v)}" 담당 직원이 없습니다</b>다른 낱말로 찾아 보세요.</div>`;
    };
    i.oninput = run; el.querySelectorAll('[data-hint]').forEach(b => b.onclick = () => { i.value = b.dataset.hint; run(); i.focus(); });
    run(); i.focus();
  });
}

const TEND = (v, a, b) => v > 0.25 ? a : v < -0.25 ? b : '중립';

export async function openProfile(id) {
  const S = await staff(), s = S.get(id); if (!s) return;
  const floors = await api('org/floors.json');
  const fl = floors.floors.find(f => f.rooms.some(r => r.id === s.room));
  const room = fl?.rooms.find(r => r.id === s.room);
  const track = await api('track/summary.json').catch(() => null);
  const rel = s.rel, n = x => S.get(x);
  const line = (lab, ids) => ids.filter(Boolean).length ? `<dt>${lab}</dt><dd>${ids.filter(Boolean).map(x => who(n(x))).join(' ')}</dd>` : '';
  const tabs = {
    intro: `<p class="prof-bio">${esc(s.bio)}</p><blockquote class="pride">${esc(s.pride)}</blockquote>
      <h3 class="ph">학력</h3><ul class="cv">${s.edu.map(e => `<li><span class="num">${e.year}</span><span><b>${esc(e.school)}</b><br>${esc([e.major, e.degree].filter(Boolean).join(' · '))}</span></li>`).join('')}</ul>
      <h3 class="ph">경력</h3><ul class="cv"><li><span class="num">${s.joined.slice(0, 7)}~</span><span><b>AURUM</b><br>${esc(s.title)}</span></li>${s.career_list.slice().reverse().map(c => `<li><span class="num">${c.years}</span><span>${esc(c.org)}</span></li>`).join('')}</ul>
      ${s.awards.length ? `<h3 class="ph">자격·수상</h3><p>${s.awards.map(a => `<span class="tag gold">${esc(a)}</span>`).join(' ')}</p>` : ''}
      <h3 class="ph">맡은 업무</h3><p>${s.keywords.map(k => `<button class="tag" data-kw="${esc(k)}">${esc(k)}</button>`).join(' ')}</p>
      ${s.cover.length ? `<p>${s.cover.map(t => `<a class="tag gold" href="#/stock/${t}" data-close>${t}</a>`).join(' ')}</p>` : ''}`,
    person: `<dl class="kv2"><dt>성격</dt><dd>${s.personality.map(esc).join(' · ')}</dd><dt>일하는 방식</dt><dd>${esc(s.work_style)}</dd><dt>강점</dt><dd>${esc(s.strength)}</dd><dt>약점</dt><dd>${esc(s.weakness)}</dd>
      <dt>취미</dt><dd>${s.hobby.map(esc).join(' · ')}</dd><dt>말버릇</dt><dd>${esc(s.quirk)}</dd>
      <dt>분석 성향</dt><dd>${TEND(s.tendency.optimism, '낙관', '비관')} · ${TEND(s.tendency.trend, '추세', '역발상')}</dd></dl>
      ${[['위험 선호', s.tendency.risk], ['확신', s.tendency.conviction], ['낙관', (s.tendency.optimism + 1) / 2], ['추세 추종', (s.tendency.trend + 1) / 2]].map(([l, v]) => `<div class="tend"><span>${l}</span><div class="pbar"><i style="width:${Math.round(v * 100)}%"></i></div><span class="num">${Math.round(v * 100)}</span></div>`).join('')}`,
    score: (() => {
      const rows = (track?.backtest.by_ticker || []).filter(r => s.cover.includes(r.ticker));
      return `<p class="small muted">개인 조정은 2단계 가동 전입니다. 아래는 담당 종목의 <b>퀀트 기준 예측</b> 소급 성적(1주·1개월·3개월)입니다.</p>
      ${rows.length ? `<table class="t"><tr><th>종목</th><th class="n">표본</th><th class="n">방향 적중</th><th class="n">구간 포함</th><th class="n">스킬</th></tr>
      ${rows.map(r => `<tr class="click" onclick="location.hash='#/track?ticker=${r.ticker}'"><td>${esc(r.name)}</td><td class="n">${r.n}</td><td class="n">${r.hit}%</td><td class="n">${r.cover}%</td><td class="n">${r.skill?.toFixed(3)}</td></tr>`).join('')}</table>` : '<div class="empty">담당 종목 성적 없음</div>'}
      <p class="small" style="margin-top:14px">파워 점수 <b class="num" style="font-size:18px;color:var(--gold2)">${s.power}</b> <span class="faint">${esc(S.note)}</span></p>`;
    })(),
    rel: `<dl class="kv2">${line('사수', [rel.mentor])}${line('부사수·어시스턴트', rel.mentees)}${line('경쟁 상대', [rel.rival])}${line('협의 동료', rel.collab)}</dl>`,
    log: '<div class="empty">불러오는 중</div>',
  };
  openModal(`
    <div class="prof-top">
      <div class="prof-fig"><img alt="${esc(s.title)} 전신" src="${portrait(s.look, s.id, { full: true })}"></div>
      <div><div class="eyebrow">${esc(s.dept)} · ${esc(s.rank)}</div>
        <h2 class="ttl">${esc(s.title)}</h2><div class="nm">${esc(s.name)}${s.new ? ' <span class="tag green">신규 채용</span>' : ''}</div>
        <dl class="kv2"><dt>자리</dt><dd>${fl ? `${fl.id} ${esc(room?.name || '')}` : '—'}</dd><dt>출신</dt><dd>${esc(s.edu[0].school)} · ${esc(s.career)}</dd></dl></div>
    </div>
    <div class="tabs" role="tablist">${[['intro', '이력'], ['person', '성격'], ['score', '성적'], ['rel', '관계'], ['log', '행적']].map(([k, l], i) => `<button data-t="${k}" class="${i ? '' : 'on'}">${l}</button>`).join('')}</div>
    <div class="sheet-body" id="prof-body">${tabs.intro}</div>
    <div class="actions">${s.cover.length ? `<a class="btn" href="#/stock/${s.cover[0]}" data-close>담당 종목 보기</a>` : ''}${fl ? `<a class="btn ghost" href="#/floor/${fl.id}?hl=${s.id}" data-close>자리로 가기</a>` : ''}</div>
    <p class="fine">가상의 AI 직원입니다. 실존 인물과 무관합니다.</p>`, sheet => {
    sheet.addEventListener('click', e => { const k = e.target.closest('[data-kw]'); if (k) openSearch(k.dataset.kw); });
    sheet.querySelectorAll('[data-t]').forEach(b => b.onclick = async () => {
      sheet.querySelectorAll('[data-t]').forEach(x => x.classList.toggle('on', x === b));
      const body = sheet.querySelector('#prof-body');
      body.innerHTML = tabs[b.dataset.t];
      if (b.dataset.t === 'log') {
        const ev = await history(id);
        body.innerHTML = ev.length ? `<table class="t">${ev.map(e => `<tr><td class="num faint" style="white-space:nowrap">${e.t.slice(5, 10)} ${kstTime(e.t)}</td><td>${esc(e.text)} ${e.demo ? '<span class="tag demo">시연</span>' : '<span class="tag green">실제</span>'}</td></tr>`).join('')}</table>` : '<div class="empty">최근 행적 없음</div>';
      }
    });
  });
}
