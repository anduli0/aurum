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
    intro: `<dl class="kv2"><dt>경력</dt><dd>${esc(s.career)}</dd><dt>성격</dt><dd>${s.personality.map(esc).join(' · ')}</dd>
      <dt>분석 성향</dt><dd>${TEND(s.tendency.optimism, '낙관', '비관')} · ${TEND(s.tendency.trend, '추세', '역발상')} · 위험 선호 ${Math.round(s.tendency.risk * 100)} · 확신 ${Math.round(s.tendency.conviction * 100)}</dd>
      <dt>말버릇</dt><dd>${esc(s.quirk)}</dd><dt>담당 종목</dt><dd>${s.cover.length ? s.cover.map(t => `<a class="tag gold" href="#/stock/${t}">${t}</a>`).join(' ') : '<span class="faint">없음</span>'}</dd>
      <dt>입사일</dt><dd class="num">${s.joined}</dd></dl>`,
    score: (() => {
      const rows = (track?.backtest.by_ticker || []).filter(r => s.cover.includes(r.ticker));
      return `<p class="small muted">개인 조정은 2단계 가동 전입니다. 아래는 담당 종목의 <b>퀀트 기준 예측</b> 소급 성적(1주·1개월·3개월)입니다.</p>
      ${rows.length ? `<table class="t"><tr><th>종목</th><th class="n">표본</th><th class="n">방향 적중</th><th class="n">구간 포함</th><th class="n">스킬</th></tr>
      ${rows.map(r => `<tr class="click" onclick="location.hash='#/track?ticker=${r.ticker}'"><td>${esc(r.name)}</td><td class="n">${r.n}</td><td class="n">${r.hit}%</td><td class="n">${r.cover}%</td><td class="n">${r.skill?.toFixed(3)}</td></tr>`).join('')}</table>` : '<div class="empty">담당 종목 성적 없음</div>'}
      <p class="small" style="margin-top:14px">파워 점수 <b class="num" style="font-size:18px;color:var(--gold2)">${s.power}</b> <span class="faint">${esc(S.note)}</span></p>`;
    })(),
    rel: `<dl class="kv2">${line('사수', [rel.mentor])}${line('부사수', rel.mentees)}${line('경쟁 상대', [rel.rival])}${line('협의 동료', rel.collab)}</dl>`,
    log: '<div class="empty">불러오는 중</div>',
  };
  openModal(`
    <div class="prof-top">
      <div class="prof-fig"><img alt="${esc(s.title)} 전신" src="${portrait(s.look, s.id, { full: true })}"></div>
      <div><div class="eyebrow">${esc(s.dept)} · ${esc(s.rank)}</div>
        <h2 class="ttl">${esc(s.title)}</h2><div class="nm">${esc(s.name)}</div>
        <dl class="kv2"><dt>자리</dt><dd>${fl ? `${fl.id} ${esc(room?.name || '')}` : '—'}</dd></dl></div>
    </div>
    <div class="tabs" role="tablist">${[['intro', '소개'], ['score', '성적'], ['rel', '관계'], ['log', '행적']].map(([k, l], i) => `<button data-t="${k}" class="${i ? '' : 'on'}">${l}</button>`).join('')}</div>
    <div class="sheet-body" id="prof-body">${tabs.intro}</div>
    <div class="actions">${s.cover.length ? `<a class="btn" href="#/stock/${s.cover[0]}" data-close>담당 종목 보기</a>` : ''}${fl ? `<a class="btn ghost" href="#/floor/${fl.id}?hl=${s.id}" data-close>자리로 가기</a>` : ''}</div>
    <p class="fine">가상의 AI 직원입니다. 실존 인물과 무관합니다.</p>`, sheet => {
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
