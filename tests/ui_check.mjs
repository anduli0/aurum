// 화면 점검: 사이트를 실제 크롬으로 열어 휴대폰과 컴퓨터 폭에서 글자가 잘리거나 겹친 곳, 오류, 가로 넘침을 찾는다.
// (2027-01-02 오너가 차트의 잘린 가격을 직접 찾아 알려 준 뒤로, 말하지 않아도 회사가 먼저 찾게 한다)
// 쓰는 법: node tests/ui_check.mjs <site 폴더> <결과 json> [견줄 옛 결과 json]
//   견줄 결과를 주면 거기 없던 문제가 새로 생겼을 때 1로 끝난다 (화면 코드를 고친 뒤의 관문: .github/workflows/fix.yml)
import fs from 'fs'; import http from 'http'; import os from 'os'; import path from 'path'; import { spawn } from 'child_process';
const [site, out, base] = process.argv.slice(2), sleep = ms => new Promise(r => setTimeout(r, ms));
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.webmanifest': 'application/manifest+json', '.svg': 'image/svg+xml' };
const root = path.resolve(site), srv = http.createServer((q, r) => { const p = path.join(root, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html')); if (!p.startsWith(root) || !fs.existsSync(p)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': MIME[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); });
await new Promise(r => srv.listen(0, '127.0.0.1', r));
const bin = [process.env.CHROME, '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser', 'C:/Program Files/Google/Chrome/Application/chrome.exe'].find(p => p && fs.existsSync(p));
if (!bin) { console.log('크롬이 없어 화면 점검을 건너뜀'); process.exit(base ? 1 : 0); }
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'aurum-ui-')), cr = spawn(bin, ['--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--remote-debugging-port=0', `--user-data-dir=${dir}`, 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const port = await new Promise((ok, no) => { let s = ''; cr.stderr.on('data', d => { s += d; const m = s.match(/ws:\/\/127\.0\.0\.1:(\d+)/); if (m) ok(m[1]); }); cr.on('exit', () => no(new Error('크롬이 바로 꺼짐 ' + s.slice(-300)))); });
const tab = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: 'PUT' })).json(), ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise(r => ws.onopen = r);
let id = 0, errs = []; const wait = new Map();
ws.onmessage = m => { const d = JSON.parse(m.data); if (wait.has(d.id)) { wait.get(d.id)(d.result); wait.delete(d.id); } if (d.method === 'Runtime.exceptionThrown') errs.push(d.params.exceptionDetails.exception?.description?.split('\n')[0] || d.params.exceptionDetails.text); };
const send = (method, params = {}) => new Promise(r => { wait.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
const ev = async x => (await send('Runtime.evaluate', { expression: `(async()=>{${x}})()`, returnByValue: true, awaitPromise: true }))?.result?.value;

const J = p => JSON.parse(fs.readFileSync(path.join(root, 'api', p), 'utf8')), stocks = J('universe.json').stocks.map(s => s.ticker), reps = J('reports/index.json');
const day = Math.floor(Date.now() / 864e5), some = [0, 1, 2, 3].map(k => stocks[(day * 4 + k) % stocks.length]);  // 날마다 다른 종목을 본다
const kinds = [...new Map(reps.map(r => [r.kind + (r.tickers.length === 1 ? '1' : ''), r])).values()].slice(0, 7);
const VIEWS = [['#/'], ['#/stocks'], ...some.flatMap(t => [[`#/stock/${t}`], [`#/stock/${t}`, '근거 자료'], [`#/stock/${t}`, '성적']]), ...kinds.map(r => [`#/report/${r.id}`]), ['#/reports'],
  ...['notice', 'log', 'msg', 'board', 'minutes', 'sign', 'work', 'plan', 'people', 'build'].map(t => [`#/company?tab=${t}`]), ['#/track'], ...['기간별', '종목별', '직원별', '자체 개선'].map(t => ['#/track', t]), ['#/rules'], ['#/about'], ['#/org'], ['#/world'], ['#/status'], ['#/guide'], ['#/floor/9F'], ['#/floor/RF']];
// 화면 안에서 도는 점검. 눈에 보이는 글만 본다
const LOOK = `
  const P = document.querySelector('#page') || document.body, bad = [], seen = new Set(), vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && +s.opacity > .05; };
  for (const e of P.querySelectorAll('.tabs, .co-sub, .co-sets')) { const q = [...e.children].filter(vis).map(x => x.getBoundingClientRect().top); if (q.length && Math.max(...q) - Math.min(...q) > 14) bad.push(['두 줄이 된 메뉴', e.textContent.replace(/\\s+/g, ' ').trim().slice(0, 60)]); }
  P.querySelectorAll('details').forEach(d => d.open = true); P.querySelectorAll('.pl[aria-expanded=false]').forEach(b => b.click()); await new Promise(r => setTimeout(r, 120));
  const say = (k, t) => bad.push([k, String(t).replace(/\\s+/g, ' ').trim().slice(0, 60)]);
  P.querySelectorAll('.err').forEach(e => say('오류 글', e.textContent));
  if ((document.querySelector('#main')?.innerText || '').trim().length < 12) say('빈 화면', '본문이 그려지지 않음');
  const u = P.innerText.replace(P.querySelector('.sc')?.innerText || '@@', '').match(/.{0,20}(undefined|NaN|\\[object Object).{0,20}/); if (u) say('깨진 값', u[0]);
  if (P.scrollWidth - P.clientWidth > 1) say('가로 넘침', P.scrollWidth - P.clientWidth + 'px');
  for (const s of P.querySelectorAll('.chart-box svg, figure svg, .gr svg')) { const v = s.viewBox.baseVal; if (!v || !v.width || !vis(s)) continue;
    const L = [...s.querySelectorAll('text')].filter(x => x.textContent.trim()).map(x => [x.textContent, x.getBBox(), x.getAttribute('transform')]);
    for (const [t, b] of L.filter(x => !x[2])) if (b.x < v.x - 1 || b.x + b.width > v.x + v.width + 1 || b.y < v.y - 3 || b.y + b.height > v.y + v.height + 3) say('그림 밖으로 잘린 글', t);
    for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) { const a = L[i][1], b = L[j][1]; if (!L[i][2] && !L[j][2] && Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x) > 3 && Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y) > Math.min(a.height, b.height) * .45) say('그림에서 겹친 글', L[i][0] + ' / ' + L[j][0]); } }
  for (const e of P.querySelectorAll('p, span, b, small, td, th, a, button, h1, h2, h3, li, dd, dt, summary, label')) { if (e.children.length || !e.textContent.trim() || e.closest('svg, canvas, [aria-hidden=true], .tape') || !vis(e)) continue;
    const r = e.getBoundingClientRect(), n = e.textContent.trim().length, cs = getComputedStyle(e), line = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.5;
    if (n > 4 && r.width < 30 && r.height > line * 2.6) say('세로로 눌린 글', e.textContent);
    for (let a = e; a && a !== P.parentElement; a = a.parentElement) { const s = getComputedStyle(a); if (/auto|scroll/.test(s.overflowX)) { const over = a.scrollWidth - a.clientWidth; if (over > 1 && over < 36 && !a.matches('.chips, .tabs') && !seen.has(a)) { seen.add(a); say('끝이 조금 잘린 표', a.textContent.trim().slice(0, 24) + ' (' + over + 'px)'); } break; }
      if (/hidden|clip/.test(s.overflowX)) { const q = a.getBoundingClientRect(); if (s.textOverflow !== 'ellipsis' && !(+s.webkitLineClamp) && r.left < q.right - 2 && r.right > q.right + 3) say('잘린 글', e.textContent); break; } } }
  for (const e of P.querySelectorAll('.prose > p:not(.route), .prose li, .prose h2, h1.doc')) { if (!vis(e)) continue; const W = [], it = document.createTreeWalker(e, 4), lh = parseFloat(getComputedStyle(e).lineHeight) || 28;
    for (let t; t = it.nextNode();) { if (t.parentElement.closest('.fn')) continue; for (const m of t.data.matchAll(/\\S+/g)) { const g = document.createRange(); g.setStart(t, m.index); g.setEnd(t, m.index + m[0].length); const q = [...g.getClientRects()].filter(x => x.width > 1); if (!q.length) continue;
      if (q.at(-1).top - q[0].top > lh * .6 && m[0].length < 20 && !/[-~\\/·…]/.test(m[0])) say('끊긴 낱말', m[0]); W.push([q.at(-1).top, m[0]]); } }
    const end = Math.max(...W.map(x => x[0])), last = W.filter(x => end - x[0] < lh * .6); if (W.length > 4 && last.length === 1 && last[0][1].length < 10 && end - W[0][0] > lh * .6) say('외톨이 줄', last[0][1] + ' ← ' + e.textContent.slice(0, 30)); }
  return bad;`;
const found = new Map(); let n = 0;
for (const [dev, w, h, mobile] of [['휴대폰', 390, 844, true], ['컴퓨터', 1280, 900, false]]) {
  await send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile });
  await send('Runtime.enable'); await send('Page.enable'); await send('Page.navigate', { url: `http://127.0.0.1:${srv.address().port}/` }); await sleep(3500);
  for (const e of errs) found.set(dev + e, { key: [dev, '처음', '실행 오류', e].join('|'), dev, view: '처음', at: '#/', kind: '실행 오류', text: e.slice(0, 80) }); // 파일을 읽다 난 오류는 첫 화면에서만 난다
  for (const [hash, tabName] of VIEWS) {
    errs = []; await ev(`if (location.hash !== ${JSON.stringify(hash)}) location.hash = ${JSON.stringify(hash)}; return 1`); await sleep(tabName ? 900 : 1500);
    if (tabName) { await ev(`[...document.querySelectorAll('#page button')].find(b => b.textContent.trim() === ${JSON.stringify(tabName)})?.click(); return 1`); await sleep(900); }
    const view = hash.replace(/\/report\/.*/, '/report').replace(/\/stock\/.*/, '/stock') + (tabName ? ' ' + tabName : ''); n++;
    for (const [kind, text] of [...(await ev(LOOK) || [['점검 실패', '화면 안 점검이 돌지 않음']]), ...errs.map(e => ['실행 오류', e.slice(0, 80)])]) {
      const key = [dev, view, kind, text.replace(/[\d.,]+/g, '#')].join('|'); if (!found.has(key)) found.set(key, { key, dev, view, at: hash, kind, text });
    }
  }
}
const R = { at: new Date(Date.now() + 9 * 36e5).toISOString().slice(0, 19) + '+09:00', views: n, found: [...found.values()].slice(0, 60) };
fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true }); fs.writeFileSync(out, JSON.stringify(R, null, 1));
ws.close(); cr.kill(); srv.close();
const old = base && fs.existsSync(base) ? new Set(JSON.parse(fs.readFileSync(base, 'utf8')).found.map(x => x.key)) : null, fresh = old ? R.found.filter(x => !old.has(x.key)) : [];
console.log(`화면 ${n}곳 점검, 찾은 것 ${R.found.length}건` + (old ? `, 새로 생긴 것 ${fresh.length}건` : '')); for (const x of old ? fresh : R.found) console.log(`  ${x.dev} ${x.view} · ${x.kind}: ${x.text}`);
process.exit(fresh.length ? 1 : 0);
