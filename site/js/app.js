import { api, esc, kstTime, kstDate, price, arrow, pct, dirCls, closeModal, tip, openSearch, REPO_URL } from './util.js';
import { viewBuilding } from './building.js';
import { viewFloor } from './office.js';
import { viewCompany, viewWorld } from './company.js';
import { viewInvite, viewGate, allowed, viewGuide } from './letter.js';
import { viewStocks, viewStock, viewReports, viewReport, viewTrack, viewOrg, viewStatus, viewAbout } from './views.js';

const main = document.getElementById('main');

// 회사 소개·조직도·운영 현황·이용 가이드는 한 화면의 탭으로 모은다
const HUB = [['about', '소개', viewAbout], ['org', '조직도', viewOrg], ['status', '운영 현황', viewStatus], ['guide', '이용 가이드', viewGuide]];
async function hub(key) {
  main.innerHTML = `<div class="tabs hub" role="tablist">${HUB.map(([k, l]) => `<a href="#/${k}" class="${k === key ? 'on' : ''}">${l}</a>`).join('')}</div><div id="hub"></div>`;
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
  [/^\/org$/, 'about', () => hub('org')],
  [/^\/status$/, 'about', () => hub('status')],
  [/^\/about$/, 'about', () => hub('about')],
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
    document.body.dataset.view = nav; // 전체화면 단추는 빌딩·층 화면에서만
    main.innerHTML = '<p class="muted" style="padding:40px 0">불러오는 중</p>';
    window.scrollTo(0, 0);
    try { await fn(m, q); } catch (e) { console.error(e); main.innerHTML = `<div class="err"><b>화면을 그리지 못했습니다.</b> ${esc(e.message)}</div>`; }
    return;
  }
  main.innerHTML = '<div class="empty"><b>없는 화면입니다</b><a href="#/" style="color:var(--acc)">빌딩으로 돌아가기</a></div>';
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

// 전체화면: 빌딩과 층을 화면 가득 보여 준다. 층 이동·엘리베이터·구름다리·사람 누르기는 그대로 된다 (아이폰도 되게 페이지 모드로)
const fsBtn = document.getElementById('fs');
const setFs = on => { document.body.classList.toggle('fs', on); fsBtn.setAttribute('aria-pressed', on); fsBtn.textContent = on ? '✕ 나가기' : '⛶ 전체화면'; window.dispatchEvent(new Event('resize')); };
fsBtn.onclick = () => setFs(!document.body.classList.contains('fs'));
document.addEventListener('keydown', e => { if (e.key === 'Escape' && document.body.classList.contains('fs')) setFs(false); });
