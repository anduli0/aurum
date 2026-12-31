import { api, esc, h, price, pct, chg, kstTime, kstDate, staff, face, who, openSearch, openModal, loadErr, REPO_URL } from './util.js';

const HZ = ['open', 'close', '1w', '1m', '3m', '6m', '12m', '2y', '3y', '5y'];
const roman = i => ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII'][i];
const tabsHtml = (list, on) => `<div class="tabs" role="tablist">${list.map(([k, l]) => `<button role="tab" data-tab="${k}" class="${k === on ? 'on' : ''}">${l}</button>`).join('')}</div>`;
function bindTabs(root, fn) { root.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => { root.querySelectorAll('[data-tab]').forEach(x => x.classList.toggle('on', x === b)); fn(b.dataset.tab); }); }
const statTag = s => ({ '채점 완료': 'green', '지각': 'red', '미성숙': '', '진행 중': 'gold' }[s] ?? '');

// ---------------- 종목 보드 ----------------
export async function viewStocks(main) {
  let sm, uni, req; const S = await staff();
  try { [sm, uni, req] = await Promise.all([api('summary.json'), api('universe.json'), api('requests.json')]); } catch (e) { return loadErr(main, e.message); }
  const st = { desk: 'all', ex: 'all', sort: 'desk' };
  main.innerHTML = h`<div class="eyebrow">COVERAGE · ${uni.stocks.length}종목 · 5개 데스크</div>
    <h1 class="title">종목 보드</h1>
    <p class="lede">오늘 예측은 퀀트 기준 예측입니다. 애널리스트 조정은 로드맵 2단계부터 얹힙니다. 카드를 누르면 지평 10개의 예측과 근거, 성적을 볼 수 있습니다.</p>
    <div class="board-ctrl">
      <div class="chips" id="f-desk"><button data-v="all" class="on">전체 데스크</button>${uni.desks.map(d => `<button data-v="${d.id}">${esc(d.name)}</button>`).join('')}</div>
      <div class="chips" id="f-ex"><button data-v="all" class="on">전 거래소</button><button data-v="US">미국</button><button data-v="PA">파리</button></div>
      <div class="chips" id="f-sort"><button data-v="desk" class="on">데스크순</button><button data-v="p">상승 확률순</button><button data-v="conf">신뢰도순</button></div>
      <span style="margin-left:auto;display:flex;gap:10px;align-items:center;flex-wrap:wrap"><a class="btn" id="req" href="${REPO_URL ? REPO_URL + '/issues/new?template=stock-request.yml' : '#/about'}" ${REPO_URL ? 'target="_blank" rel="noopener"' : ''}>종목 요청</a>
      <span class="small faint">GitHub 계정이 필요합니다. 없으면 운영자에게 말씀해 주세요.${REPO_URL ? '' : ' (저장소 주소 미설정)'}</span></span>
    </div>
    <div id="board"></div>
    <hr class="rule"><h2 class="sec"><span class="rn">REQ</span>종목 요청 현황</h2>
    ${req.items.length ? '' : `<div class="empty"><b>접수된 요청이 없습니다</b>${esc(req.note)}</div>`}`;
  const desks = Object.fromEntries(uni.desks.map(d => [d.id, d]));
  const card = c => {
    const s = S.get(c.senior), cl = c.close, m = c.m12;
    return `<a class="card" href="#/stock/${c.ticker}">
      <div class="row"><span><span class="nm">${esc(c.name)}</span> <span class="tk">${c.ticker} · ${c.exchange === 'Euronext Paris' ? 'PARIS' : esc(c.exchange)}</span></span></div>
      <div class="row"><span class="px">${price(c.price, c.currency)}</span>${chg(c.chg)}</div>
      <div class="kv"><span>오늘 종가</span><b>${cl.median ? `${price(cl.median, c.currency)}` : `<span class="faint">${esc(cl.status)}</span>`}</b>
        ${cl.median ? `<span>50% 구간</span><b>${price(cl.lo, c.currency)}~${price(cl.hi, c.currency)}</b>` : ''}
        <span>12개월</span><b>${m.chg != null ? `<span class="${m.chg > 0 ? 'up' : 'down'}">${pct(m.chg)}</span>` : '—'}</b>
        <span>상승 확률</span><b>${m.p_up ?? '—'}%</b><span>신뢰도</span><b>${esc(m.conf || '—')}</b></div>
      <div class="pbar" title="12개월 상승 확률"><i style="width:${m.p_up || 0}%"></i></div>
      <div class="foot"><span class="facebtn" data-staff="${c.senior}">${face(s)}<span>${esc(s?.title)}</span></span>
        <span style="display:flex;gap:4px">${c.tags.map(t => `<span class="tag ${t === '상장 초기' ? 'gold' : ''}">${esc(t)}</span>`).join('')}${cl.stage ? `<span class="tag">${esc(cl.stage)}</span>` : ''}</span></div></a>`;
  };
  const draw = () => {
    let cs = sm.cards.filter(c => (st.desk === 'all' || c.desk === st.desk) && (st.ex === 'all' || (st.ex === 'PA') === (c.currency === 'EUR')));
    const cr = { '높음': 3, '보통': 2, '낮음': 1 };
    if (st.sort === 'p') cs.sort((a, b) => (b.m12.p_up || 0) - (a.m12.p_up || 0));
    if (st.sort === 'conf') cs.sort((a, b) => (cr[b.m12.conf] || 0) - (cr[a.m12.conf] || 0));
    const el = main.querySelector('#board');
    if (!cs.length) { el.innerHTML = '<div class="empty">조건에 맞는 종목이 없습니다.</div>'; return; }
    if (st.sort !== 'desk') { el.innerHTML = `<div class="cards">${cs.map(card).join('')}</div>`; return; }
    el.innerHTML = uni.desks.filter(d => cs.some(c => c.desk === d.id)).map((d, i) => {
      const hd = S.get(`head_${d.id}`);
      return `<section class="desk-block"><div class="desk-head"><span class="eyebrow">${roman(i)} · ${d.floor}</span><h3>${esc(d.name)} 데스크</h3>
        <span class="who">${who(hd)} <span class="num faint">${esc(hd.name)}</span></span><span class="small faint" style="margin-left:auto">데스크 파워 ${Math.round(avgPower(S, d.id))} (초기값)</span></div>
        <div class="cards">${cs.filter(c => c.desk === d.id).map(card).join('')}</div></section>`;
    }).join('');
  };
  for (const [id, k] of [['f-desk', 'desk'], ['f-ex', 'ex'], ['f-sort', 'sort']]) main.querySelectorAll(`#${id} button`).forEach(b => b.onclick = () => { st[k] = b.dataset.v; main.querySelectorAll(`#${id} button`).forEach(x => x.classList.toggle('on', x === b)); draw(); });
  draw();
  main.querySelector('#board').addEventListener('click', e => { if (e.target.closest('[data-staff]')) e.preventDefault(); });
}
const avgPower = (S, desk) => { const l = [...S.values()].filter(s => s.dept === 'RA 미시' && s.room === `${desk}_desk`); return l.reduce((a, s) => a + s.power, 0) / Math.max(1, l.length); };

// ---------------- 종목 상세 ----------------
export async function viewStock(main, tk) {
  let f, reps, track; const S = await staff();
  try { [f, reps, track] = await Promise.all([api(`forecast/${tk}.json`), api('reports/index.json'), api('track/summary.json')]); }
  catch (e) { return loadErr(main, `${tk}: ${e.message}`); }
  const st = { hz: '12m', tab: 'fc' };
  const cur = f.currency;
  main.innerHTML = h`<div class="stock-head"><div>
      <div class="eyebrow">${esc(f.desk_name)} 데스크 · ${esc(f.exchange)} · ${f.currency}</div>
      <h1 class="title">${esc(f.name)} <span class="num faint" style="font-size:20px">${f.ticker}</span></h1>
      <div class="team-line">${who(S.get(f.senior))}${f.team.slice(1).map(x => who(S.get(x))).join('')}${who(S.get(f.head))}</div>
      <p class="small muted" style="margin:10px 0 0">다음 실적 발표: ${esc(f.next_event)} ${f.tags.map(t => `<span class="tag gold">${esc(t)}</span>`).join(' ')}</p>
    </div><div style="text-align:right"><div class="px">${price(f.price, cur)}</div><div class="small muted">${f.live ? '장중 지연 시세' : f.price_date + ' 종가 · 지연 시세'} ${kstTime(f.quote_time)} KST</div></div></div>
    ${tabsHtml([['fc', '예측'], ['rep', '리포트'], ['src', '근거 자료'], ['score', '성적']], 'fc')}<div id="body"></div>`;
  const body = main.querySelector('#body');
  const H = Object.fromEntries(f.horizons.map(x => [x.hz, x]));
  const drawFc = () => {
    const sel = H[st.hz];
    body.innerHTML = `<div class="chips" id="hzs">${f.horizons.map(x => `<button data-h="${x.hz}" class="${x.hz === st.hz ? 'on' : ''}">${esc(x.label)}</button>`).join('')}</div>
      <div class="chart-box">${fanChart(f, st.hz)}</div>
      <div class="scroll-x"><table class="t"><tr><th>지평</th><th class="n">중앙값</th><th class="n">50% 구간</th><th class="n">현재가 대비</th><th class="n">상승 확률</th><th>신뢰도</th><th>목표일</th><th>상태</th></tr>
      ${f.horizons.map(x => x.median == null ? `<tr><td>${esc(x.label)}</td><td colspan="7" class="faint">${esc(x.status)}</td></tr>` :
        `<tr class="${x.hz === st.hz ? 'on' : ''}"><td>${esc(x.label)}</td><td class="n"><span class="clickable" data-why="${x.hz}">${price(x.median, cur)}</span></td><td class="n">${price(x.lo, cur)}~${price(x.hi, cur)}</td>
        <td class="n">${chg(x.chg)}</td><td class="n">${x.p_up}%</td><td>${esc(x.conf)}${x.conf_hit ? `<span class="small faint num"> · 과거 ${x.conf_hit}%</span>` : ''}</td><td class="num small">${x.target}</td><td><span class="tag ${statTag(x.status)}">${esc(x.status)}</span>${x.stage && x.stage !== '정기' ? ` <span class="tag">${esc(x.stage)}</span>` : ''}</td></tr>`).join('')}</table></div>
      <p class="small faint">발행 ${sel?.issued_at ? kstDate(sel.issued_at) + ' ' + kstTime(sel.issued_at) : '—'} KST · 예측 원장은 추가 전용이며 고치지 않습니다. 수치를 누르면 변경 사유가 보입니다.<br>50% 구간은 실제 가격이 그 안에 들 확률이 절반이라는 뜻입니다. 신뢰도 옆 숫자는 같은 산식이 최근 500거래일 동안 방향을 맞힌 비율이며, 이 종목과 전 종목의 성적을 섞은 값입니다. 상승장이 끌어올린 몫이 들어 있습니다.</p>
      <div class="grid2" style="margin-top:22px">
        <div class="panel"><h2 class="sec"><span class="rn">I</span>핵심 근거</h2><ol class="facts">${f.facts.map(x => `<li>${fnLink(esc(x), f)}</li>`).join('')}</ol>
          <h2 class="sec" style="margin-top:20px"><span class="rn">II</span>반증 조건</h2><ul class="facts" style="list-style:none">${f.counter.map(x => `<li>${esc(x)}</li>`).join('')}</ul></div>
        <div class="panel"><h2 class="sec"><span class="rn">III</span>구성별 기여</h2>
          ${f.composition.map(p => `<div style="display:grid;grid-template-columns:110px 1fr 96px;gap:10px;align-items:center;padding:7px 0;border-bottom:1px solid var(--line);font-size:13.5px"><span>${esc(p.part)}</span><div class="pbar"><i style="width:${p.share}%"></i></div><span class="num small ${p.share ? '' : 'faint'}">${p.share ? p.share + '%' : esc(p.state)}</span></div>`).join('')}
          <p class="small muted" style="margin-top:12px">${f.disclaimer}</p></div></div>`;
    body.querySelectorAll('#hzs button').forEach(b => b.onclick = () => { st.hz = b.dataset.h; drawFc(); });
    body.querySelectorAll('[data-why]').forEach(b => b.onclick = () => why(f, b.dataset.why, S));
  };
  const drawRep = () => {
    const mine = reps.filter(r => r.tickers.includes(f.ticker));
    body.innerHTML = mine.length ? mine.sort((a, b) => (b.tickers.length === 1) - (a.tickers.length === 1)).map(repItem(S)).join('') : '<div class="empty"><b>리포트 없음</b>다음 실행 때 발행됩니다.</div>';
  };
  const drawSrc = () => {
    body.innerHTML = `<div class="grid2"><div class="panel"><h2 class="sec"><span class="rn">VII</span>종목 자료철 일곱 항목</h2>
      <table class="t">${f.dossier.map(d => `<tr><td>${esc(d.item)}</td><td><span class="tag">${esc(d.state)}</span></td><td class="small faint">${esc(d.note)}</td></tr>`).join('')}</table></div>
      <div class="panel"><h2 class="sec"><span class="rn">#</span>출처</h2><ol class="sources">${f.sources.map(s => `<li id="src-${s.n}">[${s.n}] ${esc(s.name)} · <a href="${esc(s.url)}" target="_blank" rel="noopener" style="color:var(--gold)">${esc(s.url)}</a></li>`).join('')}</ol>
      <p class="small muted">원자료는 계산에 필요한 종가·시가만 저장하고, 기사 본문은 저장하지 않습니다.</p></div></div>`;
  };
  const drawScore = () => {
    const rows = ['open', 'close', '1w', '1m', '3m', '6m', '12m'].map(k => ({ hz: k, label: H[k]?.label || k, ...(f.track[k] || {}) }));
    body.innerHTML = `<p class="small muted">아래는 <b>소급 산출</b>입니다. 과거 약 500거래일 동안 매일 그날까지의 자료만으로 기준 예측을 냈다면 어땠는지를 채점한 값이며, 실제 예측 원장 성적과 섞지 않습니다. 원장 기준 성적은 만기가 오는 대로 <a href="#/track" style="color:var(--gold)">성적표</a>에 쌓입니다.</p>
      ${trackTable(rows)}<div class="chart-box">${overlayChart(f)}</div>
      <a class="btn ghost" href="#/track?ticker=${f.ticker}">성적표에서 보기 →</a>`;
  };
  const draw = () => ({ fc: drawFc, rep: drawRep, src: drawSrc, score: drawScore })[st.tab]();
  bindTabs(main, t => { st.tab = t; draw(); });
  draw();
}

const fnLink = (s, f) => s.replace(/\[(\d+)\]/g, (_, n) => `<a class="fn" href="${esc(f.sources[n - 1]?.url || '#')}" target="_blank" rel="noopener" title="${esc(f.sources[n - 1]?.name || '')}">[${n}]</a>`);

function why(f, hz, S) {
  const x = f.horizons.find(y => y.hz === hz), cur = f.currency;
  const prev = f.history.filter(r => r.hz === hz);
  openModal(`<div class="sheet-body"><div class="eyebrow">${esc(f.name)} · ${esc(x.label)} · 변경 사유</div>
    <h2 class="title" style="font-size:22px">${price(x.median, cur)} <span class="small muted">50% 구간 ${price(x.lo, cur)}~${price(x.hi, cur)}</span></h2>
    <dl class="kv2"><dt>직전 예측</dt><dd class="num">${x.prev_median ? price(x.prev_median, cur) : '없음 (첫 예측)'}</dd>
    <dt>바뀐 폭</dt><dd>${x.prev_median ? chg((x.median / x.prev_median - 1) * 100, 2) : '—'}</dd>
    <dt>사유</dt><dd>${esc(x.reason)}</dd><dt>결재자</dt><dd>${who(S.get('quant_0'))} <span class="small faint">스크립트 산출 · 퀀트 총괄 확정은 3단계 가동 후</span></dd></dl>
    <div class="eyebrow" style="margin-top:18px">이 지평의 원장 기록 (최근)</div>
    <table class="t">${prev.slice(-8).reverse().map(r => `<tr><td class="num small">${kstDate(r.issued_at)} ${kstTime(r.issued_at)}</td><td class="n">${price(r.median, cur)}</td><td class="small muted">${esc(r.reason)}</td></tr>`).join('')}</table></div>`);
}

// 부채꼴 차트: 과거 가격선 뒤로 지평별 중앙값과 50% 구간
function fanChart(f, sel) {
  const Wd = 860, Hd = 300, P = { l: 56, r: 20, t: 18, b: 30 };
  const hist = f.chart.d.map((d, i) => [Date.parse(d), f.chart.c[i]]);
  const order = HZ.indexOf(sel);
  const pts = f.horizons.filter(x => x.median != null && HZ.indexOf(x.hz) <= order && x.hz !== 'open');
  const x0 = hist[0][0], last = hist[hist.length - 1][0];
  const x1 = Math.max(last + 86400e3 * 5, ...pts.map(p => Date.parse(p.target)));
  const vals = [...hist.map(p => p[1]), ...pts.flatMap(p => [p.lo, p.hi])];
  const y0 = Math.min(...vals) * 0.96, y1 = Math.max(...vals) * 1.03;
  const X = t => P.l + (t - x0) / (x1 - x0) * (Wd - P.l - P.r), Y = v => P.t + (1 - (v - y0) / (y1 - y0)) * (Hd - P.t - P.b);
  const lp = hist[hist.length - 1];
  const band = [[lp[0], lp[1], lp[1]], ...pts.map(p => [Date.parse(p.target), p.lo, p.hi])];
  const area = band.map(b => `${X(b[0])},${Y(b[2])}`).join(' ') + ' ' + band.slice().reverse().map(b => `${X(b[0])},${Y(b[1])}`).join(' ');
  const ticks = 5, yt = Array.from({ length: ticks }, (_, i) => y0 + (y1 - y0) * i / (ticks - 1));
  const years = []; for (let y = new Date(x0).getFullYear() + 1; Date.UTC(y, 0, 1) < x1; y++) years.push(Date.UTC(y, 0, 1));
  return `<svg viewBox="0 0 ${Wd} ${Hd}" role="img" aria-label="${esc(f.name)} 가격과 예측 구간">
    ${yt.map(v => `<line x1="${P.l}" x2="${Wd - P.r}" y1="${Y(v)}" y2="${Y(v)}" stroke="#2e2a24"/><text x="${P.l - 8}" y="${Y(v) + 4}" text-anchor="end" font-size="11" fill="#6f675a" font-family="Jost">${price(v, f.currency)}</text>`).join('')}
    ${years.map(t => `<line x1="${X(t)}" x2="${X(t)}" y1="${P.t}" y2="${Hd - P.b}" stroke="#2e2a24" stroke-dasharray="2 4"/><text x="${X(t)}" y="${Hd - 10}" text-anchor="middle" font-size="11" fill="#6f675a" font-family="Jost">${new Date(t).getFullYear()}</text>`).join('')}
    <polygon points="${area}" fill="rgba(201,162,75,.16)" stroke="rgba(201,162,75,.4)" stroke-width=".8"/>
    <polyline points="${[[lp[0], lp[1]], ...pts.map(p => [Date.parse(p.target), p.median])].map(p => `${X(p[0])},${Y(p[1])}`).join(' ')}" fill="none" stroke="#e2c27a" stroke-width="1.6" stroke-dasharray="5 4"/>
    <polyline points="${hist.map(p => `${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join(' ')}" fill="none" stroke="#e8e2d5" stroke-width="1.4"/>
    ${pts.map(p => `<g><line x1="${X(Date.parse(p.target))}" x2="${X(Date.parse(p.target))}" y1="${Y(p.lo)}" y2="${Y(p.hi)}" stroke="#c9a24b" stroke-width="${p.hz === sel ? 2.5 : 1}"/><circle cx="${X(Date.parse(p.target))}" cy="${Y(p.median)}" r="${p.hz === sel ? 4.5 : 2.6}" fill="${p.hz === sel ? '#e2c27a' : '#0f0e0c'}" stroke="#e2c27a"/>
      ${p.hz === sel ? `<text x="${X(Date.parse(p.target)) - 8}" y="${Y(p.hi) - 8}" text-anchor="end" font-size="12" fill="#e2c27a" font-family="Jost">${esc(p.label)} ${price(p.median, f.currency)} · ${p.p_up}%</text>` : ''}</g>`).join('')}
    <circle cx="${X(lp[0])}" cy="${Y(lp[1])}" r="3.5" fill="#e8e2d5"/>
  </svg>`;
}

function overlayChart(f) {
  // 과거 1개월 기준 예측(소급)의 구간과 실제 가격. 매 5거래일마다 하나씩.
  const d = f.chart.d, c = f.chart.c, n = d.length;
  const Wd = 860, Hd = 220, P = { l: 56, r: 16, t: 14, b: 24 };
  const y0 = Math.min(...c) * 0.85, y1 = Math.max(...c) * 1.15;
  const X = i => P.l + i / (n - 1) * (Wd - P.l - P.r), Y = v => P.t + (1 - (v - y0) / (y1 - y0)) * (Hd - P.t - P.b);
  const segs = [];
  for (let i = 30; i + 21 < n; i += 10) {
    const r = c.slice(Math.max(1, i - 60), i + 1).map((v, k, a) => k ? Math.log(v / a[k - 1]) : 0).slice(1);
    const sd = Math.sqrt(r.reduce((a, x) => a + x * x, 0) / r.length) * Math.sqrt(21) * 0.6745;
    const lo = c[i] * Math.exp(-sd), hi = c[i] * Math.exp(sd), inn = c[i + 21] >= lo && c[i + 21] <= hi;
    segs.push(`<line x1="${X(i + 21)}" x2="${X(i + 21)}" y1="${Y(lo)}" y2="${Y(hi)}" stroke="${inn ? '#3ba272' : '#d05555'}" stroke-width="3" opacity=".6"/><circle cx="${X(i + 21)}" cy="${Y(c[i + 21])}" r="2.2" fill="${inn ? '#3ba272' : '#d05555'}"/>`);
  }
  return `<svg viewBox="0 0 ${Wd} ${Hd}" role="img" aria-label="과거 1개월 구간과 실제 가격 겹침"><text x="${P.l}" y="12" font-size="11" fill="#a39a86">1개월 50% 구간(막대)과 실제 종가(점) — 초록 포함, 빨강 이탈 (근사 재계산, 화면 표시용)</text>
    <polyline points="${c.map((v, i) => `${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join(' ')}" fill="none" stroke="#6f675a" stroke-width="1"/>${segs.join('')}</svg>`;
}

function trackTable(rows) {
  return `<div class="scroll-x"><table class="t"><tr><th>지평</th><th class="n">표본</th><th class="n">유효 표본</th><th class="n">평균 오차</th><th class="n">기준선 오차</th><th class="n">방향 적중</th><th class="n">50% 구간 포함</th><th class="n">스킬</th></tr>
  ${rows.map(r => r.n ? `<tr><td>${esc(r.label)}</td><td class="n">${r.n.toLocaleString()}</td><td class="n">${r.n_eff}</td><td class="n">${r.mae}%</td><td class="n">${r.rw_mae}%</td>
    <td class="n">${r.hit}%</td><td class="n ${r.enough ? (r.cover >= 42 && r.cover <= 58 ? 'up' : 'warn') : ''}">${r.cover}%</td>
    <td class="n ${r.enough ? (r.skill > 0 ? 'up' : r.skill < 0 ? 'down' : '') : ''}">${r.skill > 0 ? '+' : ''}${r.skill?.toFixed(3)}${r.enough ? '' : ` <span class="faint small">표본 부족</span>`}</td></tr>` :
    `<tr><td>${esc(r.label)}</td><td colspan="7" class="faint">표본 없음 (n=0)</td></tr>`).join('')}</table></div>`;
}

// ---------------- 리포트 ----------------
const repItem = S => r => {
  const a = S.get(r.author);
  return `<div class="rep-item"><div class="dt">${kstDate(r.date)}</div><div><a class="tt" href="#/report/${r.id}">${esc(r.title)}</a>
    <div class="line"><span class="tag gold">${esc(r.kind_name)}</span>${who(a)}<span class="faint">결재선 ${r.approval.map(x => esc(S.get(x.who)?.title || '')).join(' → ')}</span>
    ${r.tickers.map(t => `<a class="tag" href="#/stock/${t}">${t}</a>`).join('')}</div></div></div>`;
};

export async function viewReports(main) {
  let idx; const S = await staff();
  try { idx = await api('reports/index.json'); } catch (e) { return loadErr(main, e.message); }
  const tabs = [['all', '전체'], ['daily', '통합 리포트'], ['notes', '종목 노트'], ['trends', '유가·거시·발언'], ['research', '연구소'], ['quant', '퀀트 일보']];
  const empty = { all: ['리포트 없음', ''], daily: ['AURUM 데일리는 아직 발행 전입니다', '결재선(애널리스트 → 수석 → 과장 → C-Level → 컴플라이언스 → 부회장 → 회장)은 로드맵 3단계에서 가동됩니다.'],
    notes: ['애널리스트 노트 없음', '종목 담당 수석의 개인 리포트는 로드맵 2단계(파일럿 3종목)부터 나옵니다.'],
    trends: ['동향 보고 없음', '일일 종합(규제·뉴스, 거시), 해외 사무소 주간 동향, 주간 외신 동향은 3단계와 6단계에서 가동됩니다.'],
    research: ['연구 노트 없음', '연구소 9개 연구실과 해외 사무소는 로드맵 6단계에서 가동됩니다.'] };
  main.innerHTML = `<div class="eyebrow">PUBLICATIONS</div><h1 class="title">리포트</h1>
    <p class="lede">발행된 리포트는 고치거나 지우지 않습니다. 종목 노트, 데일리, 유가·거시·발언 리포트는 새 자료가 들어올 때마다 스크립트가 실제 수치로 씁니다. 사람이나 AI의 의견은 들어 있지 않습니다.</p>
    ${tabsHtml(tabs, 'all')}<div id="list"></div>`;
  const draw = k => {
    const l = idx.filter(r => k === 'all' || r.kind === k);
    main.querySelector('#list').innerHTML = l.length ? l.map(repItem(S)).join('') : `<div class="empty"><b>${empty[k][0]}</b>${empty[k][1]}</div>`;
  };
  bindTabs(main, draw); draw('all');
}

function md(src, sources) {
  const inl = s => esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/\[(\d+)\]/g, '<a class="fn" href="#src-$1" data-fn="$1">[$1]</a>');
  const out = []; let list = false, tb = null;
  const flush = () => { if (tb) { const [h0, ...r] = tb; out.push(`<div class="scroll-x"><table class="t">${`<tr>${h0.map((x, i) => `<th class="${i ? 'n' : ''}">${inl(x)}</th>`).join('')}</tr>`}${r.map(l => `<tr>${l.map((x, i) => `<td class="${i ? 'n' : ''}">${inl(x)}</td>`).join('')}</tr>`).join('')}</table></div>`); tb = null; } };
  for (const line of src.split('\n')) {
    if (line.startsWith('|')) { if (!/^\|[\s|-]+$/.test(line)) (tb = tb || []).push(line.split('|').slice(1, -1).map(x => x.trim())); continue; }
    flush();
    if (line.startsWith('## ')) { if (list) { out.push('</ul>'); list = false; } out.push(`<h2>${inl(line.slice(3))}</h2>`); }
    else if (line.startsWith('- ')) { if (!list) { out.push('<ul>'); list = true; } out.push(`<li>${inl(line.slice(2))}</li>`); }
    else if (line.trim()) { if (list) { out.push('</ul>'); list = false; } out.push(line.startsWith('핵심 요약') ? `<p class="lead">${inl(line)}</p>` : `<p>${inl(line)}</p>`); }
  }
  flush(); if (list) out.push('</ul>');
  return out.join('');
}

export async function viewReport(main, id) {
  let r, uni; const S = await staff();
  try { [r, uni] = await Promise.all([api(`reports/${id}.json`), api('universe.json')]); } catch (e) { return loadErr(main, `${id}: ${e.message}`); }
  const body = r.body.split('\n## 출처')[0];
  let html = md(body);
  const fc = r.chart ? await api(`forecast/${r.chart}.json`).catch(() => null) : null;
  for (const s of uni.stocks) html = html.replace(new RegExp(`${s.name}\\(${s.ticker}\\)`, 'g'), `<a href="#/stock/${s.ticker}" style="color:var(--gold2)">${s.name}(${s.ticker})</a>`);
  main.innerHTML = `<div class="eyebrow">${esc(r.kind_name)} · ${kstDate(r.date)} · ${kstTime(r.published_at)} 발행</div>
    <h1 class="title" style="max-width:860px">${esc(r.title)}</h1>
    <div style="display:flex;gap:16px;align-items:center;flex-wrap:wrap">${who(S.get(r.author))}<span class="small faint">스크립트 산출 · AI 작성 아님</span></div>
    <div class="stamps" id="stamps">${r.approval.map(a => { const s = S.get(a.who); return `<div class="stamp" data-ap><div class="seal ${a.result === '미가동' ? 'off' : 'ok'}">${a.result === '미가동' ? '미가동' : '작성'}${face(s)}</div>${esc(s?.title || '')}</div>`; }).join('')}</div>
    <hr class="rule"><div class="reader"><article class="prose">${fc ? `<div class="chart-box">${fanChart(fc, '12m')}</div><p class="small faint">차트는 최신 예측 기준이라 발행 당시 본문 수치와 다를 수 있습니다.</p>` : ''}${html}<p class="small muted" style="border-top:1px solid var(--line);padding-top:14px">${esc(r.disclaimer)}</p></article>
    <aside><div class="panel"><div class="eyebrow">관련 예측</div>${(r.related.length ? r.related : r.tickers.slice(0, 6).map(t => ({ ticker: t }))).map(x => `<a href="#/stock/${x.ticker}" style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--line)"><span>${x.ticker}${x.hz ? ' · ' + ({ '1m': '1개월', '3m': '3개월', '12m': '12개월' })[x.hz] : ''}</span><span class="num">${x.p_up ? x.p_up + '%' : '→'}</span></a>`).join('')}</div>
    <div class="panel" style="margin-top:16px"><div class="eyebrow">출처</div><ol class="sources" style="padding-left:16px">${r.sources.map(s => `<li id="src-${s.n}">${esc(s.name)} · ${esc(s.what)}<br><a href="${esc(s.url)}" target="_blank" rel="noopener" style="color:var(--gold)">${esc(s.url)}</a></li>`).join('')}</ol></div></aside></div>`;
  main.querySelectorAll('[data-fn]').forEach(a => a.onclick = e => { e.preventDefault(); const el = main.querySelector(`#src-${a.dataset.fn}`); el.scrollIntoView({ behavior: 'smooth', block: 'center' }); el.classList.add('hl'); setTimeout(() => el.classList.remove('hl'), 1600); });
  main.querySelector('#stamps').onclick = () => openModal(`<div class="sheet-body"><div class="eyebrow">결재 이력</div><h2 class="title" style="font-size:20px">${esc(r.title)}</h2>
    <table class="t"><tr><th>단계</th><th>담당</th><th>결과</th><th>비고</th></tr>${r.approval.map(a => `<tr><td>${esc(a.step)}</td><td>${who(S.get(a.who))}</td><td><span class="st ${a.result}">${esc(a.result)}</span></td><td class="small muted">${esc(a.note || '')}</td></tr>`).join('')}</table>
    <p class="small muted" style="margin-top:14px">반려 횟수 0. 결재선이 가동되면 단계별 통과·반려와 사유, 수정 내용 요약이 이곳에 기록됩니다.</p></div>`);
}

// ---------------- 성적표 ----------------
export async function viewTrack(main, q) {
  let t, uni; const S = await staff();
  try { [t, uni] = await Promise.all([api('track/summary.json'), api('universe.json')]); } catch (e) { return loadErr(main, e.message); }
  const bt = t.backtest, o = bt.overall, lv = t.live;
  const pre = q.get('ticker');
  main.innerHTML = `<div class="eyebrow">TRACK RECORD · 기준 ${kstDate(t.as_of)} ${kstTime(t.as_of)}</div><h1 class="title">성적표</h1>
    <p class="lede">맞은 것과 틀린 것을 모두 공개합니다. 성적은 언제나 기준선(어제 종가 그대로)과 비교합니다. 예측 원장의 실제 성적은 만기가 오는 대로 쌓이며, 그 전까지는 같은 산식으로 과거를 다시 계산한 <b>소급 산출</b>을 따로 표시합니다.</p>
    <div class="stat-row"><div><div class="k">원장 기록</div><div class="v">${lv.ledger_rows.toLocaleString()}</div><div class="s">채점 완료 ${lv.overall.n || 0}건</div></div>
      <div><div class="k">방향 적중 · 소급</div><div class="v">${o.hit}%</div><div class="s">n=${o.n.toLocaleString()}</div></div>
      <div><div class="k">50% 구간 포함 · 소급</div><div class="v">${o.cover}%</div><div class="s">목표 45~55%</div></div>
      <div><div class="k">스킬 점수 · 소급</div><div class="v ${o.skill > 0 ? 'up' : o.skill < 0 ? 'down' : ''}">${o.skill > 0 ? '+' : ''}${o.skill.toFixed(3)}</div><div class="s">0 초과면 기준선보다 나음</div></div></div>
    ${tabsHtml([['all', '전체'], ['hz', '지평별'], ['tk', '종목별'], ['who', '직원·데스크별'], ['les', '교훈']], pre ? 'tk' : 'all')}<div id="tb"></div>`;
  const tb = main.querySelector('#tb');
  const draw = k => {
    if (k === 'all') tb.innerHTML = `<div class="grid2"><div class="panel"><h2 class="sec"><span class="rn">I</span>보정 곡선</h2>${calib(bt.calibration)}
      <p class="small muted">말한 상승 확률과 실제로 오른 비율. 기준 예측은 모든 종목에 같은 기대수익을 두므로 확률이 50%대에 몰립니다. 즉, 아직 확률의 변별력이 거의 없다는 뜻이며, 그 사실을 그대로 보입니다.</p></div>
      <div class="panel"><h2 class="sec"><span class="rn">II</span>부가가치 (애널리스트 조정)</h2><table class="t"><tr><th>지평</th><th class="n">기준 예측 오차</th><th class="n">최종 예측 오차</th><th>비고</th></tr>${t.value_add.map(v => `<tr><td>${esc(v.hz)}</td><td class="n">—</td><td class="n">—</td><td class="small faint">${esc(v.note)}</td></tr>`).join('')}</table>
      <h2 class="sec" style="margin-top:20px"><span class="rn">III</span>미성숙 지평</h2>${t.long.map(l => `<p class="small" style="margin:4px 0">${esc(l.label)} · <span class="tag">미성숙</span> 만기 ${l.first_maturity || '—'}</p>`).join('')}</div></div>
      <p class="small faint" style="margin-top:14px">${esc(bt.note)}</p>`;
    if (k === 'hz') tb.innerHTML = `<h2 class="sec"><span class="rn">A</span>예측 원장 (실제)</h2>${lv.overall.n ? trackTable(lv.by_hz) : '<div class="empty"><b>아직 만기가 된 원장 예측이 없습니다</b>첫 채점은 다음 거래일 종가가 들어온 뒤 생깁니다.</div>'}
      <h2 class="sec" style="margin-top:28px"><span class="rn">B</span>소급 산출</h2>${trackTable(bt.by_hz)}`;
    if (k === 'tk') {
      tb.innerHTML = `<p class="small muted">1주·1개월·3개월 지평을 합친 소급 성적.</p><div class="scroll-x"><table class="t"><tr><th>종목</th><th>담당 수석</th><th class="n">표본</th><th class="n">방향 적중</th><th class="n">구간 포함</th><th class="n">스킬</th></tr>
      ${bt.by_ticker.map(r => `<tr class="click ${r.ticker === pre ? 'on' : ''}" data-tk="${r.ticker}" style="${r.ticker === pre ? 'outline:1px solid var(--gold-d)' : ''}"><td>${esc(r.name)} <span class="faint num small">${r.ticker}</span></td><td>${who(S.get(r.senior))}</td><td class="n">${r.n}</td><td class="n">${r.hit}%</td><td class="n">${r.cover}%</td><td class="n ${r.enough ? (r.skill > 0 ? 'up' : 'down') : ''}">${r.skill > 0 ? '+' : ''}${r.skill?.toFixed(3)}${r.enough ? '' : ' <span class="faint small">표본 부족</span>'}</td></tr>`).join('')}</table></div>`;
      tb.querySelectorAll('[data-tk]').forEach(r => r.onclick = e => { if (!e.target.closest('[data-staff]')) location.hash = `#/stock/${r.dataset.tk}`; });
    }
    if (k === 'who') tb.innerHTML = `<p class="small muted">개인 예측(애널리스트 조정)이 가동되기 전이라 직원 성적은 담당 종목의 기준 예측 성적으로 대신 보입니다. 파워 점수는 ${esc(S.note)}.</p>
      <table class="t"><tr><th>데스크</th><th>과장</th><th class="n">표본</th><th class="n">방향 적중</th><th class="n">구간 포함</th><th class="n">스킬</th><th class="n">파워</th></tr>
      ${bt.by_desk.map(r => `<tr><td>${esc(r.name)}</td><td>${who(S.get(r.head))}</td><td class="n">${r.n}</td><td class="n">${r.hit}%</td><td class="n">${r.cover}%</td><td class="n">${r.skill > 0 ? '+' : ''}${r.skill?.toFixed(3)}</td><td class="n">${S.get(r.head).power}</td></tr>`).join('')}</table>`;
    if (k === 'les') tb.innerHTML = `<div class="empty"><b>교훈 없음</b>주간 오차 분석 회의(토요일)는 로드맵 6단계에서 가동됩니다. 회의가 열리면 무엇을 틀렸고 무엇을 바꿨는지가 이곳에 남습니다.</div>`;
  };
  bindTabs(main, draw); draw(pre ? 'tk' : 'all');
}

function calib(bins) {
  const Wd = 360, Hd = 260, P = 34, X = v => P + v / 100 * (Wd - P - 10), Y = v => Hd - P + -v / 100 * (Hd - P - 10);
  return `<svg viewBox="0 0 ${Wd} ${Hd}" style="width:100%;max-width:420px;display:block" role="img" aria-label="보정 곡선">
    ${[0, 25, 50, 75, 100].map(v => `<line x1="${X(0)}" x2="${X(100)}" y1="${Y(v)}" y2="${Y(v)}" stroke="#2e2a24"/><text x="${P - 6}" y="${Y(v) + 4}" font-size="10" fill="#6f675a" text-anchor="end" font-family="Jost">${v}</text><text x="${X(v)}" y="${Hd - 14}" font-size="10" fill="#6f675a" text-anchor="middle" font-family="Jost">${v}</text>`).join('')}
    <line x1="${X(0)}" y1="${Y(0)}" x2="${X(100)}" y2="${Y(100)}" stroke="#6f675a" stroke-dasharray="3 4"/>
    ${bins.map(b => `<circle cx="${X(b.mid)}" cy="${Y(b.freq)}" r="${4 + Math.min(8, Math.log10(b.n) * 2)}" fill="rgba(201,162,75,.5)" stroke="#e2c27a"/><text x="${X(b.mid) + 12}" y="${Y(b.freq) + 4}" font-size="10" fill="#e2c27a" font-family="Jost">${b.bin} → ${b.freq}% (n=${b.n.toLocaleString()})</text>`).join('')}
    <text x="${X(50)}" y="${Hd - 1}" font-size="10" fill="#a39a86" text-anchor="middle">말한 상승 확률 (%)</text></svg>`;
}

// ---------------- 조직 ----------------
export async function viewOrg(main) {
  const S = await staff(); let floors;
  let cul; try { [floors, cul] = await Promise.all([api('org/floors.json'), api('org/culture.json')]); } catch (e) { return loadErr(main, e.message); }
  const flOf = room => floors.floors.find(f => f.rooms.some(r => r.id === room))?.id;
  main.innerHTML = `<div class="eyebrow">ORGANIZATION · ${S.size}명</div><h1 class="title">조직</h1>
    <p class="lede">회장 아래 본부, 연구소, 컴플라이언스의 세 갈래입니다. 성격과 관계는 누구와 협의하고 다투는지, 그리고 화면 연출에만 쓰이고, 수치의 가중에는 성적만 들어갑니다.</p>
    <button class="btn" id="of" style="margin-bottom:18px">업무·경력으로 직원 찾기</button>
    ${tabsHtml([['tree', '조직도'], ['power', '파워 순위'], ['hr', '인사 소식'], ['rel', '관계도']], 'tree')}<div id="ob"></div>`;
  main.querySelector('#of').onclick = () => openSearch();
  const ob = main.querySelector('#ob');
  const all = [...S.values()];
  const node = (s, extra = '') => `<span class="node" data-staff="${s.id}" role="button" tabindex="0">${face(s)}${esc(s.title)} <small>${esc(s.name)}</small>${extra}</span>`;
  const group = (name, list, room) => `<li><details><summary><span class="node" style="padding-left:12px">${esc(name)} <small>${list.length}명${room ? ' · ' + flOf(room) : ''}</small></span></summary>
    <ul>${list.map(s => `<li>${node(s)}</li>`).join('')}</ul>${room ? `<a class="small" style="color:var(--gold);margin-left:14px" href="#/floor/${flOf(room)}">층으로 가기 →</a>` : ''}</details></li>`;
  const by = f => all.filter(f);
  const draw = k => {
    if (k === 'tree') {
      const desks = ['bigtech', 'semi', 'growth', 'consumer', 'health'];
      ob.innerHTML = `<div class="tree"><ul><li>${node(S.get('chairman'))}<ul>
        ${group('회장 비서실', by(s => s.room === 'chair_sec'), 'chair_sec')}
        <li>${node(S.get('vc'), ' <small>본부</small>')}<ul>
          ${group('부회장 비서실', by(s => s.room === 'vc_sec'), 'vc_sec')}
          <li>${node(S.get('cio'))} ${node(S.get('ce'))} ${node(S.get('qh'))}</li>
          ${desks.map(d => `<li>${node(S.get('head_' + d))}<ul>${group('종목팀', by(s => s.room === d + '_desk'), d + '_desk')}</ul></li>`).join('')}
          <li>${node(S.get('head_macro'))}<ul>${group('거시 담당', by(s => s.room === 'macro_desk'), 'macro_desk')}</ul></li>
          ${group('유가 분석팀', by(s => s.dept === '유가 분석'), 'oil_desk')}
          ${group('여론 분석팀', by(s => s.dept === '여론 분석'), 'sns_desk')}
          ${group('감독·규제·정치·법률·뉴스 데스크', by(s => s.dept === '규제·뉴스'), 'reg_desk')}
          ${group('기술적분석', by(s => s.dept === '기술적분석'), 'ta_desk')}
          ${group('Quant', by(s => s.dept === 'Quant'), 'quant_room')}
          ${group('신종목발굴', by(s => s.dept === '신종목발굴'), 'scout_desk')}
          ${group('클라이언트', by(s => s.dept === '클라이언트'), 'client_desk')}
          ${group('HR', by(s => s.dept === 'HR'), 'hr_desk')}
          ${group('행정/서무', by(s => s.dept === '행정/서무'), 'ops_desk')}
          ${group('정보공유팀 (시사 브리핑·사내 교육)', by(s => s.dept === '정보공유'), 'brief_desk')}
        </ul></li>
        <li>${node(S.get('lab_head'), ' <small>연구소</small>')}<ul>${S.get('lab_deputy') ? `<li>${node(S.get('lab_deputy'))}</li>` : ''}${group('연구실 9개 (실장·선임연구원·연구원)', by(s => s.room === 'labs' || s.room === 'labs_b'), 'labs')}${group('해외협력실', by(s => s.room === 'situation_room'), 'situation_room')}${group('해외 지사 12곳', by(s => !!s.branch), null)}${group('연구소장 비서실', by(s => s.room === 'lab_sec'), 'lab_sec')}</ul></li>
        <li>${node(S.get('audit_head'), ' <small>컴플라이언스 · 서열 밖 거부권</small>')}<ul>${group('컴플라이언스 부문', by(s => s.room === 'compliance'), 'compliance')}${group('감사본부장 비서실', by(s => s.room === 'audit_sec'), 'audit_sec')}</ul></li>
      </ul></li></ul></div>`;
    }
    if (k === 'power') {
      const l = all.filter(s => s.rank !== '비서').sort((a, b) => b.power - a.power);
      ob.innerHTML = `<p class="small muted">${esc(S.note)}. 파워는 위원회 집계 가중치, 리포트 게재 순서, 심층 분석 배정, 회의 발언 순서, 자리, 승진 심사에 쓰입니다. 주간 채점이 가동되면(6단계) 성적으로 다시 계산되고 순위 변동이 표시됩니다.</p>
        ${l.map((s, i) => `<div class="power-row" data-staff="${s.id}"><span class="num faint">${i + 1}</span>${face(s)}<span>${esc(s.title)} <span class="faint small num">${esc(s.name)}</span></span><div class="pbar"><i style="width:${s.power}%"></i></div><span class="num">${s.power}</span></div>`).join('')}`;
    }
    if (k === 'hr') ob.innerHTML = `${cul.hr_news.map(n => `<div class="hrn"><span class="num faint">${n.date}</span><span><b>${esc(n.title)}</b><br><span class="muted">${esc(n.text)}</span></span></div>`).join('')}
      <h2 class="sec" style="margin-top:26px">이번에 합류한 팀</h2><div style="display:flex;flex-wrap:wrap;gap:8px">${all.filter(s => s.new && s.rank !== '리서치 어시스턴트').map(who).join('')}</div>
      <p class="small muted" style="margin-top:18px">승진과 강등은 HR 월간 심사(로드맵 6단계)부터 성적 근거와 함께 기록됩니다.</p>`;
    if (k === 'rel') ob.innerHTML = relGraph(S);
  };
  bindTabs(main, draw); draw('tree');
  ob.addEventListener('keydown', e => { const n = e.target.closest('[data-staff]'); if (n && e.key === 'Enter') n.click(); });
}

function relGraph(S) {
  const ids = ['chairman', 'vc', 'cio', 'ce', 'qh', 'lab_head', 'audit_head', 'head_bigtech', 'head_semi', 'head_growth', 'head_consumer', 'head_health', 'head_macro', 'ta_0', 'nvda_sr', 'lab_0', 'comp_0', 'macro_1'];
  const Wd = 760, Hd = 560, cx = Wd / 2, cy = Hd / 2;
  const pos = Object.fromEntries(ids.map((id, i) => { const a = -Math.PI / 2 + i / ids.length * Math.PI * 2, r = i === 0 ? 0 : 220; return [id, i === 0 ? [cx, cy] : [cx + Math.cos(a) * r * 1.25, cy + Math.sin(a) * r]]; }));
  const lines = [];
  for (const id of ids) {
    const s = S.get(id), p = pos[id];
    if (s.rel.mentor && pos[s.rel.mentor]) lines.push(`<line x1="${p[0]}" y1="${p[1]}" x2="${pos[s.rel.mentor][0]}" y2="${pos[s.rel.mentor][1]}" stroke="#c9a24b" stroke-width="1.2" opacity=".7"/>`);
    if (s.rel.rival && pos[s.rel.rival] && id < s.rel.rival) lines.push(`<line x1="${p[0]}" y1="${p[1]}" x2="${pos[s.rel.rival][0]}" y2="${pos[s.rel.rival][1]}" stroke="#d05555" stroke-width="1.2" stroke-dasharray="5 4"/>`);
    for (const c of s.rel.collab) if (pos[c] && id < c) lines.push(`<line x1="${p[0]}" y1="${p[1]}" x2="${pos[c][0]}" y2="${pos[c][1]}" stroke="#3ba272" stroke-width="1"/>`);
  }
  return `<div class="panel"><div style="display:flex;gap:18px;font-size:13px;flex-wrap:wrap" class="muted"><span><b style="color:var(--gold)">━</b> 사수·부사수</span><span><b style="color:var(--down)">╍</b> 경쟁</span><span><b style="color:var(--up)">━</b> 협력</span><span class="faint">주요 인물 ${ids.length}명 · 이름을 누르면 프로필</span></div>
    <svg viewBox="0 0 ${Wd} ${Hd}" style="width:100%;display:block" role="img" aria-label="관계도">${lines.join('')}
    ${ids.map(id => { const s = S.get(id), [x, y] = pos[id]; return `<g data-staff="${id}" style="cursor:pointer"><circle cx="${x}" cy="${y}" r="24" fill="#e9e2d3" stroke="#c9a24b"/><clipPath id="c-${id}"><circle cx="${x}" cy="${y}" r="23"/></clipPath>
      <image href="${facePng(s)}" x="${x - 28}" y="${y - 22}" width="56" height="50" clip-path="url(#c-${id})"/><text x="${x}" y="${y + 40}" text-anchor="middle" font-size="11.5" fill="#e8e2d5">${esc(s.title.replace('·플랫폼', ''))}</text></g>`; }).join('')}</svg></div>`;
}
import { portrait } from './chars.js';
const facePng = s => portrait(s.look, s.id);

// ---------------- 운영 ----------------
export async function viewStatus(main) {
  let s; try { s = await api('status.json'); } catch (e) { return loadErr(main, e.message); }
  main.innerHTML = `<div class="eyebrow">OPERATIONS · ${kstDate(s.date)}</div><h1 class="title">운영</h1>
    <p class="lede">오늘 자동 운영이 어디까지 진행됐고 어디서 막혔는지 그대로 보입니다. 미연동은 미연동으로, 미가동은 미가동으로 적습니다. 마지막 실행 ${kstTime(s.generated_at)} KST.</p>
    <div class="grid2"><div><h2 class="sec"><span class="rn">I</span>오늘 근무 블록</h2><table class="t"><tr><th>블록</th><th>예정</th><th>실제 시작</th><th>상태</th><th>AI</th></tr>
      ${s.blocks.map(b => `<tr><td>${esc(b.name)}${b.note ? `<div class="small faint">${esc(b.note)}</div>` : ''}</td><td class="num small">${esc(b.plan)}</td><td class="num small">${b.start || '—'}</td><td><span class="st ${b.status}">${esc(b.status)}</span></td><td class="small">${b.ai ? '사용' : '없음'}</td></tr>`).join('')}</table></div>
    <div><h2 class="sec"><span class="rn">II</span>비서실 브리핑</h2><ol class="brief">${s.briefing.map(l => `<li>${esc(l)}</li>`).join('')}</ol>
      <h2 class="sec" style="margin-top:26px"><span class="rn">III</span>데이터 제공처</h2><table class="t">${s.providers.map(p => `<tr><td>${esc(p.name)}</td><td><span class="st ${p.state}">${esc(p.state)}</span></td><td class="num small faint">${p.last ? kstTime(p.last) : ''} ${esc(p.detail || '')}</td></tr>`).join('')}</table></div></div>
    <hr class="rule"><h2 class="sec"><span class="rn">IV</span>실행 기록 (마지막 실행)</h2>
    <table class="t">${s.runs.map(r => `<tr><td>${esc(r.step)}</td><td class="num small">${kstTime(r.start)}~${kstTime(r.end)}</td><td><span class="st ${r.ok ? '완료' : '실패'}">${r.ok ? '완료' : '실패'}</span></td><td class="small faint">${esc(r.detail || '')}</td></tr>`).join('')}</table>
    <h2 class="sec" style="margin-top:26px"><span class="rn">V</span>실패·지연 기록 (최근 7일)</h2>
    ${s.failures.length ? `<table class="t">${s.failures.map(f => `<tr><td class="num small">${esc(f.start?.slice(0, 16).replace('T', ' '))}</td><td>${esc(f.step)}</td><td class="small faint">${esc(f.detail || '')}</td></tr>`).join('')}</table>` : '<div class="empty">최근 7일 실패 기록 없음</div>'}`;
}

// ---------------- 소개 ----------------
export async function viewAbout(main) {
  const S = await staff(), cul = await api('org/culture.json');
  main.innerHTML = `<div class="eyebrow">ABOUT AURUM</div><h1 class="title">정보와 논리로, 확률을 정직하게</h1>
    <p class="lede">AURUM은 라틴어로 금입니다. 지정한 개별 종목의 주가를 10개 시간 지평으로 예측하고, 그 근거와 과거 성적을 함께 공개하는 AI 리서치 회사입니다.</p>
    <section class="about-sec"><div class="lab">A<b>AURUM 정신</b></div><div><p style="font-size:20px;color:var(--gold2);margin-top:0">${esc(cul.motto)}</p>
      <ul class="credo">${cul.credo.map(c => `<li>${esc(c)}</li>`).join('')}</ul><p class="muted">${cul.ritual.map(esc).join(' · ')}</p></div></section>
    <section class="about-sec"><div class="lab">B<b>일하는 방식</b></div><div><p>리서치 하우스, 전략 컨설팅, 사모펀드의 운영 관행을 정리해 부서마다 맞는 것을 가져왔습니다.</p>
      ${cul.practice.map(p => `<h3 class="ph">${esc(p.from)} → ${esc(p.to)}</h3><ul class="muted">${p.rules.map(r => `<li>${esc(r)}</li>`).join('')}</ul>`).join('')}</div></section>
    <section class="about-sec"><div class="lab">I<b>회사 소개</b></div><div><p>직원 ${S.size}명은 모두 AI 캐릭터입니다. 애널리스트부터 회장까지 각자 성격과 분석 성향이 다르고, 성과에 따라 영향력이 달라집니다. 성격과 관계는 화면 연출과 토론 상대를 정할 뿐, 예측 수치의 가중에는 성적만 들어갑니다.</p>
      <p class="muted">커버리지 23종목 · 5개 섹터 데스크 · 미국과 파리 두 거래소 · 오늘 시가부터 5년까지 10개 지평</p></div></section>
    <section class="about-sec"><div class="lab">II<b>예측 방법</b></div><div><div class="flow">
      ${[['8F', '1 · 스크립트', '퀀트 기준 예측', '과거 수익률과 변동성으로 지평별 분포. "의견 없는 상태"의 기준선.'],
        ['5F', '2 · AI', '애널리스트 조정', '수석이 근거 등급(A·B·C)을 붙여 중앙값을 옮긴다. 등급이 낮을수록 폭이 작다.'],
        ['8F', '3 · 스크립트', '위원회 집계', '종목팀·기술적분석·거시·연구소를 과거 성적 가중(0.5~2배)으로 합친다.'],
        ['8F', '4 · 스크립트', '안정화', '작은 흔들림은 버리고, 큰 변경에는 사유를 요구한다.']].map(([f, k, b, s]) => `<button onclick="location.hash='#/floor/${f}'"><span class="k">${k}</span><b>${b}</b><span>${s}</span></button>`).join('')}
      </div><p class="small muted">지금 가동 중인 것은 1단계(퀀트 기준 예측)입니다. 장기 기대수익은 연 6%로 두고, 최근 변동성(EWMA)과 장기 변동성을 지평에 따라 섞어 50% 구간을 정합니다. 6개월 이상 지평의 상승 확률에는 그 종목이 과거 같은 기간에 실제로 오른 빈도를 섞습니다. 상장 후 250거래일 미만이면 구간을 1.5배 넓힙니다.</p></div></section>
    <section class="about-sec"><div class="lab">III<b>채점 방법</b></div><div><p>모든 예측은 발행 시각과 함께 추가 전용 원장에 기록하고 고치지 않습니다. 만기가 되면 절대 오차율, 방향 적중, 50% 구간 포함, 분위수 손실로 자동 채점합니다. 대표 성적은 기준선(어제 종가 그대로) 대비 스킬 점수입니다.</p>
      <p>긴 지평은 매일 낸 예측의 기간이 겹쳐 독립된 표본이 아닙니다. 그래서 겹침을 감안한 유효 표본 수를 함께 적고, 표본이 30 미만이면 색을 입히지 않습니다. 개장 15분 전 이후에 기록된 오늘 예측은 지각으로 표시하고 채점에서 뺍니다.</p></div></section>
    <section class="about-sec"><div class="lab">IV<b>한계와 면책</b></div><div><p>예측은 적중을 보장하지 않습니다. 단기 지평에서 기준선을 이기기는 매우 어렵고, 기준선을 못 이기는 지평은 성적표에 그대로 보입니다. 시세는 무료 제공처의 지연 시세이며, 모든 시각은 KST입니다. 빌딩 화면의 업무 연출은 이벤트 기록의 재연이고, AI 부서 가동 전의 장면은 시연으로 표시합니다.</p>
      <p style="border-left:2px solid var(--gold);padding-left:14px">AURUM의 예측은 AI가 만든 확률적 추정이며 투자 권유가 아닙니다. 투자 판단과 책임은 이용자에게 있습니다.</p></div></section>
    <section class="about-sec"><div class="lab">V<b>알림 받는 법</b></div><div><p>텔레그램 채널과 이메일 알림은 <span class="tag">미연동</span> 상태입니다. 로드맵 3단계에서 연결되며, 그 전에는 이 사이트에서 확인해 주세요. 이메일 수신은 운영자에게 요청합니다.</p>
      <p class="muted">저장소: ${REPO_URL ? `<a href="${REPO_URL}" target="_blank" rel="noopener" style="color:var(--gold)">${REPO_URL}</a>` : '공개 저장소 개설 전 (0단계)'}</p></div></section>`;
}
