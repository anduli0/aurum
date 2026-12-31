import { api, esc, kstTime, kstDate, price, arrow, pct, dirCls, closeModal, tip, openSearch, REPO_URL } from './util.js';
import { viewBuilding } from './building.js';
import { viewFloor } from './office.js';
import { viewCompany, viewWorld } from './company.js';
import { viewInvite, viewGate, allowed, viewGuide } from './letter.js';
import { viewStocks, viewStock, viewReports, viewReport, viewTrack, viewOrg, viewStatus, viewAbout } from './views.js';

const main = document.getElementById('main');

const routes = [
  [/^\/?$/, 'building', () => viewBuilding(main)],
  [/^\/floor\/([\w]+)$/, 'building', (m, q) => viewFloor(main, m[1], q)],
  [/^\/invite$/, 'invite', (m, q) => viewInvite(main, q)],
  [/^\/guide$/, 'guide', () => viewGuide(main)],
  [/^\/letter$/, 'invite', (m, q) => viewInvite(main, q)],
  [/^\/company$/, 'company', (m, q) => viewCompany(main, q)],
  [/^\/world$/, 'world', (m, q) => viewWorld(main, q)],
  [/^\/stocks$/, 'stocks', () => viewStocks(main)],
  [/^\/stock\/([\w.]+)$/, 'stocks', m => viewStock(main, m[1].toUpperCase())],
  [/^\/reports$/, 'reports', () => viewReports(main)],
  [/^\/report\/([\w-]+)$/, 'reports', m => viewReport(main, m[1])],
  [/^\/track$/, 'track', (m, q) => viewTrack(main, q)],
  [/^\/org$/, 'org', () => viewOrg(main)],
  [/^\/status$/, 'status', () => viewStatus(main)],
  [/^\/about$/, 'about', () => viewAbout(main)],
];

async function route() {
  closeModal(); tip(null);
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
    document.querySelectorAll('[data-nav]').forEach(a => a.classList.toggle('on', a.dataset.nav === nav));
    main.innerHTML = '<p class="muted" style="padding:40px 0">불러오는 중</p>';
    window.scrollTo(0, 0);
    try { await fn(m, q); } catch (e) { console.error(e); main.innerHTML = `<div class="err"><b>화면을 그리지 못했습니다.</b> ${esc(e.message)}</div>`; }
    return;
  }
  main.innerHTML = '<div class="empty"><b>없는 화면입니다</b><a href="#/" style="color:var(--gold)">빌딩으로 돌아가기</a></div>';
}

async function chrome() {
  try {
    const [sm, qs] = await Promise.all([api('summary.json'), api('quotes.json')]);
    const lamp = document.getElementById('lamp');
    lamp.className = `lamp ${sm.publish.state}`;
    lamp.querySelector('span').textContent = sm.publish.label;
    lamp.title = `${sm.publish.detail} · 운영 화면으로`;
    document.getElementById('tape-fix').textContent = `지연 시세 · 기준 ${kstTime(qs.as_of)} KST`;
    const item = q => `<a href="#/stock/${q.ticker}"><b>${q.ticker}</b>${price(q.price, q.currency)} <span class="${dirCls(q.chg)}">${arrow(q.chg)} ${pct(q.chg, 1)}</span></a>`;
    const row = qs.quotes.map(item).join('');
    document.getElementById('tape-track').innerHTML = row + row; // 끊김 없이 흐르도록 두 번
    document.getElementById('foot-time').textContent = `데이터 기준 ${kstDate(sm.generated_at)} ${kstTime(sm.generated_at)} KST`;
  } catch (e) {
    document.getElementById('lamp').className = 'lamp red';
    document.querySelector('#lamp span').textContent = '데이터 없음';
    document.getElementById('tape-fix').textContent = '시세를 불러오지 못했습니다';
  }
  const repo = document.getElementById('repo-link');
  if (REPO_URL) { repo.href = REPO_URL; repo.target = '_blank'; } else repo.textContent = '저장소 (개설 전)';
}

document.getElementById('find').onclick = () => openSearch();
// 모바일: 하단 탭바의 '더보기'가 전체 메뉴를 펼친다
const more = document.getElementById('more');
more.onclick = () => { const open = document.body.classList.toggle('menu-open'); more.setAttribute('aria-expanded', open); };
window.addEventListener('hashchange', () => { document.body.classList.remove('menu-open'); more.setAttribute('aria-expanded', 'false'); });
document.addEventListener('keydown', e => { if (e.key === '/' && !/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) { e.preventDefault(); openSearch(); } });
window.addEventListener('hashchange', route);
chrome();
route();
