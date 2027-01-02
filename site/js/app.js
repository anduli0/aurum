import { PAGE, HOPS, api, esc, kstTime, hhmm, kstDate, price, arrow, pct, dirCls, closeModal, tip, openSearch, poll, REPO_URL, pager, BACK } from './util.js';
import { viewBuilding } from './building.js';
import { viewFloor } from './office.js';
import { viewCompany, viewWorld } from './company.js';
import { viewInvite, viewGate, allowed, viewGuide } from './letter.js';
import { viewStocks, viewStock, viewReports, viewReport, viewTrack, viewOrg, viewStatus, viewAbout, viewInquiry, viewRules, viewInbox, viewOwner, checkInbox } from './views.js';

const main = document.getElementById('main');

// 회사 소개·조직도·운영 현황·이용 가이드는 한 화면의 탭으로 모은다
const HUB = [['about', '소개', viewAbout], ['rules', '정관·내규', el => viewRules(el)], ['org', '조직도', viewOrg], ['status', '운영 현황', viewStatus], ['guide', '이용 가이드', viewGuide]];
async function hub(key) {
  main.innerHTML = `<div class="tabs hub" role="tablist">${HUB.map(([k, l]) => `<a href="#/${k}" class="${k === key ? 'on' : ''}">${l}</a>`).join('')}</div><div id="hub"></div>`;
  main.querySelector('.hub .on')?.scrollIntoView({ inline: 'center', block: 'nearest' });
  await HUB.find(x => x[0] === key)[2](main.querySelector('#hub'));
}

const routes = [
  [/^\/?$/, 'building', () => viewBuilding(main)],
  [/^\/floor\/([\w]+)$/, 'building', (m, q) => viewFloor(main, m[1], q)],
  [/^\/invite$/, 'invite', (m, q) => viewInvite(main, q)],
  [/^\/guide$/, 'about', () => hub('guide')],
  [/^\/letter$/, 'invite', (m, q) => viewInvite(main, q)],
  [/^\/company$/, 'company', (m, q) => viewCompany(main, q)],
  [/^\/world$/, 'building', (m, q) => viewWorld(main, q)],
  [/^\/stocks$/, 'stocks', () => viewStocks(main)],
  [/^\/stock\/([\w.]+)$/, 'stocks', m => viewStock(main, m[1].toUpperCase())],
  [/^\/reports$/, 'reports', () => viewReports(main)],
  [/^\/report\/([\w-]+)$/, 'reports', m => viewReport(main, m[1])],
  [/^\/track$/, 'track', (m, q) => viewTrack(main, q)],
  [/^\/rules$/, 'about', () => hub('rules')],
  [/^\/inbox$/, 'building', () => viewInbox(main)],
  [/^\/owner$/, 'about', () => viewOwner(main)],
  [/^\/inquiry\/(\d+)$/, 'building', m => viewInquiry(main, m[1])],
  [/^\/org$/, 'about', () => hub('org')],
  [/^\/status$/, 'about', () => hub('status')],
  [/^\/about$/, 'about', () => hub('about')],
];

async function route(again) {
  const keep = again === true; // 새 자료로 같은 화면을 다시 그릴 때: 보던 위치를 지킨다
  if (!keep) { closeModal(); tip(null); }
  const raw = location.hash.slice(1) || '/';
  const [path, qs] = raw.split('?');
  const q = new URLSearchParams(qs || '');
  if (!/^\/(invite|letter)$/.test(path)) { // 초대받은 사람만 들어온다
    const acc = await allowed();
    if (!acc.ok) return viewGate(main);
  }
  document.body.classList.remove('gated');
  for (const [re, nav, fn] of routes) {
    const m = path.match(re);
    if (!m) continue;
    document.body.classList.toggle('stage-view', /^\/(floor\/|$)/.test(path)); // 빌딩과 층 화면은 넓게 쓴다
    document.querySelectorAll('[data-nav]').forEach(a => a.classList.toggle('on', a.dataset.nav === nav));
    { const bar = document.querySelector('.tabbar'), more = bar.querySelector('#more'); more.classList.toggle('on', !bar.querySelector('a[data-nav].on')); // 더보기 안의 화면이면 더보기에 표시하고, 메뉴를 열면 그 화면에도 표시한다
      bar.querySelectorAll('.more-p a').forEach(a => a.classList.toggle('on', path === a.getAttribute('href').slice(1)));
      bar.querySelectorAll('.on').forEach(a => a.setAttribute('aria-current', 'page')); bar.querySelectorAll('[aria-current]:not(.on)').forEach(a => a.removeAttribute('aria-current')); }
    const pg = pager(), y = pg.scrollTop;
    if (!keep) { main.innerHTML = '<p class="muted" style="padding:40px 0">불러오는 중</p>'; pg.scrollTop = 0; }
    try { await fn(m, q); if (keep) pg.scrollTop = y; else if (nav === 'about') pg.scrollTop = 0; } /* 더보기에서 연 화면은 늘 맨 위부터 (휴대폰에서 밀리던 스크롤이 남는 일이 있다) */ catch (e) { console.error(e); main.innerHTML = `<div class="err"><b>화면을 그리지 못했습니다.</b> ${esc(e.message)}</div>`; }
    return;
  }
  main.innerHTML = '<div class="empty"><b>없는 화면입니다</b><a href="#/" style="color:var(--acc)">빌딩으로 돌아가기</a></div>';
}

async function chrome() {
  try {
    const [sm, qs] = await Promise.all([api('summary.json'), api('quotes.json')]);
    const lamp = document.getElementById('lamp');
    lamp.className = `lamp ${sm.publish.state}`;
    lamp.querySelector('span').innerHTML = esc(sm.publish.label).replace(/\d+:\d+/, '<b>$&</b>'); // 휴대폰에서는 시각만 보인다
    lamp.title = `${sm.publish.detail} · 운영 화면으로`;
    document.getElementById('tape-fix').textContent = `지연 시세 · 기준 ${kstTime(qs.as_of)} KST`;
    const item = q => `<a href="#/stock/${q.ticker}"><b>${q.ticker}</b>${price(q.price, q.currency)} <span class="${dirCls(q.chg)}">${arrow(q.chg)} ${pct(q.chg, 1)}</span></a>`;
    const row = qs.quotes.map(item).join('');
    document.getElementById('tape-track').innerHTML = row + row; // 끊김 없이 흐르도록 두 번
    document.getElementById('foot-time').textContent = `데이터 기준 ${kstDate(sm.generated_at)} ${hhmm(sm.generated_at)} KST`;
  } catch (e) {
    document.getElementById('lamp').className = 'lamp red';
    document.querySelector('#lamp span').textContent = '데이터 없음';
    document.getElementById('tape-fix').textContent = '시세를 불러오지 못했습니다';
  }
  const repo = document.getElementById('repo-link');
  if (REPO_URL) { repo.href = REPO_URL; repo.target = '_blank'; } else repo.textContent = '저장소 (개설 전)';
}

document.getElementById('find').onclick = () => openSearch();
addEventListener('click', e => e.target.closest('.tabs > *')?.scrollIntoView({ inline: 'center', block: 'nearest', behavior: 'smooth' })); // 한 줄로 밀어 보는 메뉴에서 고른 것을 가운데로
// 모바일: 하단 탭바의 '더보기'는 탭바에 없는 화면만 바로 위에 펼친다. 바깥을 누르면 닫힌다
const more = document.getElementById('more');
more.onclick = () => { const open = document.body.classList.toggle('menu-open'); more.setAttribute('aria-expanded', open); };
const shut = () => { document.body.classList.remove('menu-open'); more.setAttribute('aria-expanded', 'false'); };
window.addEventListener('hashchange', shut); document.addEventListener('click', e => { if (!e.target.closest('#more, #more-p') || e.target.closest('#more-p a')) shut(); });
document.addEventListener('keydown', e => { if (e.key === '/' && !/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) { e.preventDefault(); openSearch(); } });
// 뒤로 가기: 들어온 뒤 화면을 옮긴 적이 있으면 그 전 화면으로, 처음 연 화면이면 빌딩으로
{ const gb = document.getElementById('goback'); let depth = 0; const show = () => { gb.hidden = /^#?\/?$/.test(location.hash); };
  window.addEventListener('hashchange', () => { depth++; show(); }); show();
  gb.onclick = () => { if (HOPS) { HOPS.pop(); HOPS.back = true; location.replace(HOPS.at(-1) || '#/'); } else if (depth > 0 && history.length > 1) { depth = Math.max(0, depth - 2); history.back(); } else PAGE.hash = '#/'; }; }
// 긴 글을 읽다가도 뒤로 갈 수 있게, 뒤로 단추는 머리줄 바로 아래에 붙어 따라온다
{ const gb = document.getElementById('goback'); let y0 = 0; addEventListener('scroll', e => { const el = e.target === document ? pager() : e.target; if (el !== pager()) return; const y = el.scrollTop; if (Math.abs(y - y0) > 6) { gb.classList.toggle('away', y > y0 && y > 120); y0 = y; } }, { passive: true, capture: true }); addEventListener('hashchange', () => { gb.classList.remove('away'); y0 = 0; }); }
{ const top = document.querySelector('.top'), fit = () => document.documentElement.style.setProperty('--top-h', top.offsetHeight + 'px'); fit(); addEventListener('resize', fit); }
for (const k of ['gesturestart', 'gesturechange']) document.addEventListener(k, e => e.preventDefault(), { passive: false }); // 아이폰은 viewport 설정만으로는 확대를 막지 않는다
// 떠나기 전에 화면의 자리와 펼친 목록을 적어 두고, 뒤로 돌아오면 그대로 되살린다
const SPOTS = new Map(); let AT = location.hash, NTH = history.state?.n ?? 0; // 몇 번째 화면인지 방문 기록에 적어 둔다: 적힌 번호가 작아지면 뒤로 온 것이다
history.replaceState({ n: NTH }, '');
window.addEventListener('hashchange', () => {
  const was = AT, now = AT = location.hash; if (was === now) return;
  SPOTS.set(was, { y: pager().scrollTop, open: [...main.querySelectorAll('details')].map(d => d.open) });
  const n = history.state?.n, back = HOPS ? !!HOPS.back : n != null && n < NTH; if (HOPS) { if (!back) HOPS.push(now); HOPS.back = false; } NTH = n ?? NTH + 1; if (n == null) history.replaceState({ n: NTH }, '');
  BACK.on = back; if (!back) return;
  const s = SPOTS.get(now), t0 = Date.now(); if (!s) return;
  const put = () => { if (location.hash !== now || TOUCH > t0) return; const D = [...main.querySelectorAll('details')]; if (D.length === s.open.length) D.forEach((d, i) => { if (d.open !== s.open[i]) d.open = s.open[i]; }); pager().scrollTop = s.y; };
  for (const ms of [60, 200, 450, 900, 1500]) setTimeout(put, ms); setTimeout(() => { if (location.hash === now) BACK.on = false; }, 2500);
});
let TOUCH = 0; for (const e of ['pointerdown', 'wheel']) addEventListener(e, () => { TOUCH = Date.now(); }, { passive: true, capture: true });
window.addEventListener('hashchange', route);
if (HOPS) window.addEventListener('click', e => { const a = e.target.closest?.('a[href^="#"]'); if (!a || e.defaultPrevented || a.target) return; e.preventDefault(); PAGE.hash = a.getAttribute('href'); });
chrome();
route();
// 1분마다 새 자료 확인. 시세 띠는 바로, 종목·사내 화면은 20초 넘게 만지지 않았을 때 다시 그린다 (빌딩과 층은 각자 이어 그린다)
let touched = Date.now();
for (const e of ['pointerdown', 'keydown', 'wheel', 'touchmove']) window.addEventListener(e, () => { touched = Date.now(); }, { passive: true });
window.addEventListener('aurum:fresh', () => { chrome(); if (Date.now() - touched > 20000 && /^#\/(stocks|company)/.test(location.hash) && !document.querySelector('.sheet')) route(true); });
poll(); setInterval(poll, 60000);
setTimeout(checkInbox, 2500); window.addEventListener('aurum:fresh', () => setTimeout(checkInbox, 800)); // 새 회신이 오면 봉투가 뜬다
document.addEventListener('visibilitychange', poll);
// 펼친 목록은 다른 곳을 누르면 닫힌다
document.addEventListener('click', e => { for (const d of document.querySelectorAll('details#bsa[open]')) if (!d.contains(e.target)) d.open = false; });
