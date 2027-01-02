import { heard } from './sound.js';
import { portrait } from './chars.js';

// 저장소 주소: 0단계에서 공개 저장소를 만든 뒤 채운다. 비어 있으면 요청 버튼은 안내만 한다.
export const REPO_URL = 'https://github.com/anduli0/aurum';

const cache = new Map();
export async function api(path) {
  if (!cache.has(path)) cache.set(path, fetch(`api/${path}`, { cache: 'no-cache' }).then(r => { if (!r.ok) throw new Error(`${path} ${r.status}`); return /^(reports|society|events)\//.test(path) ? r.text().then(t => JSON.parse(t.replace(/(?<![\d.])2안(?=[을이의에입 ])/g, '수정본').replace(/(?<![\d.])1안(?=[을이의에으 ])/g, '초안'))) : r.json(); }).catch(e => { cache.delete(path); throw e; }));
  return cache.get(path);
}

// 새 자료가 올라왔는지 1분마다 확인한다. 바뀌었으면 받아 둔 것을 비우고 화면에 알린다
// 좁은 이름표에 쓰는 줄임 직함: 도시는 공항 코드처럼, 직함은 익숙한 약어로. 본문과 프로필에는 온전한 직함을 쓴다
const CODE = { 런던: 'LON', 싱가포르: 'SIN', 파리: 'PAR', 뉴욕: 'NYC', 프랑크푸르트: 'FRA', 호찌민: 'HCM', 상하이: 'SHA', 도쿄: 'TYO', 홍콩: 'HKG', 뭄바이: 'MUM', 두바이: 'DXB', 모스크바: 'MOW', 샌프란시스코: 'SFO' };
export const shortTitle = t => t.replace(/^(\S+) (?=지사|파견|현지)/, (m, c) => CODE[c] ? CODE[c] + ' ' : m).replace(/^([A-Z]{3}) 지사 (?=\S)/, '$1 ').replace('리서치 어시스턴트', 'RA').replace(' 담당 애널리스트', ' 담당').replace('통계·데이터사이언스', '통계').replace('컴퓨터공학·AI·보안', 'AI·보안').replace(/ \((최고인사책임자|신입)\)/, '');
export const onFresh = (el, fn) => { const on = () => el.isConnected ? fn() : window.removeEventListener('aurum:fresh', on); window.addEventListener('aurum:fresh', on); };
let stamp = null, ver = null; let day0 = null; // day0: 화면을 연 날. 자정을 넘기면 오늘로 다시 연다
export async function poll() {
  if (document.hidden) return; day0 = day0 || todayKst();
  const v = await fetch('version.txt', { cache: 'no-cache' }).then(r => r.ok ? r.text() : null).catch(() => null); // 화면 코드가 새로 배포됐으면 다시 읽는다
  if ((v && ver && v !== ver || v && day0 !== todayKst()) && !document.querySelector('.sheet') && !(/INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName) && document.activeElement.type !== 'range')) return location.reload();
  ver = ver || v;
  const sm = await fetch('api/summary.json', { cache: 'no-cache' }).then(r => r.json()).catch(() => null); if (!sm) return;
  if (stamp && sm.generated_at !== stamp) { cache.clear(); window.dispatchEvent(new Event('aurum:fresh')); }
  stamp = sm.generated_at;
}

// 사람 하나의 대화: 그 사람이 있는 대화방의 말을 모두 (단체방에서 자기 말만 남으면 답장이 없는 것처럼 보인다)
export function roomsOf(ms, id) {
  const k = m => m.t.slice(0, 10) + m.ch, mine = new Set(ms.filter(m => m.from === id || m.to === id || (m.ch.startsWith('dm:') && m.ch.slice(3).split('|').includes(id))).map(k));
  for (const m of ms) if (m.members?.includes(id)) mine.add(k(m));
  return ms.filter(m => m.kind === 'memo' ? [m.from, m.to, ...(m.cc || [])].includes(id) : mine.has(k(m)));
}

// 확률 표기: 오를 쪽이면 빨간 ▲, 내릴 쪽이면 파란 ▼. hit 은 같은 산식이 과거에 방향을 맞힌 비율
export const prob = (p, hit) => p == null ? '—' : `<span class="pb2"><span class="up ${p >= 50 ? 'main' : ''}">▲ 오를 ${p}%</span><span class="down ${p < 50 ? 'main' : ''}">▼ 내릴 ${100 - p}%</span></span>${hit != null ? `<small class="ph-hit">과거 적중률 ${hit}%</small>` : ''}`;
export const after = l => /^\d+(주|개월|년)$/.test(l) ? l + ' 후' : l;
// 사람 카드: 컴퓨터에서는 마우스를 올리면, 휴대폰에서는 한 번 누르면 뜬다
export const personCard = (s, now, p, more) => { const mood = p ? (p.stress > .6 ? '지쳐 보임' : p.mood > .72 ? '기분 좋음' : p.mood < .4 ? '가라앉음' : '평소와 같음') : '';
  return `<div class="pc">${face(s)}<div><b>${esc(s.title)}</b><span>${esc(s.name)} · ${esc(s.rank)}${s.age ? ` · ${s.age}세` : ''}</span></div></div>
    ${now ? `<p class="pc-now">${esc(now)}</p>` : ''}${p?.intent ? `<p class="pc-int">오늘 생각 · ${esc(p.intent)}</p>` : ''}
    <p class="pc-meta">${mood}${p?.reputation ? ` · ${esc(p.reputation)}` : ''}</p>${more ? `<button class="btn on pc-go" data-staff="${s.id}">프로필 상세보기</button>` : ''}`; };
// 날짜 고르기: 오늘까지 사흘은 단추로, 그 앞은 달력으로 (2027-01-02 오너 지시). 원래의 select 는 숨겨 두고 값을 그대로 쓴다
let PICKED = null; // 이전 날짜 칸은 거기서 막 고른 날에만 열려 있다. 옆 탭으로 가면 닫힌다
document.addEventListener('click', e => { if (e.target.closest('.tabbar a, .menu a, .more-p a, .hub a')) try { Object.keys(sessionStorage).filter(k => k.startsWith('tab:')).forEach(k => sessionStorage.removeItem(k)); } catch { } }, true); // 메뉴로 다시 들어오면 늘 그 화면의 첫 탭부터. 뒤로 가기는 보던 탭을 지킨다
document.addEventListener('click', e => { if (e.target.closest('[role=tablist] button, .tabbar a, .menu a')) PICKED = null; else { const b = e.target.closest('.dp-more [data-d]'); if (b) PICKED = b.dataset.d; } }, true);
// 5초 뒤로·앞으로: 위에서 시작해 한 바퀴 도는 화살표 안에 5
export const skip5 = fwd => `<svg class="sk5" viewBox="0 0 24 24" aria-hidden="true"><g${fwd ? ' transform="translate(24 0) scale(-1 1)"' : ''}><path d="M11.6 5.2A7.9 7.9 0 1 1 4.1 13.1" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/><path d="M12 1.2v8L7.4 5.2z" fill="currentColor"/></g><text x="12" y="16.5" text-anchor="middle" font-size="9.6" font-weight="700" fill="currentColor">5</text></svg>`;
// 한 달 달력. 기록이 있는 날만 cell(날짜, 일)로 그리고 나머지는 흐린 숫자로 둔다
export const monthGrid = (ym, days, cell) => { const [y, m] = ym.split('-').map(Number), n = new Date(y, m, 0).getDate(), lead = (new Date(y, m - 1, 1).getDay() + 6) % 7, has = new Set(days);
  return `<div class="dp-g">${[...'월화수목금토일'].map(x => `<span>${x}</span>`).join('')}${'<i></i>'.repeat(lead)}${Array.from({ length: n }, (_, k) => { const d = `${ym}-${String(k + 1).padStart(2, '0')}`; return has.has(d) ? cell(d, k + 1) : `<i>${k + 1}</i>`; }).join('')}</div>`; };
export const months = days => [...new Set(days.map(d => d.slice(0, 7)))]; // 받은 차례대로
export function dayPick(sel) {
  const days = [...sel.options].map(o => o.value), lab = d => `${+d.slice(5, 7)}.${+d.slice(8)} <small>${'일월화수목금토'[new Date(d + 'T12:00:00+09:00').getDay()]}</small>`;
  const box = document.createElement('div'); box.className = 'daypick'; sel.hidden = true; sel.after(box);
  const draw = () => { const cur = sel.value, near = days.slice(0, 3), old = days.slice(3), past = old.includes(cur), open = PICKED === cur && past;
    const M = months(days), mon = (past ? cur : old[0] || cur).slice(0, 7), grid = x => monthGrid(x, days, (d, k) => `<button data-d="${d}" class="${d === cur ? 'on' : ''}">${k}</button>`);
    box.innerHTML = `<div class="dp-row">${old.length ? `<button class="dp-old ${past ? 'on' : ''}" aria-expanded="${open}" aria-label="달력에서 날짜 고르기"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M3 5h14v12H3zM3 9h14M7 3v4M13 3v4"/></svg>${past ? lab(cur) : ''}</button>` : ''}${near.slice().reverse().map(d => `<button data-d="${d}" class="${d === cur ? 'on' : ''}">${lab(d)}</button>`).join('')}</div>${old.length ? `<div class="dp-more" ${open ? '' : 'hidden'}>${M.length > 1 ? `<div class="dp-m">${M.map(x => `<button data-m="${x}" class="${x === mon ? 'on' : ''}">${x.slice(0, 4) === M[0].slice(0, 4) ? '' : x.slice(0, 4) + '년 '}${+x.slice(5)}월</button>`).join('')}</div>` : ''}<div class="dp-c">${grid(mon)}</div></div>` : ''}`;
    const ob = box.querySelector('.dp-old'); if (ob) ob.onclick = () => { const m = box.querySelector('.dp-more'); m.hidden = !m.hidden; ob.setAttribute('aria-expanded', !m.hidden); };
    box.onclick = e => { const b = e.target.closest('[data-d]'), m = e.target.closest('[data-m]'); if (b) { sel.value = b.dataset.d; sel.dispatchEvent(new Event('change')); draw(); }
      if (m) { box.querySelector('.dp-c').innerHTML = grid(m.dataset.m); m.parentElement.querySelectorAll('button').forEach(x => x.classList.toggle('on', x === m)); } }; };
  sel.addEventListener('sync', draw); draw();
}
export const touch = () => matchMedia('(hover: none)').matches;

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
export const md = d => `${+d.slice(5, 7)}.${+d.slice(8, 10)}`; // 12.31
export const hhmm = iso => iso ? iso.slice(11, 16) : '—';
export const kstTime = iso => iso ? `${md(iso)} ${iso.slice(11, 16)}` : '—'; // 시각 앞에는 늘 날짜를 쓴다
export const kstDate = iso => {
  if (!iso) return '—';
  const d = new Date(iso.length <= 10 ? iso + 'T12:00:00+09:00' : iso);
  return `${iso.slice(0, 10)} (${'일월화수목금토'[new Date(d.toLocaleString('en-US', { timeZone: 'Asia/Seoul' })).getDay()]})`;
};
export const nowKst = () => { const t = Date.now(), d = new Date(new Date(t).toLocaleString('en-US', { timeZone: 'Asia/Seoul' })); d.setMilliseconds(t % 1000); return d; }; // 1초보다 잘게: 걷는 사람이 초마다 끊기지 않는다
export const todayKst = () => { const d = nowKst(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };

export function loadErr(main, what, last) {
  main.innerHTML = `<div class="err"><b>데이터를 불러오지 못했습니다.</b> 마지막 정상 기준: ${esc(last || '확인 불가')}<br><span class="small">${esc(what)}</span></div>`;
}

// ---------- 직원 ----------
let W = null;
export async function staff() {
  if (!W) { const r = await api('org/roster.json'); W = new Map(r.staff.map(s => [s.id, s])); W.note = r.power_note; W.past = r.past || []; }
  return W;
}
// 그날의 직원: 자리를 옮기기 전의 기록은 그때 그 자리에 있던 사람의 얼굴과 이름으로 보인다
export async function staffAt(day) {
  const S = await staff(), old = S.past.filter(p => p.until > day); if (!old.length) return S;
  const M = new Map(S); M.past = S.past;
  for (const p of old.reverse()) if (S.get(p.id)) M.set(p.id, { ...S.get(p.id), ...p.person, at: day }); // 그날 뒤의 가장 이른 교체가 마지막에 남는다
  return M;
}
// 관심 직원: 이 기기에 저장한다. 프로필의 별로 켜고 끄고, 직원 찾기 첫 화면과 활동 일지, 층 화면에 표시된다
export const fav = { key: 'aurum_fav', set: null,
  all() { if (!this.set) { try { this.set = new Set(JSON.parse(localStorage.getItem(this.key)) || []); } catch { this.set = new Set(); } } return this.set; },
  pid(id) { return W?.get(id)?.pid || id; }, // 별은 자리가 아니라 사람에게 단다
  has(id) { return this.all().has(this.pid(id)); },
  toggle(x) { const id = this.pid(x), s = this.all(); s.has(id) ? s.delete(id) : s.add(id); try { localStorage.setItem(this.key, JSON.stringify([...s])); } catch { } return s.has(id); } };
// 표정: 층 화면에서 지금 짓고 있는 표정(liveMood)이 먼저, 없으면 성과로 바뀐 기분이 성격에 따라 드러난 평소 표정
export const liveMood = new Map();
const baseMood = new Map();
export const temperOf = p => { if (!p) return null; const t = p.traits || {}, show = ((t.N ?? .5) + (t.E ?? .5)) / 2 + .15 - (t.C ?? .5) * .3;
  if (show < .38) return null; if (p.stress > .58 || p.mood < .38) return 'sad'; return p.mood > .74 ? 'smile' : null; };
export const moodNow = id => liveMood.has(id) ? liveMood.get(id) : baseMood.get(id) ?? null;
fetch('api/society/people.json').then(r => r.json()).then(d => { for (const [i, p] of Object.entries(d.people)) baseMood.set(i, temperOf(p)); }).catch(() => { });
export const face = (s, cls = '') => s ? `<span class="face ${cls}" style="background-image:url(${portrait(s.look, s.pid || s.id, { mood: moodNow(s.id) })})" aria-hidden="true"></span>` : '';
export const who = s => s ? `<button class="facebtn" data-staff="${s.id}${s.at ? '@' + s.at : ''}">${face(s)}<span>${esc(s.title)}</span></button>` : '';

// ---------- 팝업 ----------
const modal = () => document.getElementById('modal');
let lastFocus = null;
export function openModal(html, onMount) {
  const m = modal(); lastFocus = document.activeElement;
  m.innerHTML = `<div class="sheet" role="dialog" aria-modal="true"><button class="x" aria-label="닫기" data-close>×</button>${html}</div>`;
  m.hidden = false;
  m.querySelector('[data-close]').focus();
  onMount && onMount(m.querySelector('.sheet'));
  { const sh = m.querySelector('.sheet'), bar = document.createElement('i'); bar.className = 'sbar'; m.appendChild(bar);
    const upd = () => { const r = sh.getBoundingClientRect(), over = sh.scrollHeight - sh.clientHeight; if (over < 4) { bar.style.display = 'none'; return; } const h = Math.max(36, r.height * sh.clientHeight / sh.scrollHeight);
      bar.style.cssText = `display:block;left:${r.right - 7}px;top:${r.top + 6 + (r.height - h - 12) * sh.scrollTop / over}px;height:${h}px`; };
    sh.addEventListener('scroll', upd, { passive: true }); new ResizeObserver(upd).observe(sh); new MutationObserver(upd).observe(sh, { childList: true, subtree: true }); requestAnimationFrame(upd); }
}
export function closeModal() { const m = modal(); if (m.contains(document.activeElement)) document.activeElement.blur(); m.hidden = true; m.innerHTML = ''; lastFocus && lastFocus.focus && lastFocus.focus({ preventScroll: true }); } // 입력칸을 지우기 전에 키보드부터 내린다
// 아이폰은 키보드를 내린 뒤 화면 기준점을 제자리로 돌려놓지 않을 때가 있다. 그러면 머리줄은 위로 사라지고 아래 메뉴는 떠오른다. 어긋난 만큼 되돌린다
if (window.visualViewport) {
  const vv = window.visualViewport, typing = () => document.activeElement?.matches?.('textarea, select, input:not([type=range], [type=checkbox], [type=radio])');
  const settle = () => { const off = typing() || vv.scale > 1.01 ? 0 : Math.round(vv.offsetTop); document.body.classList.toggle('vv-off', off > 1); document.documentElement.style.setProperty('--vvy', `${off}px`); };
  vv.addEventListener('resize', settle); vv.addEventListener('scroll', settle);
  document.addEventListener('focusout', () => setTimeout(() => { if (!typing() && vv.offsetTop > 1 && vv.scale < 1.01) window.scrollTo(0, 0); settle(); }, 350)); // 키보드가 다 내려간 뒤 문서를 제자리로
}
// 찾기에서 고른 글: 접혀 있으면 펴고, 그 자리로 가서 잠깐 표시한다
export function reveal(el) {
  if (!el) return; for (let d = el.closest('details'); d; d = d.parentElement.closest('details')) d.open = true;
  requestAnimationFrame(() => requestAnimationFrame(() => { el.scrollIntoView({ block: 'start' }); el.classList.add('found'); setTimeout(() => el.classList.remove('found'), 2400); }));
}
export const hashArg = k => new URLSearchParams(location.hash.split('?')[1] || '').get(k);
document.addEventListener('click', e => {
  if (e.target.closest('[data-close]') || e.target.id === 'modal') closeModal();
  const sb = e.target.closest('[data-staff]');
  if (sb) { e.preventDefault(); const pp = document.getElementById('pop'); if (pp) pp.hidden = true; openProfile(sb.dataset.staff); }
});
document.addEventListener('keydown', e => { if (e.key === 'Escape' && !modal().hidden) closeModal(); });

document.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing && e.target.matches?.('input[type=search]')) { e.preventDefault(); e.target.blur(); } }); // 찾기 칸에서 엔터를 누르면 자판이 내려간다
document.addEventListener('focusin', e => { if (e.target.matches?.('input[type=search]')) e.target.enterKeyHint = 'search'; });
const tipEl = () => document.getElementById('tip');
// 휴대폰에서는 가운데(#page)만 움직이고 머리줄과 아래 메뉴는 스크롤 밖에 있다. 넓은 화면은 문서가 움직인다
export const pager = () => { const p = document.getElementById('page'); return getComputedStyle(p).overflowY === 'auto' ? p : document.scrollingElement; };
addEventListener('scroll', e => { if (e.target === document || e.target.id === 'page') tip(null); }, { passive: true, capture: true }); // 스크롤하면 떠 있던 카드가 사람과 어긋나므로 닫는다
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

const KIND = { report: '보고', approve: '승인', reject: '반려', consult: '협의', tour: '입사 인사', meeting: '회의', praise: '칭찬', reprimand: '질책', work_start: '작업', work_done: '완료',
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
let POP_AT = 0;
// near: 그 사람 곁에 작게 띄운다 {x, top, bottom} (컴퓨터에서 커서를 올린 것처럼)
export function popover(html, x, y, near = null) {
  let p = document.getElementById('pop');
  if (!p) { p = document.createElement('div'); p.id = 'pop'; p.className = 'pop'; p.setAttribute('role', 'dialog'); document.body.appendChild(p); }
  p.innerHTML = `<button class="x" aria-label="닫기">×</button>${html}`; p.hidden = false; p.classList.toggle('near', !!near); POP_AT = pager().scrollTop;
  const w = Math.min(near ? 300 : 380, window.innerWidth - 16), edge = document.querySelector('.top').getBoundingClientRect().bottom + 8; p.style.width = w + 'px';
  p.style.left = Math.max(8, Math.min(window.innerWidth - w - 8, near ? near.x - w / 2 : x + 10)) + 'px';
  p.style.top = (near ? near.top - p.offsetHeight - 8 >= edge ? near.top - p.offsetHeight - 8 : Math.min(window.innerHeight - p.offsetHeight - 70, near.bottom + 8) : Math.max(8, Math.min(window.innerHeight - p.offsetHeight - 8, y + 10))) + 'px';
  p.querySelector('.x').onclick = () => p.hidden = true;
}
// 작은 창은 바깥을 '눌렀을' 때 닫힌다. 그림을 옆으로 미는 동안에는 그대로 있고, 화면을 많이 내리면 닫힌다
{ const pop = () => { const p = document.getElementById('pop'); return p && !p.hidden ? p : null; }; let at = null;
  document.addEventListener('pointerdown', e => { const p = pop(); at = p && !p.contains(e.target) ? [e.clientX, e.clientY] : null; }, true);
  document.addEventListener('pointerup', e => { const p = pop(); if (p && at && Math.hypot(e.clientX - at[0], e.clientY - at[1]) < 10) p.hidden = true; at = null; }, true);
  document.addEventListener('pointercancel', () => { at = null; }, true);
  document.addEventListener('scroll', e => { const p = pop(); if (p && (e.target === document || e.target.id === 'page' || (p.classList.contains('near') && e.target.classList?.contains('office-stage'))) && (p.classList.contains('near') || Math.abs(pager().scrollTop - POP_AT) > 160)) p.hidden = true; }, { passive: true, capture: true }); }
document.addEventListener('keydown', e => { if (e.key === 'Escape') { const p = document.getElementById('pop'); if (p) p.hidden = true; } });
window.addEventListener('hashchange', () => { const p = document.getElementById('pop'); if (p) p.hidden = true; });

// 누르려고 한 손짓만 누른 것으로 친다. 미끄러지는 화면을 멈추려고 댄 것, 끈 것, 두 손가락, 작은 창을 닫으려고 바깥을 누른 것은 아니다
let TAP = null, SLID = -1e9;
document.addEventListener('scroll', e => { if (e.target.id === 'page' || e.target.classList?.contains('office-stage') || e.target.classList?.contains('bld-stage')) SLID = performance.now(); }, { passive: true, capture: true });
document.addEventListener('pointerdown', e => {
  if (e.pointerType !== 'touch') { TAP = null; return; }
  const p = document.getElementById('pop');
  TAP = { x: e.clientX, y: e.clientY, t: performance.now(), bad: !e.isPrimary || performance.now() - SLID < 200 || !!(p && !p.hidden && !p.contains(e.target) && !e.target.closest?.('.bld-stage')) };
}, true);
document.addEventListener('pointermove', e => { if (TAP && Math.hypot(e.clientX - TAP.x, e.clientY - TAP.y) > 10) TAP.bad = true; }, { passive: true, capture: true });
document.addEventListener('click', e => {
  const k = TAP; TAP = null;
  if (!k || !e.isTrusted || !e.target.closest?.('#page')) return;
  if (k.bad || (performance.now() - k.t > 700 && e.target.closest('.office-stage, .bld-stage'))) { e.preventDefault(); e.stopImmediatePropagation(); }
}, true);

// 휴대폰: 더 움직일 것이 없는 곳(머리줄, 아래 메뉴, 떠 있는 작은 창)을 밀면 화면 전체가 고무줄처럼 당겨진다. 그런 밀기는 먹지 않게 한다
let T0 = null;
document.addEventListener('touchstart', e => { T0 = e.touches.length === 1 ? [e.touches[0].clientX, e.touches[0].clientY] : null; }, { passive: true });
document.addEventListener('touchmove', e => {
  if (!T0 || e.touches.length !== 1 || !e.cancelable || pager() === document.scrollingElement || e.target.closest?.('input, textarea, select')) return;
  const dx = e.touches[0].clientX - T0[0], dy = e.touches[0].clientY - T0[1], side = Math.abs(dx) > Math.abs(dy);
  for (let n = e.target; n && n !== document.body; n = n.parentElement) {
    const c = getComputedStyle(n), room = side ? n.scrollWidth - n.clientWidth : n.scrollHeight - n.clientHeight;
    if (!/auto|scroll/.test(side ? c.overflowX : c.overflowY) || room < 1) continue;
    const at = side ? n.scrollLeft : n.scrollTop, go = side ? dx : dy;
    if (go > 0 ? at > 0 : at < room - 1) return; // 그 방향으로 더 움직일 수 있는 것이 있으면 그대로 둔다
  }
  e.preventDefault();
}, { passive: false });

// 이름, 직함, 업무 키워드, 학교, 전공, 경력, 성격, 종목으로 찾는다. 단어를 여러 개 적으면 모두 맞는 사람만 남긴다
let INDEX = null;
export async function searchStaff(q) {
  const S = await staff(), uni = await api('universe.json');
  if (!INDEX) {
    const nm = Object.fromEntries(uni.stocks.map(s => [s.ticker, [s.ticker, s.name, s.en, uni.desks.find(d => d.id === s.desk)?.name]]));
    INDEX = [...S.values()].map(s => ({ s, main: [s.title, s.name, s.dept, s.rank, ...s.keywords, ...s.cover.flatMap(t => nm[t] || [])].join(' '),
      all: [s.career, s.bio, ...s.edu.flatMap(e => [e.school, e.degree, e.major]), ...s.career_list.map(c => c.org), ...s.awards, ...s.personality, ...s.hobby].join(' ') })).map(x => ({ ...x, raw: x.main + ' ' + x.all, main: x.main.toLowerCase(), all: x.all.toLowerCase() }));
  }
  const ws = q.toLowerCase().split(/\s+/).filter(Boolean); if (!ws.length) return [];
  return INDEX.map(({ s, main, all, raw }) => { let p = 0; for (const w of ws) { if (s.title.toLowerCase().includes(w) || heard(s.title, w)) p += 5; else if (main.includes(w)) p += 3; else if (all.includes(w) || heard(raw, w)) p += 1; else return null; } return { s, p, hit: s.keywords.filter(k => ws.some(w => k.toLowerCase().includes(w))) }; })
    .filter(Boolean).sort((a, b) => b.p - a.p || b.s.power - a.s.power);
}
// 연관 추천: 한 줄 안의 말은 서로 바꿔 써도 찾는다
const KIN = ['포상 시상 수상 우수 표창 금상 은상 동상 상패', '채용 면접 입사 신입 지원자 환영식', '인사 발령 승진 이동 임명 후임', '교육 강의 연수 강사', '회의 미팅 회의록 의견', '급여 연봉 수당 성과급 보너스 정산', '휴가 연차 반차 휴무 주말', '식당 점심 식단 메뉴 구내식당',
  '반려 보완 재검토', '결재 승인 기안 검토', '신년 새해 신년사 시무식', '유가 원유 석유 정유 에너지', '금리 연준 채권 국채 통화정책', '반도체 메모리 칩 엔비디아 파운드리', '규정 사규 정관 취업규칙 컴플라이언스', '상담 고충 스트레스 조직문화', '퇴사 퇴직 이직 사직', '평가 성과 등급 고과', '신약 제약 바이오 임상', '예측 전망 확률 성적표'].map(x => x.split(' '));
export const kin = w => w.length < 2 ? [] : [...new Set(KIN.filter(g => g.some(x => x.startsWith(w) || w.startsWith(x))).flat())].filter(x => x !== w);
export function openSearch(q0 = '') {
  const HINT = ['유가', '트럼프', '반도체', '금리', '회계', '통계학 교수', '금융감독', '스타트업', '하버드', '신약'];
  openModal(`<div class="sheet-body"><h2 class="title" style="font-size:22px;margin:4px 0 12px">찾기</h2>
    <input class="search-in" id="sq" type="search" placeholder="직원, 종목, 리포트, 공지, 영상, 사규" aria-label="사이트 전체 검색" value="${esc(q0)}">
    <div class="chips" style="margin:12px 0">${HINT.map(x => `<button data-hint="${x}">${x}</button>`).join('')}</div><div id="sr" aria-live="polite"></div></div>`, el => {
    const i = el.querySelector('#sq'), out = el.querySelector('#sr');
    // 직원 말고도 화면, 종목, 리포트, 공지, 사규를 함께 찾는다
    const PAGES = [['빌딩', '#/'], ['사내 인트라넷', '#/company'], ['활동 일지', '#/company?tab=log'], ['사내 메신저', '#/company?tab=msg'], ['익명 게시판', '#/company?tab=board'], ['공지·브리핑', '#/company?tab=notice'], ['결재 기록', '#/company?tab=flow'], ['회의록·회의 녹화', '#/company?tab=minutes'],
      ['공사·개편', '#/company?tab=build'], ['종목 보드', '#/stocks'], ['리포트', '#/reports'], ['성적표', '#/track'], ['정관·취업규칙·업무지침', '#/rules'], ['회사 소개', '#/about'], ['조직도·파워·평판·스트레스 순위', '#/org'], ['해외 지사', '#/world'], ['답신함', '#/inbox'], ['오너 서한', '#/owner'], ['초대 서한', '#/invite'], ['운영 현황', '#/status'], ['이용 가이드', '#/guide']];
    const data = Promise.all([api('universe.json'), api('reports/index.json'), api('org/rules.json'), api('notices.json').catch(() => api('society/index.json').then(d => api(`society/${d.at(-1)}.json`)).then(x => x.notices)), api('recordings.json'), staff()].map(p => p.catch(() => null)));
    const link = (href, b, sub) => `<a class="sr-row" data-close href="${esc(href)}"><span><b>${esc(b)}</b>${sub ? `<br><span class="small muted">${esc(sub)}</span>` : ''}</span></a>`;
    let vids = [];
    const others = async v => { const [uni, reps, rules, nts, recs, S] = await data, W = v.toLowerCase().split(/\s+/).filter(Boolean), now = Date.now();
      const has = (s, w) => s.toLowerCase().includes(w) || heard(s, w), exact = s => { s = String(s); return W.every(w => has(s, w)); }, near = s => { s = String(s); return !exact(s) && W.every(w => [w, ...kin(w)].some(k => has(s, k))); };
      const sec = (t, L) => L.length ? `<h3 class="ph">${t} ${L.length}</h3>${L.slice(0, 8).join('')}` : ''; vids = (recs || []).filter(e => Date.parse(e.t) <= now);
      const film = e => `${e.title} ${e.kind || ''} ${e.type === 'ceremony' ? '행사' : ''} ${/시상|우수 직원/.test(e.title) ? '포상 시상 수상' : ''} ${v.length > 1 ? '영상 녹화' : ''} ${S?.get(e.by)?.title || ''}`;
      const all = hit => sec('화면', PAGES.filter(p => hit(p[0])).map(p => link(p[1], p[0])))
        + sec('영상', vids.filter(e => hit(film(e))).map(e => `<button class="sr-row" data-vid="${vids.indexOf(e)}"><span><b>${esc(e.title)}</b> <span class="tag vid">▶ 영상</span><br><span class="small muted">${kstTime(e.t)} · 주재 ${esc(S?.get(e.by)?.title || '')}</span></span></button>`))
        + sec('종목', (uni?.stocks || []).filter(s => hit([s.name, s.en, s.ticker].join(' '))).map(s => link(`#/stock/${s.ticker}`, s.name, `${s.ticker} · ${s.exchange}`)))
        + sec('리포트', (reps || []).filter(r => hit([r.title, r.kind_name, (r.tickers || []).join(' ')].join(' '))).map(r => link(`#/report/${r.id}`, r.title, `${r.kind_name} · ${r.date}`)))
        + sec('공지', (nts || []).filter(n => Date.parse(n.t) <= now && hit(n.title + ' ' + n.body)).map(n => link(`#/company?tab=notice&d=${n.t.slice(0, 10)}&n=${encodeURIComponent(n.t + n.title)}`, n.title.replace(/^\[[^\]]+\]\s*/, ''), `${n.t.slice(5, 10).replace('-', '.')} · ${n.body.slice(0, 50)}`)))
        + sec('사규', (rules?.books || []).flatMap(b => b.chapters.flatMap(c => c.articles.filter(a => hit(a.join(' '))).map(a => link(`#/rules?a=${encodeURIComponent(b.id + '~' + a[0])}`, `${b.name} ${a[0]}`, a[1].slice(0, 60))))));
      const words = [...new Set(W.flatMap(kin))].slice(0, 6); return [all(exact), all(near), words.length ? `<div class="chips" style="margin:4px 0 8px"><span class="small muted">연관</span>${words.map(x => `<button data-hint="${esc(x)}">${esc(x)}</button>`).join('')}</div>` : '']; };
    const run = async () => {
      const l = await searchStaff(i.value), v = i.value.trim(), [more, rel, words] = v ? await others(v) : ['', '', '']; if (v !== i.value.trim()) return;
      const S = await staff(), mine = [...S.values()].filter(s => fav.has(s.id));
      out.innerHTML = !v ? `<h3 class="ph">관심 직원 ${mine.length}</h3>` + (mine.map(s => `<button class="sr-row" data-staff="${s.id}">${face(s)}<span><b>${esc(s.title)}</b> <span class="num faint small">${esc(s.name)}</span></span></button>`).join('') || '<p class="small muted">프로필에서 ☆을 누르면 여기에 모입니다.</p>')
        : l.length || more || rel ? words + more + (l.length ? `<h3 class="ph">직원 ${l.length}</h3>` : '') + l.slice(0, 40).map(({ s, hit }) => `<button class="sr-row" data-staff="${s.id}">${face(s)}<span><b>${esc(s.title)}</b> <span class="num faint small">${esc(s.name)}</span><br><span class="small muted">${esc(s.edu[0].school)} · ${esc(s.career)}${hit.length ? ' · ' + hit.slice(0, 3).map(k => `<mark>${esc(k)}</mark>`).join(' ') : ''}</span></span></button>`).join('') + (rel ? `<h3 class="sec" style="margin-top:22px">연관 추천</h3>${rel}` : '')
        : `<div class="empty"><b>"${esc(v)}"에 맞는 것이 없습니다</b>다른 낱말로 찾아 보세요.</div>`;
    };
    out.addEventListener('click', async e => { const b = e.target.closest('[data-vid]'), h = e.target.closest('[data-hint]'); if (h) { i.value = h.dataset.hint; return run(); } if (!b) return;
      const x = vids[+b.dataset.vid], f = await api(`events/${x.t.slice(0, 10)}.json`).catch(() => null), ev = f?.demo.find(k => k.t === x.t && k.actor === x.by && k.type === x.type && k.dlg); if (ev) (await import('./meeting.js')).playEvent(ev, await staff()); });
    out.addEventListener('click', e => { if (e.target.closest('a.sr-row')?.getAttribute('href') === location.hash) dispatchEvent(new HashChangeEvent('hashchange')); }); // 보던 화면 안의 글을 골라도 그 글로 간다
    i.oninput = run; el.querySelectorAll('[data-hint]').forEach(b => b.onclick = () => { i.value = b.dataset.hint; run(); i.focus(); });
    run(); i.focus();
  });
}

const TEND = (v, a, b) => v > 0.25 ? a : v < -0.25 ? b : '중립';

// 이 회사에서 맡은 자리들. 인사 기록(track)에서 옮긴 날을 잇는다
const posts = s => {
  const T = s.track || [], out = [], ym = d => d.slice(0, 7).replace('-', '.'); let from = s.joined, now = T.find(k => k.from_title)?.from_title || T[0]?.to_title || s.title;
  for (const k of T) { if (/^선임/.test(k.kind)) { out.push({ a: k.date, b: null, t: k.kind, why: k.why, mark: 1 }); continue; }
    if (!k.to_title) continue; if (k.kind !== '채용') out.push({ a: from, b: k.date, t: now }); from = k.date; now = k.to_title; out.push({ mark: 1, a: k.date, t: k.kind, why: k.why }); }
  out.push({ a: from, b: null, t: s.title, now: 1 });
  return out.reverse().map(x => x.mark ? `<li class="cv-m"><span class="num">${ym(x.a)}</span><span class="small muted">${esc(x.t)}${x.why ? ` · ${esc(x.why)}` : ''}</span></li>` : `<li><span class="num">${ym(x.a)}~${x.b ? `<br>${ym(x.b)}` : ''}</span><span><b>AURUM</b><br>${esc(x.t)}${s.team && x.now ? ` · ${esc(s.team.name)}` : ''}</span></li>`).join('');
};
export async function openProfile(key) {
  const [id, at] = key.split('@');
  const S = at ? await staffAt(at) : await staff(), s = S.get(id); if (!s) return;
  const floors = await api('org/floors.json');
  const fl = floors.floors.find(f => f.rooms.some(r => r.id === s.room));
  const room = fl?.rooms.find(r => r.id === s.room);
  const track = await api('track/summary.json').catch(() => null);
  const soc = await api('society/people.json').catch(() => null);
  const rel = s.rel, n = x => S.get(x);
  const line = (lab, ids) => ids.filter(Boolean).length ? `<dt>${lab}</dt><dd>${ids.filter(Boolean).map(x => who(n(x))).join(' ')}</dd>` : '';
  const tabs = {
    intro: `<p class="prof-bio">${esc(s.bio)}</p>
      <h3 class="ph">맡은 업무</h3><p>${(s.duties || s.keywords).map(k => `<button class="tag" data-kw="${esc(k)}">${esc(k)}</button>`).join(' ')}</p>
      ${s.cover.length ? `<h3 class="ph">담당 종목</h3><p>${s.cover.map(t => `<a class="tag gold" href="#/stock/${t}" data-close>${t}</a>`).join(' ')}</p>` : ''}
      <h3 class="ph">학력</h3><ul class="cv">${s.edu.map(e => `<li><span class="num">${e.year}</span><span><b>${esc(e.school)}</b><br>${esc([e.major, e.degree].filter(Boolean).join(' · '))}</span></li>`).join('')}</ul>
      <h3 class="ph">경력</h3><ul class="cv">${posts(s)}${s.career_list.slice().reverse().map(c => `<li><span class="num">${c.years}</span><span>${esc(c.org)}</span></li>`).join('')}</ul>
      ${s.awards.length ? `<h3 class="ph">자격·수상</h3><p>${s.awards.map(a => `<span class="tag gold">${esc(a)}</span>`).join(' ')}</p>` : ''}`,
    person: `<dl class="kv2"><dt>성격</dt><dd>${s.personality.map(esc).join(' · ')}</dd><dt>일하는 방식</dt><dd>${esc(s.work_style)}</dd><dt>강점</dt><dd>${esc(s.strength)}</dd><dt>약점</dt><dd>${esc(s.weakness)}</dd>
      <dt>취미</dt><dd>${s.hobby.map(esc).join(' · ')}</dd><dt>말버릇</dt><dd>${esc(s.quirk)}</dd>${s.in_team ? `<dt>팀에서는</dt><dd>${esc(s.in_team)}</dd>` : ''}<dt>자부심</dt><dd>${esc(s.pride)}</dd>
      <dt>분석 성향</dt><dd>${TEND(s.tendency.optimism, '낙관', '비관')} · ${TEND(s.tendency.trend, '추세', '역발상')}</dd></dl>
      ${[['위험 선호', s.tendency.risk], ['확신', s.tendency.conviction], ['낙관', (s.tendency.optimism + 1) / 2], ['추세 추종', (s.tendency.trend + 1) / 2]].map(([l, v]) => `<div class="tend"><span>${l}</span><div class="pbar"><i style="width:${Math.round(v * 100)}%"></i></div><span class="num">${Math.round(v * 100)}</span></div>`).join('')}`,
    score: (() => {
      const rows = (track?.backtest.by_ticker || []).filter(r => s.cover.includes(r.ticker));
      return `
      ${rows.length ? `<table class="t"><tr><th>종목</th><th class="n">표본</th><th class="n">방향 적중</th><th class="n">목표가 ±10% 안</th><th class="n">스킬</th></tr>
      ${rows.filter(r => r.n).map(r => `<tr class="click" onclick="navigator.standalone?location.replace('#/track?ticker=${r.ticker}'):location.hash='#/track?ticker=${r.ticker}'"><td>${esc(r.name)}</td><td class="n">${r.n}</td><td class="n">${r.hit}%</td><td class="n">${Math.round(r.near10)}%</td><td class="n">${r.skill?.toFixed(3)}</td></tr>`).join('')}</table>` : '<div class="empty">담당 종목 성적 없음</div>'}
      <p class="small" style="margin-top:14px">실질 파워 <b class="num" style="font-size:18px;color:var(--acc2)">${s.power}</b>${s.power_parts ? `<br><span class="muted">${Object.entries(s.power_parts).filter(([k, v]) => k !== '포상' || v).map(([k, v]) => `${k} ${k === '포상' ? '+' : ''}${v}`).join(' · ')}</span>` : ''}</p>`;
    })(),
    rel: (() => {
      const P = soc?.people?.[id], TIE = c => /경쟁|겨루/.test(c.tie || '') ? ` <span class="tag ${/친하/.test(c.tie) ? 'green' : /껄끄/.test(c.tie) ? 'red' : 'gold'}">${esc(c.tie)}</span>` : '';
      const bar = (v, cls) => `<div class="pbar ${cls}" style="width:110px;display:inline-block;vertical-align:middle"><i style="width:${Math.round(v)}%"></i></div> <span class="num small">${Math.round(v)}</span>`;
      const sim = P ? `${P.intent ? `<h3 class="ph">오늘의 생각</h3><blockquote class="pride">${esc(P.intent)}</blockquote>` : ''}<h3 class="ph">평판 <span class="tag demo">시뮬레이션</span></h3><p>${esc(P.reputation)}</p>
        <div class="tend"><span>기분</span><div class="pbar"><i style="width:${Math.round(P.mood * 100)}%"></i></div><span class="num">${Math.round(P.mood * 100)}</span></div>
        <div class="tend"><span>스트레스</span><div class="pbar warn"><i style="width:${Math.round(P.stress * 100)}%"></i></div><span class="num">${Math.round(P.stress * 100)}</span></div>
        <div class="tend"><span>시장 관점</span><div class="pbar"><i style="width:${Math.round((P.view + 1) * 50)}%"></i></div><span class="num">${P.view > .15 ? '낙관' : P.view < -.15 ? '신중' : '중립'}</span></div>
        ${P.ot != null ? `<p class="small muted">이번 달 야근 ${P.ot ? `${Math.floor(P.ot / 60) ? Math.floor(P.ot / 60) + '시간 ' : ''}${P.ot % 60}분` : '없음'} · 남은 연차 ${P.leave}일</p>` : ''}
        ${P.skill?.length ? `<h3 class="ph">교육에서 익힌 것</h3>${P.skill.map(([k, v]) => `<div class="tend"><span>${esc(k)}</span><div class="pbar"><i style="width:${v}%"></i></div><span class="num">${v}</span></div>`).join('')}` : ''}
        <h3 class="ph">가까운 동료 (친밀도)</h3>${P.close.length ? `<ul class="rel-ul">${P.close.map(c => `<li>${who(n(c.id))} ${bar(c.aff, '')}${TIE(c)}${c.why ? `<button class="why" data-pair="${c.id}">최근: ${esc(c.why)} ›</button>` : ''}</li>`).join('')}</ul>` : '<p class="small muted">아직 없음</p>'}
        <h3 class="ph">경쟁 관계 (경쟁심)</h3>${P.rivals.length ? `<ul class="rel-ul">${P.rivals.map(c => `<li>${who(n(c.id))} ${bar(c.riv, 'down')}${TIE(c)}${c.why ? `<button class="why" data-pair="${c.id}">최근: ${esc(c.why)} ›</button>` : ''}</li>`).join('')}</ul>` : '<p class="small muted">뚜렷한 경쟁 상대 없음</p>'}` : '';
      return `${sim}<h3 class="ph">조직상 관계</h3><dl class="kv2">${line('사수', [rel.mentor])}${line('부사수·어시스턴트', rel.mentees)}${line('지정 경쟁 상대', [rel.rival])}${line('협의 동료', rel.collab)}</dl>`;
    })(),
    log: '<div class="empty">불러오는 중</div>',
  };
  openModal(`
    <div class="prof-top">
      <div class="prof-fig"><img alt="${esc(s.title)} 전신" id="prof-img" src="${portrait(s.look, s.pid || s.id, { full: true, mood: moodNow(s.id) })}"></div>
      <div><div class="eyebrow">${esc(s.dept)} · ${esc(s.rank)}</div>
        <h2 class="ttl">${esc(s.title)} <button id="fav" class="fav ${fav.has(id) ? 'on' : ''}" aria-pressed="${fav.has(id)}" aria-label="관심 직원">${fav.has(id) ? '★' : '☆'}</button></h2><div class="nm">${esc(s.name)}${s.new ? ' <span class="tag green">신규 채용</span>' : ''}</div>
        <dl class="kv2">${s.age ? `<dt>나이</dt><dd>${s.age}세</dd>` : ''}<dt>자리</dt><dd>${fl ? `${fl.id} ${esc(room?.name || '')}` : '—'}</dd><dt>출신</dt><dd>${esc(s.edu[0].school)} · ${esc(s.career)}</dd></dl></div>
    </div>
    <div class="tabs" role="tablist">${[['intro', '이력'], ['person', '성격'], ['score', '성적'], ['rel', '관계·평판'], ['msg', '메신저'], ['log', '행적']].map(([k, l], i) => `<button data-t="${k}" class="${i ? '' : 'on'}">${l}</button>`).join('')}</div>
    <div class="sheet-body" id="prof-body">${tabs.intro}</div>
    <div class="actions">${s.cover.length ? `<a class="btn" href="#/stock/${s.cover[0]}" data-close>담당 종목 보기</a>` : ''}${fl ? `<a class="btn ghost" href="#/floor/${fl.id}?hl=${s.id}" data-close>자리로 가기</a>` : ''}</div>`, sheet => {
    sheet.addEventListener('click', async e => { const b = e.target.closest('[data-pair]'); if (!b) return; // 두 사람 사이에 있었던 일과 결재 성과
      const o = b.dataset.pair, days = (await api('events/index.json').catch(() => [])).slice(-7), cnt = { [id]: [0, 0], [o]: [0, 0] }, met = [];
      for (const d of days) { const X = await api(`events/${d}.json`).catch(() => null); if (!X) continue;
        for (const v of [...X.real, ...X.demo]) { if (v.type === 'approve' && cnt[v.target]) cnt[v.target][0]++; if (v.type === 'reject' && cnt[v.target]) cnt[v.target][1]++; const g = [v.actor, v.target, ...(v.with || [])]; if (g.includes(id) && g.includes(o) && ['consult', 'coffee', 'lunch', 'dinner', 'report', 'praise', 'reprimand'].includes(v.type)) met.push(v); } }
      const row = i => { const [a, z] = cnt[i], t = a + z; return `<tr><td>${esc(n(i)?.title)}</td><td class="n">${a}</td><td class="n">${z}</td><td class="n">${t ? Math.round(a / t * 100) + '%' : '—'}</td></tr>`; };
      popover(`<div class="eyebrow">최근 7일 · ${esc(b.textContent)}</div><table class="t"><tr><th>직원</th><th class="n">결재 통과</th><th class="n">반려</th><th class="n">통과율</th></tr>${row(id)}${row(o)}</table>
        <h3 class="ph">둘 사이에 있었던 일</h3>${met.length ? `<ul class="nl">${met.slice(-6).reverse().map(v => `<li><span class="num faint small">${kstTime(v.t)}</span> <b class="small">${KIND[v.type] || ''}</b> ${esc(v.text)}</li>`).join('')}</ul>` : '<p class="small muted">최근 7일 동안 직접 마주한 기록이 없습니다.</p>'}`, e.clientX, e.clientY); });
    sheet.addEventListener('click', e => { const k = e.target.closest('[data-kw]'); if (k) openSearch(k.dataset.kw); });
    sheet.querySelector('#fav').onclick = e => { const on = fav.toggle(id), b = e.currentTarget; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); b.textContent = on ? '★' : '☆'; };
    const img = sheet.querySelector('#prof-img'); let last = moodNow(id); // 열어 둔 사이 표정이 바뀌면 프로필도 따라 바뀐다
    const sync = setInterval(() => { if (!img.isConnected) return clearInterval(sync); const m = moodNow(id); if (m !== last) { last = m; img.src = portrait(s.look, s.pid || s.id, { full: true, mood: m }); } }, 500);
    sheet.querySelectorAll('[data-t]').forEach(b => b.onclick = async () => {
      sheet.querySelectorAll('[data-t]').forEach(x => x.classList.toggle('on', x === b));
      const body = sheet.querySelector('#prof-body');
      body.innerHTML = tabs[b.dataset.t];
      if (b.dataset.t === 'msg') { // 이 사람이 최근 7일 사내 메신저에서 나눈 대화 (지나간 시각만)
        body.innerHTML = '<p class="muted">불러오는 중</p>';
        const days = (await api('society/index.json').catch(() => [])).slice(-7).reverse(), out = [];
        for (const d of days) { const X = await api(`society/${d}.json`).catch(() => null); if (!X) continue;
          const cut = X.live ? `${d}T${X.as_of}` : '9999';
          out.push(...X.messenger.filter(m => m.t.slice(0, 16) <= cut)); }
        messenger(body, roomsOf(out, id), S, id);
      }
      if (b.dataset.t === 'log') {
        const ev = await history(id);
        body.innerHTML = ev.length ? `<table class="t">${ev.map(({ e }, k) => `<tr class="click" data-k="${k}"><td class="num faint" style="white-space:nowrap">${kstTime(e.t)}</td><td><b class="small">${KIND[e.type] || ''}</b> ${esc(e.text)} ${e.demo ? '<span class="tag demo">시뮬레이션</span>' : '<span class="tag green">실제</span>'}</td></tr>`).join('')}</table>` : '<div class="empty">최근 행적 없음</div>';
        body.querySelectorAll('tr[data-k]').forEach(tr => tr.onclick = ev2 => { const { e, all } = ev[+tr.dataset.k]; popover(process(e, all, S), ev2.clientX, ev2.clientY); });
      }
    });
  });
}

// 화면 오른쪽 아래에 두는 현재 날짜·시각 (KST)
export const nowLabel = () => { const d = new Date(new Date().toLocaleString('en-US', { timeZone: 'Asia/Seoul' }));
  return `${d.getFullYear()}.${d.getMonth() + 1}.${d.getDate()} (${'일월화수목금토'[d.getDay()]}) ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')} KST`; };

// 사내 메신저: 왼쪽은 대화방 목록, 오른쪽은 대화창. '쪽지'는 제목이 있는, 조금 더 격식 있는 글이다.
// me 를 주면 그 사람의 메신저로 보인다 (자기 말이 오른쪽). 휴대폰에서는 목록 → 대화창으로 들어간다
// 아이폰 홈 화면 앱: 가장자리에서 옆으로 밀면 iOS가 이전·다음 화면으로 넘겨 버린다. 방문 기록을 쌓지 않으면 넘길 화면이 없다. 지나온 화면은 HOPS 에 스스로 적어 뒤로 단추가 쓴다
export const HOPS = navigator.standalone === true ? [location.hash] : null;
export const PAGE = { set hash(h) { if (HOPS) location.replace(h); else location.hash = h; } };
export const BACK = { on: false }; // 뒤로 돌아온 참인가 (app.js 가 알려 준다)
export const MSGR = new Map(); // 화면마다 보던 쪽지와 대화방, 목록의 자리
// 첨부의 주소: 결재 탭이나 산출물 탭으로 가는 것은 그 문서까지 짚는다
const attHref = a => /tab=(sign|work)/.test(a.href) && !/doc=/.test(a.href) ? `${a.href}&doc=${encodeURIComponent(a.name.replace(/ (검토 자료|\([^()]*\))$/, ''))}` : a.href;
export function messenger(el, M, S, me = null) {
  const at = el.closest('.sheet') ? null : location.hash, st = { mode: 'dm', room: null, ...(BACK.on && at ? MSGR.get(at) : {}) }, ids = m => m.ch.startsWith('dm:') ? m.ch.slice(3).split('|') : [];
  const call = (i, by) => { const s = S.get(i); return !s ? i : s.dept === 'HR' && (!by || S.get(by)?.dept === 'HR') ? s.name.split(' ')[0] + '님' : s.title; };
  const day = t => `${+t.slice(5, 7)}월 ${+t.slice(8, 10)}일`;
  const sorted = M.slice().sort((a, b) => a.t.localeCompare(b.t)), memos = sorted.filter(m => m.kind === 'memo').reverse();
  const rooms = new Map(); for (const m of sorted) if (m.kind !== 'memo') { if (!rooms.has(m.ch)) rooms.set(m.ch, []); rooms.get(m.ch).push(m); }
  const list = [...rooms.entries()].sort((a, b) => b[1].at(-1).t.localeCompare(a[1].at(-1).t));
  const mem = ms => ms.find(m => m.members)?.members || [...new Set(ms.map(m => m.from))]; // 단체방 참여자 (말하지 않은 사람도)
  const title = (ch, ms) => { if (!ch.startsWith('grp:')) return ch.slice(3).split('|').filter(i => i !== me).map(i => call(i, me)).join(', '); const [kind, host] = ch.slice(4).split(/-(.+)/); return `${S.get(host) ? `${call(host)}의 ${kind} 약속` : kind} · ${mem(ms).length}명`; };
  const _old = (ch, ms) => ch.startsWith('grp:') ? '' : ch.slice(3).split('|').filter(i => i !== me).map(i => call(i, me)).join(', ');
  const pics = (ch, ms) => (ch.startsWith('grp:') ? mem(ms) : ch.slice(3).split('|').filter(i => i !== me)).slice(0, 2).map(i => face(S.get(i))).join('');
  const draw = () => {
    const memo = st.mode === 'memo';
    const left = memo ? memos.map((m, i) => `<li><button data-r="${i}" class="${st.room === String(i) ? 'on' : ''}"><span class="ms-pic">${face(S.get(m.from))}</span><span class="ms-row"><b>${esc(m.title)}</b><time>${day(m.t)}</time><em>${esc(call(m.from))} → ${esc(call(m.to))}${m.cc ? ` 외 참조 ${m.cc.length}` : ''}${m.att ? ' · 첨부' : ''}</em></span></button></li>`)
      : list.map(([ch, ms]) => `<li><button data-r="${esc(ch)}" class="${st.room === ch ? 'on' : ''}"><span class="ms-pic">${pics(ch, ms)}</span><span class="ms-row"><b>${esc(title(ch, ms))}</b><time>${day(ms.at(-1).t)}</time><em>${esc(ms.at(-1).text)}</em></span></button></li>`);
    let right = `<p class="ms-none">${memo ? '쪽지를' : '대화방을'} 고르세요.</p>`;
    if (memo && st.room != null) { const m = memos[+st.room];
      // 답장이 오간 쪽지는 메일처럼: 맨 위에 이 쪽지, 그 아래로 구분선과 함께 앞서 오간 쪽지를 최근 것부터
      const base = t => t.replace(/^(Re: )+/, ''), pair = x => [x.from, x.to].sort().join('|');
      // 답장(Re:)일 때만 앞선 쪽지를 잇는다: 그 이야기를 처음 꺼낸 쪽지까지. 제목만 같은 다른 건은 따로 둔다
      const same = memos.filter(x => x !== m && x.t < m.t && pair(x) === pair(m) && base(x.title) === base(m.title) && Date.parse(m.t) - Date.parse(x.t) < 3 * 864e5).sort((a, b) => b.t.localeCompare(a.t)), cut = same.findIndex(x => !x.title.startsWith('Re: '));
      const prev = m.title.startsWith('Re: ') ? same.slice(0, cut < 0 ? same.length : cut + 1) : [];
      const who = i => `<button class="facebtn" data-staff="${i}">${face(S.get(i))}<span>${esc(call(i))}</span></button>`;
      right = `<header><button class="ms-back" aria-label="목록으로">◀</button><b>쪽지</b></header><article class="memo"><h4>${esc(m.title)}</h4><dl><dt class="fr">보낸 사람</dt><dd>${who(m.from)}</dd><dt class="to">받는 사람</dt><dd>${who(m.to)}</dd>${m.cc ? `<dt class="cc">참조</dt><dd class="ccs">${m.cc.map(who).join('')}</dd>` : ''}<dt>보낸 때</dt><dd>${day(m.t)} ${kstTime(m.t).slice(-5)}</dd></dl><p>${esc(m.text)}</p>
        ${m.att ? `<div class="memo-att">${m.att.map(a => `<a href="${esc(attHref(a))}" data-close><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 12.5l6.5-6.5a3 3 0 0 1 4.2 4.2l-8.6 8.6a5 5 0 0 1-7-7l8.2-8.2"/></svg><span>${esc(a.name)}</span></a>`).join('')}</div>` : ''}
        ${m.fw ? `<div class="memo-q"><div class="memo-sep">──────── 전달된 쪽지 ────────</div><dl><dt class="fr">보낸 사람</dt><dd>${esc(call(m.fw.from))}</dd><dt class="to">받는 사람</dt><dd>${esc(call(m.fw.to))}</dd><dt>보낸 때</dt><dd>${day(m.fw.t)} ${kstTime(m.fw.t).slice(-5)}</dd><dt>제목</dt><dd>${esc(m.fw.title)}</dd></dl><p>${esc(m.fw.text)}</p></div>` : ''}
        ${prev.map(x => `<div class="memo-q"><div class="memo-sep">──────── 앞선 쪽지 ────────</div><dl><dt class="fr">보낸 사람</dt><dd>${esc(call(x.from))}</dd><dt class="to">받는 사람</dt><dd>${esc(call(x.to))}</dd><dt>보낸 때</dt><dd>${day(x.t)} ${kstTime(x.t).slice(-5)}</dd><dt>제목</dt><dd>${esc(x.title)}</dd></dl><p>${esc(x.text)}</p></div>`).join('')}</article>`; }
    else if (!memo && rooms.has(st.room)) { const ms = rooms.get(st.room), right_ = me || (st.room.startsWith('dm:') ? st.room.slice(3).split('|')[1] : ms[0].from); let d = '', who_ = '';
      right = `<header><button class="ms-back" aria-label="목록으로">◀</button><b>${esc(title(st.room, ms))}</b></header>${st.room.startsWith('grp:') ? `<div class="ms-mem"><span class="faint">참여자</span>${mem(ms).filter(i => S.get(i)).map(i => `<button class="facebtn" data-staff="${i}">${face(S.get(i))}<span>${esc(call(i))}</span></button>`).join('')}</div>` : ''}<div class="ms-log">${ms.map(m => { const nd = day(m.t), brk = nd !== d, same = !brk && who_ === m.from, mine = m.from === right_; d = nd; who_ = m.from;
        return `${brk ? `<div class="ms-day"><span>${nd}</span></div>` : ''}<div class="ms-b ${mine ? 'r' : 'l'} ${same ? 'same' : ''}">${mine ? '' : same ? '<span class="ms-gap"></span>' : `<button class="facebtn" data-staff="${m.from}" aria-label="${esc(call(m.from))} 프로필">${face(S.get(m.from))}</button>`}<div>${same || (mine && me) ? '' : `<small>${esc(call(m.from, me))}</small>`}<p>${esc(m.text)}</p><time>${kstTime(m.t)}</time></div></div>`; }).join('')}</div>`; }
    el.innerHTML = `<div class="ms ${st.room != null ? 'open' : ''}"><div class="ms-side"><div class="ms-tabs"><button data-m="dm" class="${memo ? '' : 'on'}">대화 ${list.length}</button><button data-m="memo" class="${memo ? 'on' : ''}">쪽지 ${memos.length}</button></div><ul>${left.join('') || `<li class="ms-none">${memo ? '오간 쪽지가 없습니다.' : '나눈 대화가 없습니다.'}</li>`}</ul></div><section class="ms-main">${right}</section></div>`;
    el.querySelectorAll('[data-m]').forEach(b => b.onclick = () => { st.mode = b.dataset.m; st.room = null; st.side = st.memoY = 0; draw(); });
    el.querySelectorAll('[data-r]').forEach(b => b.onclick = () => { const y = el.querySelector('.ms-side ul').scrollTop; st.room = b.dataset.r; st.memoY = 0; draw(); el.querySelector('.ms-side ul').scrollTop = y; });
    const back = el.querySelector('.ms-back'); if (back) back.onclick = () => { st.room = null; draw(); };
    const lg = el.querySelector('.ms-log'); if (lg) lg.scrollTop = lg.scrollHeight;
    const ul = el.querySelector('.ms-side ul'), mm = el.querySelector('.memo'); if (st.side) ul.scrollTop = st.side; if (mm && st.memoY) mm.scrollTop = st.memoY;
    if (at) { const keep = () => MSGR.set(at, { ...st, side: ul.scrollTop || st.side || 0, memoY: mm ? mm.scrollTop : 0 }); keep(); ul.onscroll = () => { st.side = ul.scrollTop; keep(); }; if (mm) mm.onscroll = keep; }
  };
  if (list.length && window.innerWidth > 760 && st.room == null) st.room = list[0][0];
  draw();
}

// 보는 사람이 남기는 공감과 댓글. shortcut: 정적 사이트라 이 기기에만 저장된다. 모두가 함께 보게 하려면 저장 서버가 필요하다
// 공감과 댓글은 사내 직원들이 한다 (보는 사람이 쓰는 칸이 아니다). 그 수만 보여 준다
export function reactions(root) {
  root.querySelectorAll('[data-react]').forEach(el => { const l = el.dataset.likes, c = el.dataset.comments; el.innerHTML = l != null ? `<div class="rx"><span>공감 ${+l}</span>${+c ? `<button aria-expanded="false">댓글 ${+c}</button>` : ''}</div>` : '';
    const cm = el.previousElementSibling, b = el.querySelector('button'); if (!b || !cm?.classList.contains('cm')) return; cm.hidden = true; el.after(cm); b.onclick = () => { cm.hidden = !cm.hidden; b.setAttribute('aria-expanded', !cm.hidden); }; });
}

// 결재 도장에 새길 글자: 각자 맡은 역할. 개인 리포트는 과장이 전결한다. 예전 리포트의 단계 이름도 같은 역할로 읽는다
export const roleOf = (step, kind) => /전결/.test(step) ? '전결' : /퇴고/.test(step) ? '퇴고' : /수정/.test(step) && !/과장/.test(step) ? '수정' : /협조|컴플라이언스/.test(step) ? '협조' : /과장/.test(step) && kind === 'personal' ? '전결'
  : /결재|최종|총괄 확정|상급자 확정/.test(step) ? '결재' : /검토/.test(step) ? '검토' : '기안';
// 보고 절차 기록: 단계마다 누가 언제 처리했고, 어떤 말과 의견이 오갔고, 문장이 어떻게 바뀌었는지
export function signLog(d, S) {
  const st = d.steps || d.approval || [], au = d.author, name = i => S.get(i)?.title || i, rv = d.reviewer || st.find(x => /검토/.test(x.step))?.who;
  const said = (w, s) => name({ author: au, reviewer: rv, partner: s.step === '협조' ? s.who : 'comp_1', approver: s.who }[w] || s.who);
  const style = (d.coach || []).filter((c, i, a) => S.get(c.boss) && a.findIndex(x => x.boss === c.boss) === i).map(c => `<p class="sl-n" style="margin:10px 16px 0"><b>${esc(name(c.boss))}</b> ${esc(c.looks_for)}.${c.past?.length ? ` 작성자가 기억해 둔 지난 지적 ${c.past.length}가지.` : ''}</p>`).join('');
  return `${style}${(d.slipped || []).map(x => `<p class="small muted">${kstTime(x.from)} 발행이 ${esc(x.step)} 지연으로 ${kstTime(x.to)}로 미뤄졌습니다.</p>`).join('')}<ol class="sl">${st.map(s => `<li><div class="sl-h"><b class="sl-r ${s.result === '반려' ? 'no' : ''}">${roleOf(s.step, d.kind)}</b>${who(S.get(s.who))}<span class="muted small">${s.at ? kstTime(s.at) : ''} ${esc(s.result === roleOf(s.step, d.kind) ? '' : s.result)}${s.by === 'rule' ? ' · 규칙 대행' : ''}</span></div>
    ${s.talk?.length ? `<ul class="sl-t">${s.talk.map(([w, x]) => `<li><b>${esc(said(w, s))}</b> ${esc(x)}</li>`).join('')}</ul>` : ''}
    ${s.opinions?.length ? `<div class="sl-b"><h5>검토 의견</h5><ol>${s.opinions.map(o => `<li>${esc(o.text)}${o.target ? `<q>${esc(o.target)}</q>` : ''}</li>`).join('')}</ol></div>` : ''}
    ${s.changes?.length ? `<div class="sl-b"><h5>고친 곳</h5>${s.changes.map(c => `<div class="sl-c">${c.before ? `<del>${esc(c.before)}</del>` : ''}${c.after ? `<ins>${esc(c.after)}</ins>` : ''}<small>${esc(c.why)}</small></div>`).join('')}</div>` : ''}
    ${s.note ? `<p class="sl-n">${esc(whole(s.note))}</p>` : ''}</li>`).join('')}
    ${d.stage && d.stage !== '반려' ? `<li class="wait"><div class="sl-h"><b class="sl-r off">${esc(d.stage)}</b>${who(S.get(d.next))}<span class="muted small">${d.away ? `자리에 없어 대기 중 (${kstTime(d.away)} 이후)` : d.stage === '발행' ? `결재를 마치고 정규 발행을 기다리는 중 (${kstTime(d.plan[d.stage])})` : Date.parse(d.plan[d.stage]) < Date.now() - 3e5 ? `쓰는 중${d.late?.[d.stage] ? ` (늦어도 ${kstTime(d.late[d.stage])})` : ''}` : `차례를 기다리는 중 (예정 ${kstTime(d.plan[d.stage])})`}</span></div></li>` : ''}</ol>`;
}

// 긴 목록은 갈래로 묶어 접어 둔다. order: 먼저 보일 갈래의 차례
export const groupAcc = (L, key, row, order = [], inside = {}) => { const M = new Map(); L.forEach((x, i) => { const k = key(x); (M.get(k) || M.set(k, []).get(k)).push([x, i]); }); // inside: 그 갈래를 한 번 더 나누는 법
  const at = k => order.includes(k) ? order.indexOf(k) : 99; return [...M].sort((a, b) => at(a[0]) - at(b[0])).map(([k, l], i) => `<details class="acc grp" ${i ? '' : 'open'}><summary><b>${esc(k)}</b><span class="tag">${l.length}건</span></summary><div class="grp-b">${inside[k] ? inside[k](l.map(x => x[0])) : l.map(x => row(...x)).join('')}</div></details>`).join(''); };
// 종목 노트는 과별로 묶는다. uni: 종목과 데스크 자료
export const byDesk = (L, uni, row) => { const nm = Object.fromEntries(uni.desks.map(d => [d.id, d.name + '과'])), of = Object.fromEntries([...uni.stocks, ...(uni.removed || [])].map(s => [s.ticker, nm[s.desk]])); return groupAcc(L, r => of[r.tickers?.[0]] || of[(r.id.match(/^note-([a-z0-9.]+)-/)?.[1] || '').toUpperCase()] || '그 밖', row, uni.desks.map(d => nm[d.id])); };
// 결재 도장 줄: 검토, 협조, 결재를 마친 사람의 도장
export const seals = (d, S) => { const L = (d.steps || d.approval || []).filter(s => /검토|협조|결재/.test(roleOf(s.step, d.kind)) && S.get(s.who) && !/보완 요청|미가동/.test(s.result)); return L.length ? `<div class="stamps">${L.map(s => `<div class="stamp"><div class="seal ok">${s.result === '반려' ? '반려' : roleOf(s.step, d.kind)}${face(S.get(s.who))}</div>${esc(S.get(s.who).title)}</div>`).join('')}</div>` : ''; };
const whole = s => /[.?!…다요]$/.test(s.trim()) ? s : s.replace(/(?<=[.?!])\s[^.?!]*$/, ''); // 중간에서 끊긴 옛 기록은 끝난 문장까지만 보인다

// 아코디언: 하나를 열면 같은 목록에서 열려 있던 것은 닫힌다. 위쪽이 접히면서 누른 제목이 화면 밖으로 밀리지 않게 자리를 맞춘다
document.addEventListener('click', e => {
  const sm = e.target.closest('summary'), d = sm?.parentElement; if (!d?.matches('details.acc') || d.open || e.target.closest('button, a')) return;
  const on = [...d.parentElement.children].filter(x => x !== d && x.matches('details.acc[open]')); if (!on.length) return;
  const y = sm.getBoundingClientRect().top; on.forEach(x => { x.open = false; });
  requestAnimationFrame(() => { const box = d.closest('.sheet'), dy = sm.getBoundingClientRect().top - y; if (box) box.scrollTop += dy; else pager().scrollTop += dy; });
});

// ---------------- 사이트 안 접수 ----------------
// 이 사이트는 글을 저장할 서버가 없다. 오너가 자기 기기에 접수용 토큰(이 저장소의 이슈 쓰기만 되는 것)을 한 번 넣어 두면 여기서 바로 접수한다.
// 토큰은 그 기기의 브라우저에만 남고 저장소에는 올라가지 않는다 (업무지침 제16조의 오너 승인 예외).
const TK = 'aurum_desk_token', NEW_TOKEN = 'https://github.com/settings/personal-access-tokens/new?' + new URLSearchParams({ name: 'AURUM 접수', description: 'AURUM 사이트 안에서 종목 요청, 질의, 승인을 접수한다', target_name: 'anduli0', expires_in: '90', issues: 'write' });
export async function fileIssue(box, it, tk) {
  try { tk = tk || localStorage.getItem(TK); } catch { }
  if (!tk) {
    box.innerHTML = `<form class="tok"><b>처음 한 번만 이 기기를 연결합니다</b><ol><li><a href="${NEW_TOKEN}" target="_blank" rel="noopener">접수용 토큰 만들기</a>를 열어, 저장소는 <b>aurum 하나만</b>, 권한은 <b>Issues: Read and write</b>로 만듭니다.</li><li>만든 토큰을 아래에 붙여 넣습니다.</li></ol>
      <div class="desk-f"><input type="password" name="tk" autocomplete="off" required placeholder="github_pat_…" aria-label="접수용 토큰"><button class="btn on">연결하고 접수</button></div><p class="small faint">토큰은 이 기기의 브라우저에만 저장됩니다. 지우려면 더보기 &gt; 오너 서한 아래의 '이 기기 연결 끊기'를 누릅니다.</p></form>`;
    box.querySelector('form').onsubmit = e => { e.preventDefault(); const v = new FormData(e.target).get('tk').trim(); if (!v) return; try { localStorage.setItem(TK, v); } catch { } fileIssue(box, it, v); };
    return false;
  }
  box.innerHTML = '<p class="small muted">접수하는 중</p>';
  const r = await fetch('https://api.github.com/repos/anduli0/aurum/issues', { method: 'POST', headers: { Authorization: `Bearer ${tk}`, Accept: 'application/vnd.github+json' }, body: JSON.stringify({ title: it.title, body: it.body || '', labels: [it.label] }) }).catch(() => null);
  if (r?.status === 201) { box.innerHTML = `<p class="tok-ok">접수했습니다. ${esc(it.done || '다음 갱신(약 5분) 때 반영됩니다.')}</p>`; return true; }
  if (r && [401, 403, 404].includes(r.status)) { try { localStorage.removeItem(TK); } catch { } box.innerHTML = '<p class="small" style="color:var(--dn)">토큰이 맞지 않거나 권한이 모자랍니다(저장소 aurum, Issues 쓰기). 다시 연결해 주세요.</p>'; return false; }
  box.innerHTML = '<p class="small" style="color:var(--dn)">접수하지 못했습니다. 연결 상태를 확인하고 다시 눌러 주세요.</p>'; return false;
}
export const deskLinked = () => { try { return !!localStorage.getItem(TK); } catch { return false; } };
export const deskUnlink = () => { try { localStorage.removeItem(TK); } catch { } };
