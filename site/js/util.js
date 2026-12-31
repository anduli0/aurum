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
addEventListener('scroll', () => tip(null), { passive: true }); // 스크롤하면 떠 있던 카드가 사람과 어긋나므로 닫는다
export function tip(html, x, y, above = false) {
  const t = tipEl(); if (!html) { t.hidden = true; t.classList.remove('card'); return; }
  t.innerHTML = html; t.hidden = false; t.classList.toggle('card', above);
  const w = t.offsetWidth, hh = t.offsetHeight;
  if (above) { // 사람 위에 띄운다. 위가 모자라면 아래로
    t.style.left = Math.max(8, Math.min(window.innerWidth - w - 8, x - w / 2)) + 'px';
    t.style.top = (y - hh - 10 > 8 ? y - hh - 10 : y + 60) + 'px'; return;
  }
  t.style.left = Math.min(window.innerWidth - w - 8, x + 14) + 'px';
  t.style.top = Math.min(window.innerHeight - hh - 8, y + 14) + 'px';
}

// 직원 행적: 불러온 날짜들의 이벤트에서 찾는다. 과정 팝업을 위해 그날 전체 이벤트도 함께 넘긴다
async function history(id) {
  const days = await api('events/index.json').catch(() => []);
  const out = [];
  for (const d of days.slice(-6).reverse()) {
    const f = await api(`events/${d}.json`).catch(() => null); if (!f) continue;
    const all = [...f.real, ...f.demo].sort((a, b) => a.t.localeCompare(b.t));
    for (const e of all.slice().reverse())
      if (e.actor === id || e.target === id || (e.with || []).includes(id)) out.push({ e, all });
    if (out.length >= 20) break;
  }
  return out.slice(0, 20);
}

const KIND = { report: '보고', approve: '승인', reject: '반려', consult: '협의', meeting: '회의', praise: '칭찬', reprimand: '질책', work_start: '작업', work_done: '완료',
  coffee: '커피챗', lunch: '점심', dinner: '저녁 식사', rest: '휴게', report_queue: '보고 대기', report_publish: '발행', forecast_publish: '예측 게시', rally: '아침 구호', alert: '실패' };
const mm = t => +t.slice(11, 13) * 60 + +t.slice(14, 16);
// 한 행적이 어떻게 이뤄졌는지: 같은 두 사람 사이의 앞뒤 일(보고 → 반려 → 수정 → 재보고 → 승인)과 그때 오간 말
function process(e, all, S) {
  const pair = new Set([e.actor, e.target].filter(x => S.has(x)));
  const near = x => Math.abs(mm(x.t) - mm(e.t)) <= 70;
  let chain = [e];
  if (['report', 'approve', 'reject', 'report_queue', 'consult'].includes(e.type) && pair.size === 2)
    chain = all.filter(x => near(x) && ((pair.has(x.actor) && pair.has(x.target)) || (x.type === 'work_start' && pair.has(x.actor) && x.tag)));
  const speaker = (x, w) => {
    if (w === 'A') return ['meeting', 'coffee', 'lunch', 'dinner'].includes(x.type) ? S.get(x.actor) : S.get(x.actor);
    if (w === 'B') return S.get(x.target);
    if (w === '*') return { title: '모두' };
    const k = +w; return ['coffee', 'lunch', 'dinner', 'rest'].includes(x.type) ? (k ? S.get(x.with?.[k - 1]) : S.get(x.actor)) : S.get(x.with?.[k]);
  };
  const step = x => `<li class="${x === e ? 'cur' : ''}"><span class="num faint">${kstTime(x.t)}</span> <b>${KIND[x.type] || x.type}</b> · ${esc(S.get(x.actor)?.title || '')}${S.get(x.target) ? ` → ${esc(S.get(x.target).title)}` : ''}<br>${esc(x.text)}${x.reason ? `<br><span class="small" style="color:var(--bad)">지적: ${esc(Array.isArray(x.reason) ? x.reason[0] : x.reason)}</span>` : ''}
    ${x.dlg?.length ? `<ul class="dlg">${x.dlg.slice(0, 8).map(([w, t]) => `<li><span class="faint">${esc(speaker(x, w)?.title || '')}</span> “${esc(t)}”</li>`).join('')}</ul>` : ''}</li>`;
  const who = [e.actor, ...(e.with || []), ...(S.get(e.target) ? [e.target] : [])].filter((v, i, a) => S.get(v) && a.indexOf(v) === i);
  return `<div class="eyebrow">${esc(e.t.slice(0, 10))} · ${KIND[e.type] || e.type}${e.title ? ' · ' + esc(e.title) : ''}</div>
    <p class="small" style="margin:6px 0">${e.demo ? '<span class="tag demo">시뮬레이션</span>' : '<span class="tag green">실제</span> 파이프라인이 실제로 한 일입니다.'}
    ${e.info ? `<br>오간 소식: <b>${esc(e.info)}</b> (실제 수집 자료)` : ''}${e.topic ? `<br>사적 대화 주제: ${esc(e.topic)}` : ''}</p>
    <div class="small faint">함께한 사람: ${who.slice(0, 8).map(i => esc(S.get(i).title)).join(', ')}${who.length > 8 ? ` 외 ${who.length - 8}명` : ''}</div>
    <ol class="proc">${chain.map(step).join('')}</ol>`;
}

// 작은 팝업: 누른 곳 근처에 뜨고, 바깥을 누르거나 Esc로 닫는다
export function popover(html, x, y) {
  let p = document.getElementById('pop');
  if (!p) { p = document.createElement('div'); p.id = 'pop'; p.className = 'pop'; p.setAttribute('role', 'dialog'); document.body.appendChild(p); }
  p.innerHTML = `<button class="x" aria-label="닫기">×</button>${html}`; p.hidden = false;
  const w = Math.min(380, window.innerWidth - 16); p.style.width = w + 'px';
  p.style.left = Math.max(8, Math.min(window.innerWidth - w - 8, x + 10)) + 'px';
  p.style.top = Math.max(8, Math.min(window.innerHeight - p.offsetHeight - 8, y + 10)) + 'px';
  p.querySelector('.x').onclick = () => p.hidden = true;
  setTimeout(() => {
    const off = ev => { if (!p.contains(ev.target)) { p.hidden = true; document.removeEventListener('pointerdown', off, true); } };
    document.addEventListener('pointerdown', off, true);
  });
}
document.addEventListener('keydown', e => { if (e.key === 'Escape') { const p = document.getElementById('pop'); if (p) p.hidden = true; } });
window.addEventListener('hashchange', () => { const p = document.getElementById('pop'); if (p) p.hidden = true; });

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
  openModal(`<div class="sheet-body"><h2 class="title" style="font-size:22px;margin:4px 0 12px">직원 찾기</h2>
    <input class="search-in" id="sq" type="search" placeholder="이름, 업무, 종목, 학교, 경력으로 찾기" aria-label="직원 검색" value="${esc(q0)}">
    <div class="chips" style="margin:12px 0">${HINT.map(x => `<button data-hint="${x}">${x}</button>`).join('')}</div><div id="sr" aria-live="polite"></div></div>`, el => {
    const i = el.querySelector('#sq'), out = el.querySelector('#sr');
    const run = async () => {
      const l = await searchStaff(i.value), v = i.value.trim();
      out.innerHTML = !v ? ''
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
  const soc = await api('society/people.json').catch(() => null);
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
      return `
      ${rows.length ? `<table class="t"><tr><th>종목</th><th class="n">표본</th><th class="n">방향 적중</th><th class="n">구간 포함</th><th class="n">스킬</th></tr>
      ${rows.map(r => `<tr class="click" onclick="location.hash='#/track?ticker=${r.ticker}'"><td>${esc(r.name)}</td><td class="n">${r.n}</td><td class="n">${r.hit}%</td><td class="n">${r.cover}%</td><td class="n">${r.skill?.toFixed(3)}</td></tr>`).join('')}</table>` : '<div class="empty">담당 종목 성적 없음</div>'}
      <p class="small" style="margin-top:14px">파워 점수 <b class="num" style="font-size:18px;color:var(--acc2)">${s.power}</b></p>`;
    })(),
    rel: (() => {
      const P = soc?.people?.[id];
      const bar = (v, cls) => `<div class="pbar ${cls}" style="width:110px;display:inline-block;vertical-align:middle"><i style="width:${Math.round(v)}%"></i></div> <span class="num small">${Math.round(v)}</span>`;
      const sim = P ? `${P.intent ? `<h3 class="ph">오늘의 생각</h3><blockquote class="pride">${esc(P.intent)}</blockquote>` : ''}<h3 class="ph">평판 <span class="tag demo">시뮬레이션</span></h3><p>${esc(P.reputation)}</p>
        <div class="tend"><span>기분</span><div class="pbar"><i style="width:${Math.round(P.mood * 100)}%"></i></div><span class="num">${Math.round(P.mood * 100)}</span></div>
        <div class="tend"><span>스트레스</span><div class="pbar warn"><i style="width:${Math.round(P.stress * 100)}%"></i></div><span class="num">${Math.round(P.stress * 100)}</span></div>
        <div class="tend"><span>시장 관점</span><div class="pbar"><i style="width:${Math.round((P.view + 1) * 50)}%"></i></div><span class="num">${P.view > .15 ? '낙관' : P.view < -.15 ? '신중' : '중립'}</span></div>
        <h3 class="ph">가까운 동료 (친밀도)</h3>${P.close.length ? `<ul class="rel-ul">${P.close.map(c => `<li>${who(n(c.id))} ${bar(c.aff, '')}<span class="small faint">${esc(c.why || '')}</span></li>`).join('')}</ul>` : '<p class="small muted">아직 없음</p>'}
        <h3 class="ph">경쟁 관계 (경쟁심)</h3>${P.rivals.length ? `<ul class="rel-ul">${P.rivals.map(c => `<li>${who(n(c.id))} ${bar(c.riv, 'down')}<span class="small faint">${esc(c.why || '')}</span></li>`).join('')}</ul>` : '<p class="small muted">뚜렷한 경쟁 상대 없음</p>'}` : '';
      return `${sim}<h3 class="ph">조직상 관계</h3><dl class="kv2">${line('사수', [rel.mentor])}${line('부사수·어시스턴트', rel.mentees)}${line('지정 경쟁 상대', [rel.rival])}${line('협의 동료', rel.collab)}</dl>`;
    })(),
    log: '<div class="empty">불러오는 중</div>',
  };
  openModal(`
    <div class="prof-top">
      <div class="prof-fig"><img alt="${esc(s.title)} 전신" src="${portrait(s.look, s.id, { full: true })}"></div>
      <div><div class="eyebrow">${esc(s.dept)} · ${esc(s.rank)}</div>
        <h2 class="ttl">${esc(s.title)}</h2><div class="nm">${esc(s.name)}${s.new ? ' <span class="tag green">신규 채용</span>' : ''}</div>
        <dl class="kv2">${s.age ? `<dt>나이</dt><dd>${s.age}세</dd>` : ''}<dt>자리</dt><dd>${fl ? `${fl.id} ${esc(room?.name || '')}` : '—'}</dd><dt>출신</dt><dd>${esc(s.edu[0].school)} · ${esc(s.career)}</dd></dl></div>
    </div>
    <div class="tabs" role="tablist">${[['intro', '이력'], ['person', '성격'], ['score', '성적'], ['rel', '관계·평판'], ['msg', '메신저'], ['log', '행적']].map(([k, l], i) => `<button data-t="${k}" class="${i ? '' : 'on'}">${l}</button>`).join('')}</div>
    <div class="sheet-body" id="prof-body">${tabs.intro}</div>
    <div class="actions">${s.cover.length ? `<a class="btn" href="#/stock/${s.cover[0]}" data-close>담당 종목 보기</a>` : ''}${fl ? `<a class="btn ghost" href="#/floor/${fl.id}?hl=${s.id}" data-close>자리로 가기</a>` : ''}</div>
    <p class="fine">가상의 AI 직원입니다. 실존 인물과 무관합니다.</p>`, sheet => {
    sheet.addEventListener('click', e => { const k = e.target.closest('[data-kw]'); if (k) openSearch(k.dataset.kw); });
    sheet.querySelectorAll('[data-t]').forEach(b => b.onclick = async () => {
      sheet.querySelectorAll('[data-t]').forEach(x => x.classList.toggle('on', x === b));
      const body = sheet.querySelector('#prof-body');
      body.innerHTML = tabs[b.dataset.t];
      if (b.dataset.t === 'msg') { // 이 사람이 최근 7일 사내 메신저에서 나눈 대화 (지나간 시각만)
        body.innerHTML = '<p class="muted">불러오는 중</p>';
        const days = (await api('society/index.json').catch(() => [])).slice(-7).reverse(), out = [];
        for (const d of days) { const X = await api(`society/${d}.json`).catch(() => null); if (!X) continue;
          const cut = X.live ? `${d}T${X.as_of}` : '9999';
          out.push(...X.messenger.filter(m => m.t.slice(0, 16) <= cut && (m.from === id || m.to === id || m.ch.slice(3).split('|').includes(id))).reverse()); }
        const nm = m => m.ch.startsWith('grp:') ? '단체방' : m.ch.slice(3).split('|').filter(x => x !== id).map(x => S.get(x)?.title || x).join(', ');
        body.innerHTML = out.length ? `<ul class="dlg">${out.slice(0, 80).map(m => `<li style="padding:5px 0;border-bottom:1px solid var(--line)"><span class="small faint">${m.t.slice(5, 10)} ${kstTime(m.t)} · ${esc(nm(m))}</span><br><b>${esc(S.get(m.from)?.title || '')}</b> ${esc(m.text)}</li>`).join('')}</ul>` : '<p class="muted">최근 7일 동안 나눈 메신저가 없습니다.</p>';
      }
      if (b.dataset.t === 'log') {
        const ev = await history(id);
        body.innerHTML = ev.length ? `<table class="t">${ev.map(({ e }, k) => `<tr class="click" data-k="${k}"><td class="num faint" style="white-space:nowrap">${e.t.slice(5, 10)} ${kstTime(e.t)}</td><td><b class="small">${KIND[e.type] || ''}</b> ${esc(e.text)} ${e.demo ? '<span class="tag demo">시뮬레이션</span>' : '<span class="tag green">실제</span>'}</td></tr>`).join('')}</table>` : '<div class="empty">최근 행적 없음</div>';
        body.querySelectorAll('tr[data-k]').forEach(tr => tr.onclick = ev2 => { const { e, all } = ev[+tr.dataset.k]; popover(process(e, all, S), ev2.clientX, ev2.clientY); });
      }
    });
  });
}

// 화면 오른쪽 아래에 두는 현재 날짜·시각 (KST)
export const nowLabel = () => { const d = new Date(new Date().toLocaleString('en-US', { timeZone: 'Asia/Seoul' }));
  return `${d.getFullYear()}.${d.getMonth() + 1}.${d.getDate()} (${'일월화수목금토'[d.getDay()]}) ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')} KST`; };
