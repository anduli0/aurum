import { PAGE, HOPS, api, esc, h, price, pct, chg, kstTime, hhmm, kstDate, staff, staffAt, face, who, openSearch, openModal, loadErr, REPO_URL, roleOf, signLog, prob, after , fileIssue, deskLinked, deskUnlink, nowKst, reveal, hashArg, groupAcc, byDesk, months } from './util.js';
import { justify } from './typeset.js';

const HZ = ['open', 'close', '1w', '1m', '3m', '6m', '12m', '2y', '3y', '5y'];
const roman = i => String(i + 1);
const tabsHtml = (list, on) => `<div class="tabs" role="tablist">${list.map(([k, l]) => `<button role="tab" data-tab="${k}" class="${k === on ? 'on' : ''}">${l}</button>`).join('')}</div>`;
function bindTabs(root, fn) { root.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => { try { sessionStorage.setItem('tab:' + location.hash, b.dataset.tab); } catch { } root.querySelectorAll('[data-tab]').forEach(x => x.classList.toggle('on', x === b)); fn(b.dataset.tab); }); }
// 뒤로 돌아왔을 때 보던 탭에 그대로 머문다 (이 화면에서 마지막으로 고른 탭)
function keepTab(root) { let k; try { k = sessionStorage.getItem('tab:' + location.hash); } catch { } const b = k && [...root.querySelectorAll('[data-tab]')].find(x => x.dataset.tab === k); if (b && !b.classList.contains('on')) b.click(); }
const statTag = s => ({ '채점 완료': 'green', '지각': 'red', '미성숙': '', '진행 중': 'gold' }[s] ?? '');

// ---------------- 종목 보드 ----------------
export async function viewStocks(main) {
  let sm, uni, req; const S = await staff();
  try { [sm, uni, req] = await Promise.all([api('summary.json'), api('universe.json'), api('requests.json')]); } catch (e) { return loadErr(main, e.message); }
  const st = { desk: 'all', ex: 'all', sort: 'desk' };
  main.innerHTML = h`<div class="eyebrow">분석 대상 종목 ${uni.stocks.length}개 · 데스크 5곳</div>
    <h1 class="title">종목 보드</h1>
    <div class="board-ctrl">
      <div class="chips tabrow" id="f-desk"><button data-v="all" class="on">전체 데스크</button>${uni.desks.map(d => `<button data-v="${d.id}">${esc(d.name)}</button>`).join('')}</div>
      <details class="acc opt"><summary><span>거래소 · 정렬</span><span class="muted small" id="optv">전 거래소 · 데스크순</span></summary>
        <div class="opt-b"><div class="chips" id="f-ex"><button data-v="all" class="on">전 거래소</button><button data-v="US">미국</button><button data-v="PA">파리</button></div>
        <div class="chips" id="f-sort"><button data-v="desk" class="on">데스크순</button><button data-v="p">상승 확률순</button><button data-v="conf">신뢰도순</button></div></div></details>
      <span style="margin-left:auto;display:flex;gap:10px;align-items:center;flex-wrap:wrap"><button class="btn" id="req">종목 추가·삭제</button>
      </span>
    </div>
    <div id="board"></div>
    <hr class="rule"><h2 class="sec"><span class="rn">REQ</span>종목 요청 현황</h2>
    ${req.items.length ? `<div class="scroll-x"><table class="t"><tr><th>접수</th><th>종목</th><th>결과</th><th>내용</th></tr>${req.items.map(x => `<tr><td class="num small">${kstTime(x.at)}</td><td>${x.ticker && x.status === '편입' ? `<a href="#/stock/${x.ticker}" style="color:var(--acc)">${esc(x.name || x.q)}</a>` : esc(x.name || x.q)}</td><td>${reqTag(x.status)}</td><td class="small">${esc(x.reason)}</td></tr>`).join('')}</table></div>` : `<div class="empty"><b>접수된 요청이 없습니다</b>${esc(req.note)}</div>`}`;
  const desks = Object.fromEntries(uni.desks.map(d => [d.id, d]));
  const card = c => {
    const s = S.get(c.senior), cl = c.close, m = c.m12;
    return `<a class="card" href="#/stock/${c.ticker}">
      <div class="row"><span><span class="nm">${esc(c.name)}</span> <span class="tk">${c.ticker} · ${c.exchange === 'Euronext Paris' ? 'PARIS' : esc(c.exchange)}</span></span></div>
      <div class="row"><span class="px">${price(c.price, c.currency)}</span>${chg(c.chg)}</div>
      <div class="kv"><span>오늘 종가 예측</span><b>${cl.median ? `${price(cl.median, c.currency)}` : `<span class="faint">${esc(cl.status)}</span>`}</b>
        <span>12개월 목표가</span><b>${m.chg != null ? `${price(m.median, c.currency)} <span class="${m.chg > 0 ? 'up' : 'down'}">${pct(m.chg)}</span>` : '—'}</b>
        <span>12개월 후 방향</span><b>${prob(m.p_up, m.conf_hit)}</b><span>신뢰도</span><b>${esc(m.conf || '—')}</b></div>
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
      const mine = cs.filter(c => c.desk === d.id), up = mine.filter(c => (c.m12.p_up || 0) >= 50).length;
      return `<details class="acc desk-acc" ${i === 0 || st.desk !== 'all' ? 'open' : ''}><summary><span class="da-l"><span class="eyebrow">${roman(i)} · ${d.floor}</span><b>${esc(d.name)} 데스크</b><span class="who">${who(hd)}</span></span>
        <span class="da-r"><b>${mine.length}종목</b><small><span class="up">▲ ${up}</span> <span class="down">▼ ${mine.length - up}</span></small></span></summary>
        <div class="cards">${mine.map(card).join('')}</div></details>`;
    }).join('');
  };
  for (const [id, k] of [['f-desk', 'desk'], ['f-ex', 'ex'], ['f-sort', 'sort']]) main.querySelectorAll(`#${id} button`).forEach(b => b.onclick = () => { st[k] = b.dataset.v; main.querySelectorAll(`#${id} button`).forEach(x => x.classList.toggle('on', x === b)); main.querySelector('#optv').textContent = [...main.querySelectorAll('#f-ex .on, #f-sort .on')].map(x => x.textContent).join(' · '); draw(); });
  draw();
  main.querySelector('#board').addEventListener('click', e => { if (e.target.closest('[data-staff]')) e.preventDefault(); });
}
const avgPower = (S, desk) => { const l = [...S.values()].filter(s => s.dept === 'RA 미시' && s.room === `${desk}_desk`); return l.reduce((a, s) => a + s.power, 0) / Math.max(1, l.length); };

// ---------------- 종목 상세 ----------------
// 회사 판단: 퀀트 기준 위에 종목팀 의견을 파워로 가중해 얹은 수치와, 누가 어떤 근거로 어느 쪽에 걸었는지
function houseView(f, S) {
  const H = Object.values(f.house || {}); if (!H.length) return '';
  const call = v => v.target ? `<b class="${v.tilt > 0 ? 'up' : v.tilt < 0 ? 'down' : ''}">${price(v.target, f.currency)}</b>` : v.tilt > 0 ? '<span class="up">상향</span>' : v.tilt < 0 ? '<span class="down">하향</span>' : '동의';
  return `<div style="margin-top:22px"><h2 class="sec">목표가를 정한 사람들</h2>
    ${H.slice().reverse().map((r, i) => `<details class="acc hv" ${i ? '' : 'open'}><summary><span><b>${esc(r.label)} ${price(r.median, f.currency)}</b><br><span class="muted small">산식만으로는 ${price(r.baseline.median, f.currency)} · 의견 ${r.views.length}건</span></span></summary>
      ${r.drivers ? `<table class="t steps"><tr><td>퀀트 산식이 낸 값 <small class="faint">견줄 기준</small></td><td class="n">${price(r.baseline.median, f.currency)}</td></tr>${Object.entries(r.drivers).map(([k, v]) => `<tr><td>${esc(k)}</td><td class="n ${v > 0 ? 'up' : 'down'}">${v > 0 ? '+' : ''}${v.toFixed(1)}%p</td></tr>`).join('')}<tr><td><b>회사 목표가</b></td><td class="n"><b>${price(r.median, f.currency)}</b></td></tr></table>` : ''}
      <ul>${r.views.map(v => `<li><div><button class="facebtn" data-staff="${v.id}">${face(S.get(v.id))}<span>${esc(S.get(v.id)?.title || v.id)}</span></button>${call(v)}</div><p>${esc(v.reason)}</p>${v.drivers ? `<small>${Object.entries(v.drivers).map(([k, x]) => `${esc(k)} ${x > 0 ? '+' : ''}${x}%p`).join(' · ')}</small>` : ''}${v.doc ? '<small>결재선에서 상사의 지적을 받고 고친 가격</small>' : ''}${v.why?.length ? `<small>퀀트 총괄${S.get('qh') ? ` ${esc(S.get('qh').name)}` : ''}의 집계 기준으로 ${Math.round(v.q * 100)}% 반영: ${v.why.map(esc).join(', ')}</small>` : ''}</li>`).join('')}</ul></details>`).join('')}
    <p class="small muted">만기에 산식보다 실제 가격에 가까웠으면 평판과 파워가 오르고, 멀었으면 깎입니다. 낮에 낸 가격은 다음 종가의 목표가부터 들어갑니다.</p></div>`;
}

export async function viewStock(main, tk) {
  let f, reps, track, sx; const S = await staff();
  try { [f, reps, track, sx] = await Promise.all([api(`forecast/${tk}.json`), api('reports/index.json'), api('track/summary.json'), api('stress.json').catch(() => null)]); }
  catch (e) { return loadErr(main, `${tk}: ${e.message}`); }
  const st = { hz: '3m', tab: 'fc' }; // 처음 보이는 시점: 사업의 변화가 드러날 만큼 길고, 맞힐 확률이 아직 남아 있는 3개월
  const cur = f.currency;
  main.innerHTML = h`<div class="stock-head"><div>
      <div class="eyebrow">${esc(f.desk_name)} 데스크 · ${esc(f.exchange)} · ${f.currency}</div>
      <h1 class="title">${esc(f.name)} <span class="num faint" style="font-size:20px">${f.ticker}</span></h1>
      <div class="team-line">${who(S.get(f.senior))}${f.team.slice(1).map(x => who(S.get(x))).join('')}${who(S.get(f.head))}</div>
      ${f.removed ? `<p class="desk-now"><b>분석 대상에서 뺀 종목</b>${+f.removed.slice(5, 7)}월 ${+f.removed.slice(8)}일에 뺐습니다. 새 예측은 내지 않고, 이미 낸 예측은 만기까지 채점합니다.</p>` : ''}<p class="small muted" style="margin:10px 0 0">다음 실적 발표: ${esc(f.next_event)} ${f.tags.map(t => `<span class="tag gold">${esc(t)}</span>`).join(' ')}</p>
    </div><div style="text-align:right"><div class="px">${price(f.price, cur)}</div><div class="small muted">${f.live ? '장중 지연 시세' : f.price_date + ' 종가 · 지연 시세'} ${kstTime(f.quote_time)} KST</div></div></div>
    ${tabsHtml([['fc', '예측'], ['rep', '리포트'], ['src', '근거 자료'], ['score', '성적']], 'fc')}<div id="body"></div>`;
  const body = main.querySelector('#body');
  const H = Object.fromEntries(f.horizons.map(x => [x.hz, x]));
  const drawFc = () => {
    const sel = H[st.hz];
    body.innerHTML = `<div id="tgt">${targetBox(f, st.hz)}</div>
      <h2 class="sec" style="margin-top:22px">기간별 목표가</h2><ul class="fl">${f.horizons.map(x => x.median == null ? `<li class="off"><div><b>${esc(x.label)}</b></div><div>${esc(x.status)}</div></li>` :
        `<li class="${x.hz === st.hz ? 'on' : ''}"><div><b>${esc(x.label)}</b><small>${x.target.slice(2).replaceAll('-', '.')}</small></div><div><b class="clickable" data-why="${x.hz}">${price(x.median, cur)}</b>${chg(x.chg)}</div>
        <div class="fl-p"><span class="${x.p_up >= 50 ? 'up' : 'down'}">${x.p_up >= 50 ? `오를 확률 ${x.p_up}%` : `내릴 확률 ${100 - x.p_up}%`}</span><small>신뢰도 ${esc(x.conf)}${x.conf_hit != null ? ` · 과거 적중 ${Math.round(x.conf_hit)}%` : ''}</small></div>${x.status !== '진행 중' || x.stage && x.stage !== '정기' ? `<div class="fl-t"><span class="tag ${statTag(x.status)}">${esc(x.status)}</span>${x.stage && x.stage !== '정기' ? ` <span class="tag">${esc(x.stage)}</span>` : ''}</div>` : ''}</li>`).join('')}</ul>
      <p class="small faint">발행 ${sel?.issued_at ? kstDate(sel.issued_at) + ' ' + hhmm(sel.issued_at) : '—'} KST. 수치를 누르면 변경 사유가 보입니다.<br>목표가는 그날의 종가를 가격 하나로 짚은 것이고, 틀릴 수 있습니다. 5% 범위는 목표가에서 위로 2.5%, 아래로 2.5%까지입니다. 확률은 그 종목이 평소 얼마나 흔들리는지로 셈합니다.</p>
      ${houseView(f, S)}
      ${(x => x ? `<div class="panel" style="margin-top:16px"><h2 class="sec">스트레스테스트</h2><p>과거 최악의 한 달 <b class="down">${x.worst_1m}%</b>, 하위 1% 한 달 <b class="down">${x.tail1_1m}%</b>${x.band_lo_1m != null ? `. 1개월 재검토선의 아래쪽은 ${x.band_lo_1m}%로, 1% 꼬리 충격보다 ${x.gap}%p 얕습니다` : ''}.</p><p class="small muted">스트레스테스트 시나리오팀 · 과거 ${x.obs}개 한 달 구간</p></div>` : '')((sx?.rows || []).find(r => r.ticker === tk))}
      <div class="grid2" style="margin-top:22px">
        <div class="panel"><h2 class="sec"><span class="rn">I</span>핵심 근거</h2><ol class="facts">${f.facts.map(x => `<li>${fnLink(esc(x), f)}</li>`).join('')}</ol>
          <h2 class="sec" style="margin-top:20px"><span class="rn">II</span>반증 조건</h2><ul class="facts" style="list-style:none">${f.counter.map(x => `<li>${esc(x)}</li>`).join('')}</ul></div>
        </div>`;
    bindHz(body.querySelector('#tgt'), h => { st.hz = h; drawFc(); });
    body.querySelectorAll('[data-why]').forEach(b => b.onclick = () => why(f, b.dataset.why, S));
  };
  const drawRep = () => {
    const mine = reps.filter(r => r.tickers.includes(f.ticker));
    body.innerHTML = mine.length ? mine.sort((a, b) => (b.tickers.length === 1) - (a.tickers.length === 1)).map(repItem(S)).join('') : '<div class="empty"><b>리포트 없음</b>다음 실행 때 발행됩니다.</div>';
  };
  const drawSrc = () => {
    const bz = f.business || [], own = new Set(bz.map(b => b.part));
    body.innerHTML = `${bz.length ? `<h2 class="sec">사업 분석</h2>${f.thesis ? `<div class="thesis"><span>투자 포인트</span><p>${esc(f.thesis)}</p></div>` : ''}<div class="hv">${bz.map((b, i) => `<details class="acc" ${!i && b.items.length ? 'open' : ''}><summary><span><b>${esc(b.part)}</b></span><span class="muted small">${b.items.length ? esc(b.items.map(x => x.at).sort().at(-1).slice(0, 7).replace('-', '.')) + ' 자료까지' : '아직 없음'}</span></summary>
        ${b.items.length ? b.items.map(x => `<article class="bz"><h3>${esc(x.name)}</h3><p>${esc(x.fact)}</p><div class="bz-j"><span>${esc(S.get(x.by)?.title || '사업 담당')}의 판단</span><p>${esc(x.read)}</p></div><a href="${esc(x.url)}" target="_blank" rel="noopener">${x.grade === '원문' ? '<i class="tag green">회사·기관 원문</i>' : '<i class="tag">취재·조사</i>'}<span>${esc(x.publisher)} · ${esc(x.at.replaceAll('-', '.'))}${x.stale ? ' · 반년 지난 자료' : ''}</span></a></article>`).join('') : '<article class="bz"><p class="muted">사업 담당이 아직 원문으로 확인하지 못했습니다.</p></article>'}</details>`).join('')}</div>` : ''}
      <div class="grid2" style="margin-top:22px"><div class="panel"><h2 class="sec">그 밖의 자료철</h2>
      <table class="t">${f.dossier.filter(d => !own.has(d.item)).map(d => `<tr><td>${esc(d.item)}</td><td><span class="tag ${d.state === '확인' ? 'green' : d.state === '일부 확인' ? 'gold' : 'red'}">${esc(d.state)}</span></td><td class="small">${esc(d.note)}${(d.links || []).length ? `<div class="faint">${d.links.map(l => `<a href="${esc(l.url)}" target="_blank" rel="noopener" style="color:var(--acc)">${esc(l.source || '보도')}</a>`).join(' · ')}</div>` : ''}</td></tr>`).join('')}</table>
      <p class="small muted" style="margin-top:10px">'일부 확인'은 수치나 보도 분류까지만 보고 원문은 보지 못했다는 뜻입니다.</p></div>
      <div class="panel"><h2 class="sec"><span class="rn">#</span>출처</h2><ol class="sources">${[...f.sources, { n: 2, name: 'Yahoo Finance 재무제표', url: `https://finance.yahoo.com/quote/${f.ticker}/financials` }, { n: 3, name: 'Google 뉴스 검색 (보도 분류)', url: 'https://news.google.com/' }].map(s => `<li id="src-${s.n}">[${s.n}] ${esc(s.name)} · <a href="${esc(s.url)}" target="_blank" rel="noopener" style="color:var(--acc)">링크</a></li>`).join('')}</ol>
      </div></div>`;
  };
  const drawScore = () => {
    const rows = ['open', 'close', '1w', '1m', '3m', '6m', '12m'].map(k => ({ hz: k, label: H[k]?.label || k, ...(f.track[k] || {}) }));
    body.innerHTML = `<p class="small muted"><b>소급 산출</b>: 같은 산식으로 과거를 다시 계산한 값입니다. 실제 원장 성적과 섞지 않습니다.</p>
      ${trackTable(rows)}<div class="chart-box">${overlayChart(f)}</div>
      <a class="btn ghost" href="#/track?ticker=${f.ticker}">성적표에서 보기 →</a>`;
  };
  const draw = () => ({ fc: drawFc, rep: drawRep, src: drawSrc, score: drawScore })[st.tab]();
  bindTabs(main, t => { st.tab = t; draw(); }); keepTab(main);
  draw();
}

const fnLink = (s, f) => s.replace(/\[(\d+)\]/g, (_, n) => `<a class="fn" href="${esc(f.sources[n - 1]?.url || '#')}" target="_blank" rel="noopener" title="${esc(f.sources[n - 1]?.name || '')}">[${n}]</a>`);

function why(f, hz, S) {
  const x = f.horizons.find(y => y.hz === hz), cur = f.currency;
  const prev = f.history.filter(r => r.hz === hz);
  openModal(`<div class="sheet-body"><div class="eyebrow">${esc(f.name)} · ${esc(after(x.label))} · 변경 사유</div>
    <h2 class="title" style="font-size:22px">${price(x.median, cur)} <span class="small muted">±10% ${price(x.near['20'][0], cur)}~${price(x.near['20'][1], cur)} · 그 안에서 끝날 확률 ${x.near['20'][2]}%</span></h2>
    <dl class="kv2"><dt>직전 예측</dt><dd class="num">${x.prev_median ? price(x.prev_median, cur) : '없음 (첫 예측)'}</dd>
    <dt>바뀐 폭</dt><dd>${x.prev_median ? chg((x.median / x.prev_median - 1) * 100, 2) : '—'}</dd>
    <dt>사유</dt><dd>${esc(x.reason)}</dd><dt>결재자</dt><dd>${who(S.get('quant_0'))} </dd></dl>
    <div class="eyebrow" style="margin-top:18px">이 기간의 원장 기록 (최근)</div>
    <table class="t">${prev.slice(-8).reverse().map(r => `<tr><td class="num small">${kstDate(r.issued_at)} ${hhmm(r.issued_at)}</td><td class="n">${price(r.median, cur)}</td><td class="small muted">${esc(r.reason)}</td></tr>`).join('')}</table></div>`);
}

const BAND = [['5', .5], ['10', .34], ['20', .22], ['30', .12]];  // 범위의 폭 %. 5% 범위는 목표가에서 위로 2.5%, 아래로 2.5%. 표의 색 표시와 차트가 같은 색이다
// 목표가와 ±5·10·30% 가격, 기간 고르기, 차트
// 시점 고르기: 열 개를 단기·중기·장기로 묶고, 고른 갈래의 시점만 보인다
const SPAN = [['단기', ['open', 'close', '1w']], ['중기', ['1m', '3m', '6m']], ['장기', ['12m', '2y', '3y', '5y']]], FIRST = { 단기: '1w', 중기: '3m', 장기: '12m' };
const hzPick = (f, hz) => { const H = k => f.horizons.find(x => x.hz === k), has = k => H(k)?.median != null, G = SPAN.map(([n, L]) => [n, L.filter(k => has(k) || H(k) && n === '단기')]).filter(g => g[1].some(has)), on = G.find(g => g[1].includes(hz)) || G[0]; // 시가·종가 예측은 장이 쉬는 날에도 자리를 지키고 까닭을 적는다
  return `<div data-hzs><div class="co-sets three">${G.map(([n, L]) => `<button data-h="${has(FIRST[n]) ? FIRST[n] : L.find(has)}" class="${n === on[0] ? 'on' : ''}">${n}</button>`).join('')}</div><div class="chips hz">${on[1].map(k => has(k) ? `<button data-h="${k}" class="${k === hz ? 'on' : ''}">${esc(H(k).label)}</button>` : `<button disabled title="${esc(H(k).status || '')}">${esc(H(k).label)} <small>${esc(H(k).status || '없음')}</small></button>`).join('')}</div></div>`; };
const opc = c => !c ? '' : (c.endsWith('매수') ? 'up' : c.endsWith('매도') ? 'down' : '') + (c.startsWith('적극') ? ' max' : ''); // 의견 다섯 단계의 색
function targetBox(f, hz) {
  const sel = f.horizons.find(x => x.hz === hz), cur = f.currency;
  return `${sel?.median ? `<div class="tp"><div class="tp-h"><span>${esc(sel.label)} 목표가</span><b>${price(sel.median, cur)}</b><em>${chg(sel.chg)}</em>${sel.call ? `<span class="op ${opc(sel.call)}">${sel.call}</span>` : ''}</div>${sel.call ? `<p class="op-n">${sel.called ? `${esc(after(sel.label))}를 보고 담당자들이 낸 의견일 뿐이며,` : '담당자가 아직 의견을 내지 않아 목표가로만 매긴 것이며,'} 사고팔라는 권유가 아닙니다.</p>` : ''}
      <div class="tp-b"><p><span>목표가를 가운데 둔 폭</span>이 안에서 끝날 확률</p>${BAND.map(([b, o]) => `<div><i style="background:rgba(27,79,156,${o})"></i><b>${b}%</b><span>${sel.near[b].slice(0, 2).map(v => price(v, cur)).join(' ~ ')}</span><em><u style="width:${sel.near[b][2]}%"></u></em><strong>${sel.near[b][2]}%</strong></div>`).join('')}</div></div>` : ''}${hzPick(f, hz)}
      <div class="chart-box">${fanChart(f, hz)}</div>`;
}
const bindHz = (el, pick) => el.querySelectorAll('[data-hzs] button').forEach(b => b.onclick = () => pick(b.dataset.h));

// 부채꼴 차트: 과거 가격선 뒤로 고른 기간의 목표가와 그 ±5·10·30% 가격. 가격은 오른쪽 끝에 적는다
function fanChart(f, sel) {
  const sm = window.innerWidth <= 760, Wd = sm ? 430 : 860, Hd = sm ? 370 : 340, fs = sm ? 14 : 13.5;
  const hist = f.chart.d.map((d, i) => [Date.parse(d), f.chart.c[i]]);
  const order = HZ.indexOf(sel);
  const pts = f.horizons.filter(x => x.median != null && HZ.indexOf(x.hz) <= order && x.hz !== 'open');
  const end = pts.find(p => p.hz === sel);
  const x0 = hist[0][0], last = hist[hist.length - 1][0];
  const x1 = Math.max(last + 86400e3 * 5, ...pts.map(p => Date.parse(p.target)));
  const vals = [...hist.map(p => p[1]), ...pts.map(p => p.median), ...(end ? end.near['30'].slice(0, 2) : [])];
  const y0 = Math.min(...vals) * 0.96, y1 = Math.max(...vals) * 1.03;
  const raw = (y1 - y0) / 6, mag = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map(k => k * mag).find(s => s >= raw);  // 읽기 좋은 눈금
  const yt = []; for (let v = Math.ceil(y0 / step) * step; v <= y1; v += step) yt.push(v);
  const axis = v => price(v, f.currency).replace(step >= 1 ? /\.\d+$/ : /$^/, '');
  const wide = s => s.length * fs * .6;  // 글자가 잘리지 않게 가장 긴 가격에 맞춰 여백을 잡는다
  const tag = end ? [...BAND.slice().reverse().map(([b]) => [end.near[b][1], `+${b / 2}%`]), [end.median, ''], ...BAND.map(([b]) => [end.near[b][0], `−${b / 2}%`])].map(([v, b]) => ({ v, b, s: price(v, f.currency) })) : [];
  const P = { l: Math.max(...yt.map(v => wide(axis(v)))) + 12, r: tag.length ? Math.max(...tag.map(g => wide(g.s))) + fs * 2.7 + 20 : sm ? 12 : 20, t: 30, b: sm ? 34 : 30 };
  const X = t => P.l + (t - x0) / (x1 - x0) * (Wd - P.l - P.r), Y = v => P.t + (1 - (v - y0) / (y1 - y0)) * (Hd - P.t - P.b);
  if (tag.length) {  // 목표가를 가운데 두고 위아래로 겹치지 않게 벌린다
    const gap = fs + 3, m = BAND.length;
    tag.forEach(g => g.y = Y(g.v));
    for (let i = m - 1; i >= 0; i--) tag[i].y = Math.min(tag[i].y, tag[i + 1].y - gap);
    for (let i = m + 1; i < tag.length; i++) tag[i].y = Math.max(tag[i].y, tag[i - 1].y + gap);
    const off = Math.max(0, P.t - tag[0].y) - Math.max(0, tag.at(-1).y - (Hd - P.b));
    tag.forEach(g => g.y += off);
  }
  const lp = hist[hist.length - 1];
  const area = k => { const x = X(Date.parse(end.target)), [lo, hi] = end.near[k]; return `${X(lp[0])},${Y(lp[1])} ${x},${Y(hi)} ${x},${Y(lo)}`; };
  const years = []; for (let y = new Date(x0).getFullYear() + 1; Date.UTC(y, 0, 1) < x1; y++) years.push(Date.UTC(y, 0, 1));
  const ex = Wd - P.r;
  return `<svg viewBox="0 0 ${Wd} ${Hd}" role="img" aria-label="${esc(f.name)} 가격과 목표가${end ? `. ${esc(end.label)} 목표가 ${price(end.median, f.currency)}, 그 ±10%인 ${end.near['20'].slice(0, 2).map(v => price(v, f.currency)).join('에서 ')} 안에서 끝날 확률 ${end.near['20'][2]}%` : ''}">
    ${yt.map(v => `<line x1="${P.l}" x2="${ex}" y1="${Y(v)}" y2="${Y(v)}" stroke="#e6e9ee"/><text x="${P.l - 7}" y="${Y(v) + fs * .35}" text-anchor="end" font-size="${fs}" fill="#6b7684">${axis(v)}</text>`).join('')}
    ${years.map(t => `<line x1="${X(t)}" x2="${X(t)}" y1="${P.t}" y2="${Hd - P.b}" stroke="#e6e9ee" stroke-dasharray="2 4"/><text x="${X(t)}" y="${Hd - 10}" text-anchor="middle" font-size="${fs}" fill="#6b7684">${new Date(t).getFullYear()}</text>`).join('')}
    ${end ? [['30', .1], ['20', .12], ['10', .16], ['5', .22]].map(([k, o]) => `<polygon points="${area(k)}" fill="rgba(27,79,156,${o})"/>`).join('') : ''}
    <polyline points="${[[lp[0], lp[1]], ...pts.map(p => [Date.parse(p.target), p.median])].map(p => `${X(p[0])},${Y(p[1])}`).join(' ')}" fill="none" stroke="#1b4f9c" stroke-width="1.6" stroke-dasharray="5 4"/>
    <polyline points="${hist.map(p => `${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join(' ')}" fill="none" stroke="#191f28" stroke-width="${sm ? 1.8 : 1.4}"/>
    ${end ? `<line x1="${ex}" x2="${ex}" y1="${Y(end.near['30'][0])}" y2="${Y(end.near['30'][1])}" stroke="#1b4f9c" stroke-width="2"/>` : ''}${pts.map(p => `<circle cx="${X(Date.parse(p.target))}" cy="${Y(p.median)}" r="${p.hz === sel ? 4.5 : 2.6}" fill="${p.hz === sel ? '#1b4f9c' : '#0f0e0c'}" stroke="#1b4f9c"/>`).join('')}
    ${tag.map(g => `<polyline points="${ex + 3},${Y(g.v)} ${ex + 12},${g.y}" fill="none" stroke="#1b4f9c" stroke-width=".8" opacity=".6"/><text x="${ex + 15}" y="${g.y + fs * .35}" font-size="${g.b ? fs : fs + 1}" font-weight="${g.b ? 400 : 700}" fill="#1b4f9c">${g.b ? `<tspan fill="#6b7684" font-size="${fs - 2}">${g.b}</tspan> ` : ''}${g.s}</text>`).join('')}
    ${end ? `<text x="${ex}" y="16" text-anchor="end" font-size="${fs}" font-weight="700" fill="#1b4f9c">${esc(after(end.label))} · 오를 확률 ${end.p_up}%</text>` : ''}
    <circle cx="${X(lp[0])}" cy="${Y(lp[1])}" r="3.5" fill="#191f28"/>
  </svg>`;
}

function overlayChart(f) {
  // 한 달 전 값의 ±10%와 실제 가격 (1개월 기준 예측은 그날의 값과 거의 같다)
  const d = f.chart.d, c = f.chart.c, n = d.length;
  const sm = window.innerWidth <= 760, Wd = sm ? 430 : 860, Hd = sm ? 300 : 220, P = { l: 12, r: 12, t: sm ? 44 : 14, b: 24 }, fs = sm ? 13.5 : 11;
  const y0 = Math.min(...c) * 0.85, y1 = Math.max(...c) * 1.15;
  const X = i => P.l + i / (n - 1) * (Wd - P.l - P.r), Y = v => P.t + (1 - (v - y0) / (y1 - y0)) * (Hd - P.t - P.b);
  const segs = [];
  for (let i = 30; i + 21 < n; i += 10) {
    const lo = c[i] * .9, hi = c[i] * 1.1, inn = c[i + 21] >= lo && c[i + 21] <= hi;
    segs.push(`<line x1="${X(i + 21)}" x2="${X(i + 21)}" y1="${Y(lo)}" y2="${Y(hi)}" stroke="${inn ? '#12a150' : '#d64545'}" stroke-width="3" opacity=".6"/><circle cx="${X(i + 21)}" cy="${Y(c[i + 21])}" r="2.2" fill="${inn ? '#12a150' : '#d64545'}"/>`);
  }
  return `<svg viewBox="0 0 ${Wd} ${Hd}" role="img" aria-label="한 달 전 값의 ±10%와 실제 가격"><text x="${P.l}" y="${sm ? 16 : 12}" font-size="${fs}" fill="#6b7684">${sm ? `<tspan x="${P.l}">한 달 전 값의 ±10%(막대)와 실제 종가(점)</tspan><tspan x="${P.l}" dy="17">초록 포함, 빨강 이탈` : "한 달 전 값의 ±10%(막대)와 실제 종가(점). 초록은 안, 빨강은 밖"}</text>
    <polyline points="${c.map((v, i) => `${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join(' ')}" fill="none" stroke="#8b95a1" stroke-width="1"/>${segs.join('')}</svg>`;
}

function trackTable(rows) {
  return `<div class="scroll-x"><table class="t wide"><tr><th>기간</th><th class="n">표본</th><th class="n">유효 표본</th><th class="n">평균 오차</th><th class="n">기준선 오차</th><th class="n">방향 적중</th><th class="n">5% 범위</th><th class="n">10% 범위</th><th class="n">20% 범위</th><th class="n">스킬</th></tr>
  ${rows.map(r => r.n ? `<tr><td>${esc(r.label)}</td><td class="n">${r.n.toLocaleString()}</td><td class="n">${r.n_eff}</td><td class="n">${r.mae}%</td><td class="n">${r.rw_mae}%</td>
    <td class="n">${r.hit}%</td>${[5, 10, 20].map(b => r[`near${b}`] == null ? '<td class="n">—</td>' : `<td class="n">${Math.round(r[`near${b}`])}% <span class="faint small">예고 ${Math.round(r[`say${b}`])}%</span></td>`).join('')}
    <td class="n ${r.enough ? (r.skill > 0 ? 'up' : r.skill < 0 ? 'down' : '') : ''}">${r.skill > 0 ? '+' : ''}${r.skill?.toFixed(3)}${r.enough ? '' : ` <span class="faint small">표본 부족</span>`}</td></tr>` :
    `<tr><td>${esc(r.label)}</td><td colspan="9" class="faint">표본 없음 (n=0)</td></tr>`).join('')}</table></div>`;
}

// ---------------- 리포트 ----------------
const repItem = S => r => {
  const a = S.get(r.author);
  return `<div class="rep-item"><div class="dt">${kstDate(r.date)}</div><div><a class="tt" href="#/report/${r.id}">${esc(r.title)}</a>
    <div class="line"><span class="tag gold">${esc(r.kind_name)}</span>${who(a)}<span class="faint">결재선 ${r.approval.map(x => esc(S.get(x.who)?.title || '')).join(' → ')}</span>
    ${r.tickers.map(t => `<a class="tag" href="#/stock/${t}">${t}</a>`).join('')}</div></div></div>`;
};

export async function viewReports(main) {
  let idx, uni; const S = await staff();
  try { [idx, uni] = await Promise.all([api('reports/index.json'), api('universe.json')]); } catch (e) { return loadErr(main, e.message); }
  const tabs = [['all', '전체'], ['daily', '통합 리포트'], ['notes', '종목 노트'], ['industry', '산업 리포트'], ['trends', '유가·거시·발언'], ['research', '연구소'], ['quant', '퀀트 일보']], short = { daily: '통합', notes: '종목', industry: '산업', trends: '거시', quant: '퀀트' };
  const empty = { all: ['리포트 없음', ''], daily: ['AURUM 데일리는 아직 발행 전입니다', '결재선(애널리스트 → 수석 → 과장 → C-Level → 컴플라이언스 → 부회장 → 회장)은 로드맵 3단계에서 가동됩니다.'],
    notes: ['애널리스트 노트 없음', '종목 담당 수석이 쓴 예측 노트가 결재를 마치면 여기에 나옵니다.'],
    trends: ['동향 보고 없음', '일일 종합(규제·뉴스, 거시), 해외 사무소 주간 동향, 주간 외신 동향은 3단계와 6단계에서 가동됩니다.'],
    industry: ['산업 리포트 없음', '산업 동향 분석팀이 산업마다 한 주에 한 편씩 씁니다. 우리가 맡은 회사만이 아니라 시중의 개발 현황, 될 가능성, 비슷한 과거와 시장의 반응을 봅니다.'],
    research: ['연구 노트 없음', '연구실장 아홉 명이 요일을 나눠 한 주에 한 편씩 씁니다. 부소장 검토와 연구소장 결재를 마치면 여기에 실립니다.'] };
  main.innerHTML = `<div class="eyebrow">리포트</div><h1 class="title">리포트</h1><p class="small muted">정규 발행은 하루 세 번입니다. 아침판 08:30, 낮판 12:30, 오후판 16:30.</p>
    ${tabsHtml(tabs.map(([k, l]) => [k, short[k] || l]), 'all')}<div id="list"></div>`;
  const draw = k => {
    const l = idx.filter(r => k === 'all' || r.kind === k);
    // 날짜별 아코디언: 가장 최근 날만 펼쳐 두고 나머지는 접는다
    const by = new Map(); for (const r of l) { if (!by.has(r.date)) by.set(r.date, []); by.get(r.date).push(r); }
    const day = ([d, rs], i) => `<details class="acc" ${i ? '' : 'open'}><summary><b>${kstDate(d + 'T12:00:00+09:00')}</b><span class="muted small">${rs.length}건</span></summary>${k === 'all' && rs.length > 8 ? `<div class="grp-in">${groupAcc(rs, r => (tabs.find(x => x[0] === r.kind) || [0, r.kind_name])[1], repItem(S), tabs.map(x => x[1]), { '종목 노트': l => byDesk(l, uni, repItem(S)) })}</div>` : k === 'notes' ? `<div class="grp-in">${byDesk(rs, uni, repItem(S))}</div>` : rs.map(repItem(S)).join('')}</details>`, E = [...by.entries()], old = E.slice(7), box = main.querySelector('#list');
    box.innerHTML = l.length ? E.slice(0, 7).map(day).join('') + months(old.map(x => x[0])).map(m => `<details class="acc" data-m="${m}"><summary><b>${m.slice(0, 4)}년 ${+m.slice(5)}월</b><span class="muted small">${old.filter(x => x[0].startsWith(m)).reduce((n, x) => n + x[1].length, 0)}건</span></summary><div class="grp-in"></div></details>`).join('')
      : `<div class="empty"><b>${empty[k][0]}</b>${empty[k][1]}</div>`;
    box.querySelectorAll('[data-m]').forEach(x => x.ontoggle = () => { const g = x.querySelector('.grp-in'); if (x.open && !g.childElementCount) g.innerHTML = old.filter(y => y[0].startsWith(x.dataset.m)).map((y, i) => day(y, i + 1)).join(''); });
  };
  bindTabs(main, draw); draw('all'); keepTab(main);
}

// 리포트 안의 그래프 한 줄: '::막대 제목 (단위) | 이름 값 | 이름 값 | 자료: 출처'. 선은 추이, 비중은 전체에서 차지하는 몫
// 눈금: 0을 포함한 둥근 값 네댓 개 (선은 0을 포함하지 않아도 된다)
function ticks(lo, hi) {
  const raw = (hi - lo || Math.abs(hi) || 1) / 4, p = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map(k => k * p).find(s => s >= raw * .999), a = Math.floor(lo / step + 1e-9) * step, out = [];
  for (let v = a; v < hi + step * .999; v += step) out.push(+v.toPrecision(12)); return out;
}
const tk = v => v.toLocaleString('en-US', { maximumFractionDigits: 2 }).replace('-', '−');
function graph(line) {
  const [head, ...cells] = line.slice(2).split('|').map(x => x.trim()), [, kind, title] = head.match(/^(\S+)\s*(.*)$/) || [, '막대', head], src = cells.filter(x => /^(자료|\[\d)/.test(x)).join(' '), unit = title.match(/\(([^()]*)\)\s*$/)?.[1] || '';
  if (kind === '풀이') return `<aside class="easy"><b>${esc(title)}</b><p>${esc(cells.join(' '))}</p></aside>`; // 어려운 말을 쉬운 말로
  if (kind === '사진') { const u = cells.find(x => /^https:\/\/(upload|thumb)\.wikimedia\.org\//.test(x)); return u ? `<figure class="ph"><img src="${esc(u)}" alt="${esc(title)}" loading="lazy" referrerpolicy="no-referrer" onerror="this.closest('figure').remove()"><figcaption>${esc(title)}</figcaption><small>${esc(src)}</small></figure>` : ''; }
  const cap0 = `<figcaption>${esc(title)}</figcaption>`, foot0 = src ? `<small>${esc(src)}</small>` : '', num = s => +s.replace(/,/g, '').replace('−', '-');
  if (kind === '범위') { // 이름 아래~가운데~위: 예상 범위처럼 폭이 있는 것
    const R = cells.map(x => x.match(/^(.+)\s([-−]?[\d,.]+)~([-−]?[\d,.]+)~([-−]?[\d,.]+)$/)).filter(Boolean).map(m => ({ n: m[1], lo: num(m[2]), mid: num(m[3]), hi: num(m[4]), t: m[3] })); if (R.length < 1) return `<p>${esc(line.slice(2))}</p>`;
    const T = ticks(Math.min(...R.map(r => r.lo)), Math.max(...R.map(r => r.hi))), a = T[0], b = T.at(-1), at = v => (v - a) / (b - a) * 100, grid = T.map(v => `<s style="left:${at(v)}%"></s>`).join('');
    return `<figure class="gr">${cap0}${R.map(r => `<div class="gr-r"><span>${esc(r.n)}</span><div>${grid}<i class="rg" style="left:${at(r.lo)}%;width:${at(r.hi) - at(r.lo)}%"></i><u style="left:${at(r.mid)}%"></u></div><b>${esc(r.t)}</b></div>`).join('')}<div class="gr-r ax"><span>${esc(unit)}</span><div class="gr-ax">${T.map(v => `<span style="left:${at(v)}%">${tk(v)}</span>`).join('')}</div><b></b></div><small>막대는 아래와 위의 범위, 굵은 선은 가운데 값</small>${foot0}</figure>`; }
  if (kind === '묶음') { // 이름: 갈래 값, 갈래 값 → 나란히 견주는 막대
    const Q = cells.map(x => x.match(/^(.+?):\s*(.+)$/)).filter(m => m && !/^자료/.test(m[1])).map(m => ({ n: m[1], v: m[2].split(/,\s+/).map(y => y.match(/^(.+)\s([-−+]?[\d,]+(?:\.\d+)?)$/)).filter(Boolean).map(y => ({ k: y[1], t: y[2].replace('-', '−'), v: num(y[2]) })) })).filter(q => q.v.length), K = [...new Set(Q.flatMap(q => q.v.map(y => y.k)))], C2 = ['#1b4f9c', '#c9a24b', '#2f9e6e', '#9b6bc4']; if (!Q.length) return `<p>${esc(line.slice(2))}</p>`;
    const A = Q.flatMap(q => q.v.map(y => y.v)), T = ticks(Math.min(0, ...A), Math.max(0, ...A)), a = T[0], b = T.at(-1), at = v => (v - a) / (b - a) * 100, grid = T.map(v => `<s style="left:${at(v)}%" class="${v === 0 ? 'z' : ''}"></s>`).join('');
    return `<figure class="gr">${cap0}<ul>${K.map((k, i) => `<li><i style="background:${C2[i % 4]}"></i>${esc(k)}</li>`).join('')}</ul>${Q.map(q => `<div class="gr-q"><strong>${esc(q.n)}</strong>${q.v.map(y => `<div class="gr-r"><div>${grid}<i style="left:${at(Math.min(0, y.v))}%;width:${Math.max(.8, Math.abs(at(y.v) - at(0)))}%;background:${C2[K.indexOf(y.k) % 4]}"></i></div><b>${esc(y.t)}</b></div>`).join('')}</div>`).join('')}<div class="gr-q"><strong class="faint">${esc(unit)}</strong><div class="gr-r ax"><div class="gr-ax">${T.map(v => `<span style="left:${at(v)}%">${tk(v)}</span>`).join('')}</div><b></b></div></div>${foot0}</figure>`; }
  if (kind === '판정') { // 이름 값 → 좋음/보통/나쁨 같은 말로 된 점검표
    const R = cells.filter(x => !/^자료/.test(x)).map(x => x.split(/\s*[:：]\s*/)).filter(x => x.length > 1); if (!R.length) return `<p>${esc(line.slice(2))}</p>`;
    return `<figure class="gr">${cap0}<table class="t">${R.map(([a, ...b]) => { const v = b.join(': '), g = /^(좋|강|늘|위|밝|충분|예|맞)/.test(v) ? 'up' : /^(나|약|줄|아래|어두|부족|아니|틀)/.test(v) ? 'dn' : ''; return `<tr><td>${esc(a)}</td><td class="n"><span class="jg ${g}">${esc(v)}</span></td></tr>`; }).join('')}</table>${foot0}</figure>`; }
  const L = cells.map(x => x.match(/^(.+)\s([-−+]?[\d,]+(?:\.\d+)?)\s*([^\d|]*)$/)).filter(m => m && m[1]).map(m => ({ n: m[1].replace(/[:=]$/, ''), t: m[2].replace('-', '−') + m[3], u: m[3].trim(), v: +m[2].replace(/,/g, '').replace('−', '-') })); if (L.length < 2) return `<p>${esc(line.slice(2))}</p>`;
  const cap = `<figcaption>${esc(title)}</figcaption>`, foot = src ? `<small>${esc(src)}</small>` : '', C = ['#1b4f9c', '#c9a24b', '#2f9e6e', '#9b6bc4', '#d0645a', '#8b95a1'];
  if (new Set(L.map(x => x.u)).size > 1) return `<figure class="gr">${cap}<table class="t">${L.map(x => `<tr><td>${esc(x.n)}</td><td class="n">${esc(x.t)}</td></tr>`).join('')}</table>${foot}</figure>`; // 단위가 다른 것은 한 눈금에 놓고 견줄 수 없다: 표로 보인다
  if (kind === '도넛') { const sum = L.reduce((a, x) => a + Math.abs(x.v), 0) || 1; let at = 0; const R = 15.9155; return `<figure class="gr">${cap}<div class="gr-d"><svg viewBox="0 0 42 42" role="img" aria-label="${esc(title)}">${L.map((x, i) => { const p = Math.abs(x.v) / sum * 100, s = `<circle cx="21" cy="21" r="${R}" fill="none" stroke="${C[i % 6]}" stroke-width="7" stroke-dasharray="${p} ${100 - p}" stroke-dashoffset="${25 - at}"/>`; at += p; return s; }).join('')}</svg><ul>${L.map((x, i) => `<li><i style="background:${C[i % 6]}"></i>${esc(x.n)} <b>${esc(x.t)}</b> (${(Math.abs(x.v) / sum * 100).toFixed(0)}%)</li>`).join('')}</ul></div>${foot}</figure>`; }
  if (kind === '비중') { const sum = L.reduce((a, x) => a + Math.abs(x.v), 0) || 1, pc = x => Math.abs(x.v) / sum * 100; return `<figure class="gr">${cap}<div class="gr-s">${L.map((x, i) => `<i style="width:${pc(x)}%;background:${C[i % 6]}">${pc(x) >= 12 ? Math.round(pc(x)) + '%' : ''}</i>`).join('')}</div><div class="gr-ax s">${[0, 25, 50, 75, 100].map(v => `<span style="left:${v}%">${v}%</span>`).join('')}</div><ul>${L.map((x, i) => `<li><i style="background:${C[i % 6]}"></i>${esc(x.n)} <b>${esc(x.t)}</b> (${pc(x).toFixed(0)}%)</li>`).join('')}</ul>${foot}</figure>`; }
  const V = L.map(x => x.v);
  if (kind === '세로막대') { const T = ticks(Math.min(0, ...V), Math.max(0, ...V)), lo = T[0], hi = T.at(-1), W = 340, H = 196, l = 14 + Math.max(...T.map(v => tk(v).length)) * 6.4, Y = v => 20 + (hi - v) / (hi - lo) * (H - 50), sw = (W - l - 12) / L.length, bw = Math.min(46, sw * .62);
    return `<figure class="gr">${cap}<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(title)}: ${L.map(x => `${esc(x.n)} ${esc(x.t)}`).join(', ')}">${T.map(v => `<line x1="${l}" x2="${W - 6}" y1="${Y(v)}" y2="${Y(v)}" stroke="${v === 0 ? '#8b95a1' : '#e1e5ea'}"/><text x="${l - 6}" y="${Y(v) + 4}" text-anchor="end" font-size="11" fill="#6b7684">${tk(v)}</text>`).join('')}${L.map((x, i) => { const cx = l + 6 + sw * (i + .5), y = Y(Math.max(0, x.v)), h = Math.max(1, Math.abs(Y(x.v) - Y(0))); return `<rect x="${cx - bw / 2}" y="${y}" width="${bw}" height="${h}" rx="3" fill="${x.v < 0 ? '#c9524a' : '#1b4f9c'}"/><text x="${cx}" y="${x.v < 0 ? y + h + 13 : y - 6}" text-anchor="middle" font-size="12" font-weight="700" fill="#191f28">${esc(x.t)}</text><text x="${cx}" y="${H - 6}" text-anchor="middle" font-size="11.5" fill="#6b7684">${esc(x.n)}</text>`; }).join('')}</svg>${foot}</figure>`; }
  if (kind === '선') { const T = ticks(Math.min(...V), Math.max(...V)), lo = T[0], hi = T.at(-1), W = 340, H = 176, l = 14 + Math.max(...T.map(v => tk(v).length)) * 6.4, X = i => l + 20 + i * (W - l - 46) / (L.length - 1), Y = v => 20 + (hi - v) / ((hi - lo) || 1) * (H - 50), few = L.length <= 7;
    return `<figure class="gr">${cap}<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(title)}: ${L.map(x => `${esc(x.n)} ${esc(x.t)}`).join(', ')}">${T.map(v => `<line x1="${l}" x2="${W - 6}" y1="${Y(v)}" y2="${Y(v)}" stroke="${v === 0 ? '#8b95a1' : '#e1e5ea'}"/><text x="${l - 6}" y="${Y(v) + 4}" text-anchor="end" font-size="11" fill="#6b7684">${tk(v)}</text>`).join('')}<polyline points="${L.map((x, i) => `${X(i)},${Y(x.v)}`).join(' ')}" fill="none" stroke="#1b4f9c" stroke-width="2.4" stroke-linejoin="round"/>
      ${L.map((x, i) => few || !i || i === L.length - 1 ? `<circle cx="${X(i)}" cy="${Y(x.v)}" r="3.6" fill="#1b4f9c"/><text x="${X(i)}" y="${Y(x.v) - 8}" text-anchor="middle" font-size="12" font-weight="700" fill="#191f28" stroke="#fff" stroke-width="3" paint-order="stroke">${esc(x.t)}</text><text x="${X(i)}" y="${H - 6}" text-anchor="middle" font-size="11.5" fill="#6b7684">${esc(x.n)}</text>` : '').join('')}</svg>${foot}</figure>`; }
  // 막대: 0에서 시작한다. 음수는 0의 왼쪽으로 뻗는다 (모두 음수면 0이 오른쪽 끝)
  const T = ticks(Math.min(0, ...V), Math.max(0, ...V)), lo = T[0], hi = T.at(-1), at = v => (v - lo) / (hi - lo) * 100, grid = T.map(v => `<s style="left:${at(v)}%" class="${v === 0 ? 'z' : ''}"></s>`).join('');
  return `<figure class="gr">${cap}${L.map((x, i) => `<div class="gr-r"><span>${esc(x.n)}</span><div>${grid}<i class="${x.v < 0 ? 'neg' : ''}" style="left:${at(Math.min(0, x.v))}%;width:${Math.max(.8, Math.abs(at(x.v) - at(0)))}%;opacity:${/^20\d\d/.test(x.n) ? .5 + .5 * (i + 1) / L.length : 1}"></i></div><b>${esc(x.t)}</b></div>`).join('')}<div class="gr-r ax"><span>${esc(unit)}</span><div class="gr-ax">${T.map(v => `<span style="left:${at(v)}%">${tk(v)}</span>`).join('')}</div><b></b></div>${foot}</figure>`;
}
// 도표 번호: 그래프와 표에 차례로 [도표 n] 을 달고, 그것을 설명하는 문단에도 같은 번호를 단다 (글쓴이가 직접 적었으면 그대로)
function figures(lines) {
  const at = new Map(), ref = new Map(), plain = i => lines[i]?.trim() && !/^(::|\||## |- |\[\d+\])/.test(lines[i]), F = [];
  lines.forEach((l, i) => { if (l.startsWith('::') ? graph(l).startsWith('<figure') : l.startsWith('|') && !lines[i - 1]?.startsWith('|')) { let e = i; if (l.startsWith('|')) while (lines[e + 1]?.startsWith('|')) e++; F.push([i, e]); at.set(i, F.length); } });
  F.forEach(([s, e], k) => { const n = k + 1; if (lines.some(l => !l.startsWith('::') && new RegExp(`\\[도표 ?${n}\\]`).test(l))) return;
    let p = s - 1, q = e + 1; while (p >= 0 && !lines[p].trim()) p--; while (q < lines.length && !lines[q].trim()) q++;
    const to = plain(e + 1) ? e + 1 : plain(p) ? p : plain(q) ? q : -1; if (to >= 0) ref.set(to, [...(ref.get(to) || []), n]); }); // 바로 붙은 설명, 앞 문단, 뒤 문단 차례로 찾는다
  return { at, ref };
}
// 줄바꿈: 마지막 줄에 낱말 하나만 남기지 않고, 숫자와 단위, 글과 출처 번호, 괄호와 조사를 떼어 놓지 않는다 (업무지침 제23조)
const WJ = '⁠', keep = s => s.replace(/ (?=\[(?:도표 ?)?\d+\])/g, ' ').replace(/(\d(?:[\d.,]*\d)?(?:천|만|억|조)?) (?=(?:달러|유로|원|위안|엔|명|건|개|곳|배|억|조|billion|million|trillion)(?![A-Za-z]))/g, '$1 ').replace(/(billion|million|trillion) (?=달러|유로)/g, '$1 ').replace(/ (?=[^ ]{1,9}$)/, ' ')
  .replace(/([%)”’])(?=[가-힣])/g, '$1' + WJ).replace(/([가-힣A-Za-z\d%])(?=\()/g, '$1' + WJ).replace(/(\()(?=[+\-−$€])/g, '$1' + WJ);
function md(src, sources) {
  const fig = n => `<a class="fn fig" role="button" tabindex="0" data-fig="${n}">[도표 ${n}]</a>`;
  const inl = s => esc(s).replace(/\[도표 ?(\d+)\]/g, (m, n) => fig(n)).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/\[(\d+)\]/g, '<a class="fn" href="#src-$1" data-fn="$1">[$1]</a>');
  const out = []; let list = false, tb = null, no = 0;
  const flush = () => { if (tb) { const [h0, ...r] = tb; out.push(`<figure class="gr tb" id="fig-${no}"><figcaption><span>[도표 ${no}]</span> ${esc(h0.length > 1 && h0[0] ? `${h0[0]}별 ${h0.slice(1, 4).join(', ')}` : h0.join(' '))}</figcaption><div class="scroll-x"><table class="t rt ${h0.length > 5 ? 'many' : ''}" style="--n:${h0.length}">${`<tr>${h0.map((x, i) => `<th class="${i ? 'n' : ''}">${inl(x)}</th>`).join('')}</tr>`}${r.map(l => `<tr>${l.map((x, i) => `<td class="${i ? 'n' : ''}${i && /^\+\d[\d.,]*%p?$/.test(x) ? ' up' : i && /^[-−]\d[\d.,]*%p?$/.test(x) ? ' down' : ''}">${inl(x).replace(/~/g, '~<wbr>').replace(/(\d+(?:개월|주|년|일)) (후|전)/g, '$1&nbsp;$2')}</td>`).join('')}</tr>`).join('')}</table></div></figure>`); tb = null; } };
  const lines = src.split('\n'), { at, ref } = figures(lines);
  for (const [i, line] of lines.entries()) {
    if (line.startsWith('|')) { if (at.has(i)) no = at.get(i); if (!/^\|[\s|-]+$/.test(line)) (tb = tb || []).push(line.split('|').slice(1, -1).map(x => x.trim())); continue; }
    flush();
    if (line.startsWith('::')) { if (list) { out.push('</ul>'); list = false; } const g = graph(line); out.push(at.has(i) ? g.replace('<figure class="gr">', `<figure class="gr" id="fig-${at.get(i)}">`).replace('<figcaption>', `<figcaption><span>[도표 ${at.get(i)}]</span> `) : g); continue; }
    if (line.startsWith('## ')) { if (list) { out.push('</ul>'); list = false; } out.push(`<h2>${inl(keep(line.slice(3)))}</h2>`); }
    else if (line.startsWith('- ')) { if (!list) { out.push('<ul>'); list = true; } out.push(`<li>${inl(keep(line.slice(2)))}</li>`); }
    else if (line.trim()) { if (list) { out.push('</ul>'); list = false; } const r = (ref.get(i) || []).map(fig).join(' '); out.push(`<p${line.startsWith('핵심 요약') ? ' class="lead"' : ''}>${inl(keep(line))}${r ? '\u00a0' + r : ''}</p>`); }
  }
  flush(); if (list) out.push('</ul>');
  return out.join('');
}

// 안드로이드의 카카오톡 같은 앱 안에서 열었을 때: 설치한 AURUM으로, 없으면 쓰던 브라우저로 넘긴다. 아이폰은 링크로 홈 화면 앱을 여는 길을 열어 두지 않았다
const toApp = id => { const u = new URL(`api/share/${id}.html`, location.href.split('#')[0]);
  return /Android/.test(navigator.userAgent) && /KAKAOTALK|; wv\)/i.test(navigator.userAgent) ? `<a class="btn" style="margin-left:auto" href="intent://${u.host}${u.pathname}#Intent;scheme=https;action=android.intent.action.VIEW;category=android.intent.category.BROWSABLE;S.browser_fallback_url=${encodeURIComponent(u.href)};end">앱으로 열기</a>` : ''; };
export async function viewReport(main, id) {
  let r, uni, S;
  try { [r, uni] = await Promise.all([api(`reports/${id}.json`), api('universe.json')]); } catch (e) {
    const f = (await api('reports/flow.json').catch(() => [])).find(x => x.id === id); // 아직 발행 전인 글: 결재 기록의 그 문서로 간다. 본문은 발행한 뒤에 공개한다
    if (f) return HOPS?.pop(), location.replace(`#/company?tab=sign&d=${f.date}&doc=${encodeURIComponent(id)}`);
    main.innerHTML = '<div class="empty"><b>발행되지 않은 글입니다</b>결재에서 반려되었거나 아직 쓰는 중입니다. <a href="#/reports" style="color:var(--acc)">발행된 리포트 보기</a></div>'; return; }
  S = await staffAt((r.date || r.published_at).slice(0, 10)); // 그 리포트를 쓰고 결재한 사람들
  r.approval.sort((a, b) => /^전결/.test(a.step) - /^전결/.test(b.step)); // 협조는 중간 경로, 전결이 마지막이다
  const body = r.body.split('\n## 출처')[0];
  let html = md(body);
  const fc = r.chart ? await api(`forecast/${r.chart}.json`).catch(() => null) : null;
  for (const s of uni.stocks) html = html.replace(new RegExp(`${s.name.replaceAll(' ', '[ \u00a0]')}\u2060?\\(${s.ticker}\\)`, 'g'), `<a href="#/stock/${s.ticker}" style="color:var(--acc2)">${s.name}\u2060(${s.ticker})</a>`);
  html = html.replace(/(<td class=""><a [^>]+>)([^<(\u2060]+)\u2060\(([A-Z]+)\)<\/a>/g, '$1$2<small>$3</small></a>'); // 표의 첫 칸은 이름 아래에 약호를 둔다
  main.innerHTML = `<div class="eyebrow">${esc(r.kind_name)} · ${kstDate(r.published_at)} ${hhmm(r.published_at)} 발행</div>
    <h1 class="title doc">${esc(keep(r.title))}</h1>
    <div style="display:flex;gap:16px;align-items:center;flex-wrap:wrap">${who(S.get(r.author))}${toApp(r.id)}<button class="share" id="share" aria-label="이 리포트 공유"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15V3.5M7.5 7.5 12 3l4.5 4.5M8 10.5H6a1.5 1.5 0 0 0-1.5 1.5v7A1.5 1.5 0 0 0 6 20.5h12a1.5 1.5 0 0 0 1.5-1.5v-7a1.5 1.5 0 0 0-1.5-1.5h-2"/></svg></button></div>
    <div class="stamps" data-replay role="button" tabindex="0" aria-label="도장을 누르면 보고 장면을 재생합니다" style="cursor:pointer">${r.approval.map(a => { const s = S.get(a.who); return `<div class="stamp" data-ap><div class="seal ${a.result === '미가동' ? 'off' : 'ok'}">${a.result === '미가동' ? '미가동' : a.result === '반려' ? '반려' : roleOf(a.step, r.kind)}${face(s)}</div>${esc(s?.title || '')}</div>`; }).join('')}</div>
    ${r.approval.some(a => a.talk || a.changes) ? `<details class="acc" style="margin-top:16px"><summary><b>결재 기록</b><span class="muted small">오간 의견과 고친 곳 ${r.approval.reduce((n, a) => n + (a.changes?.length || 0), 0)}건</span></summary><p style="padding:14px 16px 0;margin:0"><button class="btn on" id="rec">▶ 보고 녹화 보기</button></p>${signLog(r, S)}</details>` : ''}
    <hr class="rule"><div class="reader"><article class="prose">${fc ? `<div id="tgt">${targetBox(fc, '3m')}</div><table class="t"><tr><th>시점</th><th class="n">목표가</th><th class="n">현재가 대비</th><th class="n">의견</th><th class="n">10% 범위</th></tr>${fc.horizons.filter(x => x.median != null).map(x => `<tr><td style="white-space:nowrap">${esc(x.label)}</td><td class="n"><b>${price(x.median, fc.currency)}</b></td><td class="n">${chg(x.chg)}</td><td class="n ${opc(x.call)}">${x.call || "–"}</td><td class="n">${x.near["10"][2]}%</td></tr>`).join("")}</table><p class="small faint">목표가와 차트는 최신 예측 기준이라 발행 당시 본문 수치와 다를 수 있습니다.</p>` : ''}${html}
      ${(() => { const ap = r.approval.filter(a => a.result !== '미가동'), fin = ap.at(-1), fs = fin && S.get(fin.who), no = fin?.result === '반려';
        return fin ? `<div class="signoff" data-replay role="button" tabindex="0" aria-label="보고 과정을 녹화로 다시 보기"><div class="so-who"><span>${no ? '반려' : '최종 책임'}</span><b>${esc(fs?.title || '')}</b><em>${esc(fs?.name || '')}</em></div><div class="so-seal ${no ? 'no' : ''}">${no ? '반려' : esc(roleOf(fin.step, r.kind))}</div></div>
        <p class="route">보고 경로 · ${ap.map(a => `${esc(roleOf(a.step, r.kind))} ${esc(S.get(a.who)?.title || '')}`).join(' → ')}</p>` : ''; })()}</article>
    <aside><div class="panel"><div class="eyebrow">관련 예측</div>${(r.related.length ? r.related : r.tickers.slice(0, 6).map(t => ({ ticker: t }))).map(x => `<a href="#/stock/${x.ticker}" class="rel"><span>${x.ticker}${x.hz ? ' · ' + ({ '1m': '1개월 후', '3m': '3개월 후', '12m': '12개월 후' })[x.hz] : ''}</span><span class="num">${x.p_up ? prob(x.p_up) : '→'}</span></a>`).join('')}</div>
    <div class="panel" style="margin-top:16px"><div class="eyebrow">출처</div><ol class="sources" style="padding-left:16px">${r.sources.map(s => `<li id="src-${s.n}">${esc(s.name)} · ${esc(s.what)} <a href="${esc(s.url)}" target="_blank" rel="noopener" style="color:var(--acc)">링크</a></li>`).join('')}</ol></div></aside></div>`;
  justify(main.querySelector('article.prose'));
  main.querySelector('#share').onclick = async e => { // 이 주소는 카카오톡에서 제목과 첫머리가 든 카드로 펼쳐진다 (run.py 가 api/share 에 만든다)
    const b = e.currentTarget, url = new URL(`api/share/${r.id}.html`, location.href.split('#')[0]).href;
    if (navigator.share) return navigator.share({ title: r.title, url }).catch(() => {});
    await navigator.clipboard.writeText(url); b.insertAdjacentHTML('afterend', '<span class="small muted" role="status">주소를 복사했습니다.</span>'); setTimeout(() => b.nextElementSibling?.remove(), 2500); };
  main.querySelectorAll('[data-fig]').forEach(a => a.onclick = () => { const f = main.querySelector(`#fig-${a.dataset.fig}`); if (!f) return; f.scrollIntoView({ behavior: 'smooth', block: 'center' }); f.classList.add('found'); setTimeout(() => f.classList.remove('found'), 2400); });
  main.querySelectorAll('[data-fn]').forEach(a => a.onclick = e => { e.preventDefault(); const el = main.querySelector(`#src-${a.dataset.fn}`); el.scrollIntoView({ behavior: 'smooth', block: 'center' }); el.classList.add('hl'); setTimeout(() => el.classList.remove('hl'), 1600); });
  const tgt = main.querySelector('#tgt'), pick = hz => { tgt.innerHTML = targetBox(fc, hz); bindHz(tgt, pick); }; if (tgt) bindHz(tgt, pick);
  const rec = main.querySelector('#rec'); if (rec) rec.onclick = () => import('./report.js').then(m => m.playReport(r, S));
  main.querySelectorAll('[data-replay]').forEach(sg => sg.onclick = () => import('./report.js').then(m => m.playReport(r, S))); // 도장을 누르면 보고 과정을 녹화로 다시 본다 (결재 기록은 그 아래에 함께 나온다)
}

// ---------------- 성적표 ----------------
export async function viewTrack(main, q) {
  let t, uni; const S = await staff();
  try { [t, uni] = await Promise.all([api('track/summary.json'), api('universe.json')]); } catch (e) { return loadErr(main, e.message); }
  const bt = t.backtest, o = bt.overall, lv = t.live;
  const pre = q.get('ticker');
  main.innerHTML = `<div class="eyebrow">성적표 · 기준 ${kstDate(t.as_of)} ${hhmm(t.as_of)}</div><h1 class="title">성적표</h1>
    <div class="stat-row"><div><div class="k">원장 기록</div><div class="v">${lv.ledger_rows.toLocaleString()}</div><div class="s">채점 완료 ${lv.overall.n || 0}건</div></div>
      <div><div class="k">방향 적중 · 소급</div><div class="v">${o.hit}%</div><div class="s">n=${o.n.toLocaleString()}</div></div>
      <div><div class="k">10% 범위(±5%) 안 · 소급</div><div class="v">${Math.round(o.near10)}%</div><div class="s">예고한 확률은 ${Math.round(o.say10)}%. 둘이 가까울수록 정직</div></div>
      <div><div class="k">스킬 점수 · 소급</div><div class="v ${o.skill > 0 ? 'up' : o.skill < 0 ? 'down' : ''}">${o.skill > 0 ? '+' : ''}${o.skill.toFixed(3)}</div><div class="s">0 초과면 기준선보다 나음</div></div></div>
    ${tabsHtml([['all', '전체'], ['hz', '기간별'], ['tk', '종목별'], ['who', '직원별'], ['les', '자체 개선']], pre ? 'tk' : 'all')}<div id="tb"></div>`;
  const tb = main.querySelector('#tb');
  const draw = k => {
    if (k === 'all') tb.innerHTML = `<div class="grid2"><div class="panel"><h2 class="sec"><span class="rn">I</span>보정 곡선</h2>${calib(bt.calibration)}
      <p class="small muted">말한 상승 확률과 실제로 오른 비율. 지금은 확률이 50%대에 몰려 변별력이 거의 없습니다.</p></div>
      <div class="panel"><h2 class="sec"><span class="rn">II</span>회사 목표가는 산식보다 나은가</h2><table class="t"><tr><th>기간</th><th class="n">산식의 오차</th><th class="n">회사의 오차</th><th class="n">10% 범위 안 산식 → 회사</th><th>비고</th></tr>${t.value_add.map(v => `<tr><td>${esc(v.hz)}</td><td class="n">${v.quant == null ? '—' : v.quant + '%'}</td><td class="n ${v.final == null ? '' : v.final < v.quant ? 'up' : 'warn'}">${v.final == null ? '—' : v.final + '%'}</td><td class="n ${v.f10 == null ? '' : v.f10 > v.q10 ? 'up' : v.f10 < v.q10 ? 'warn' : ''}">${v.f10 == null ? '—' : `${v.q10}% → ${v.f10}%`}</td><td class="small faint">${esc(v.note)}</td></tr>`).join('')}</table>
      <h2 class="sec" style="margin-top:20px"><span class="rn">III</span>미성숙 기간</h2>${t.long.map(l => `<p class="small" style="margin:4px 0">${esc(l.label)} · <span class="tag">미성숙</span> 만기 ${l.first_maturity || '—'}</p>`).join('')}</div></div>
      <p class="small faint" style="margin-top:14px">${esc(bt.note)}</p>`;
    if (k === 'hz') tb.innerHTML = `<h2 class="sec"><span class="rn">A</span>예측 원장 (실제)</h2>${lv.overall.n ? trackTable(lv.by_hz) : '<div class="empty"><b>아직 만기가 된 원장 예측이 없습니다</b>첫 채점은 다음 거래일 종가가 들어온 뒤 생깁니다.</div>'}
      <h2 class="sec" style="margin-top:28px"><span class="rn">B</span>소급 산출</h2>${trackTable(bt.by_hz)}`;
    if (k === 'tk') {
      tb.innerHTML = `<p class="small muted">1주·1개월·3개월 기간을 합친 소급 성적.</p><div class="scroll-x"><table class="t"><tr><th>종목</th><th>담당 수석</th><th class="n">표본</th><th class="n">방향 적중</th><th class="n">±10% 안</th><th class="n">스킬</th></tr>
      ${bt.by_ticker.map(r => !r.n ? `<tr><td>${esc(r.name)} <span class="faint num small">${r.ticker}</span></td><td>${who(S.get(r.senior))}</td><td colspan="4" class="faint">채점할 만큼 이력이 쌓이지 않았습니다</td></tr>` : `<tr class="click ${r.ticker === pre ? 'on' : ''}" data-tk="${r.ticker}" style="${r.ticker === pre ? 'outline:1px solid var(--acc-d)' : ''}"><td>${esc(r.name)} <span class="faint num small">${r.ticker}</span></td><td>${who(S.get(r.senior))}</td><td class="n">${r.n}</td><td class="n">${r.hit}%</td><td class="n">${Math.round(r.near20)}%</td><td class="n ${r.enough ? (r.skill > 0 ? 'up' : 'down') : ''}">${r.skill > 0 ? '+' : ''}${r.skill?.toFixed(3)}${r.enough ? '' : ' <span class="faint small">표본 부족</span>'}</td></tr>`).join('')}</table></div>`;
      tb.querySelectorAll('[data-tk]').forEach(r => r.onclick = e => { if (!e.target.closest('[data-staff]')) PAGE.hash = `#/stock/${r.dataset.tk}`; });
    }
    if (k === 'who') tb.innerHTML = `
      <div class="scroll-x"><table class="t"><tr><th>데스크</th><th>과장</th><th class="n">표본</th><th class="n">방향 적중</th><th class="n">±10% 안</th><th class="n">스킬</th><th class="n">파워</th></tr>
      ${bt.by_desk.map(r => `<tr><td>${esc(r.name)}</td><td>${who(S.get(r.head))}</td><td class="n">${r.n}</td><td class="n">${r.hit}%</td><td class="n">${Math.round(r.near20)}%</td><td class="n">${r.skill > 0 ? '+' : ''}${r.skill?.toFixed(3)}</td><td class="n">${S.get(r.head).power}</td></tr>`).join('')}</table></div>`;
    if (k === 'les') Promise.all([api('improve.json'), api('writing.json').catch(() => []), api('selfcheck.json').catch(() => null)]).then(([m, wr, sc]) => { const nm = x => x.replace(/\|/g, ' · ');
      tb.innerHTML = `${sc ? `<div class="sc"><h2 class="sec">회사가 스스로 찾은 것</h2><p class="small muted">화면은 휴대폰과 컴퓨터 폭으로 ${sc.views ? `${sc.views}곳을 ` : ''}직접 열어 글자가 잘리거나 겹친 곳을 찾고, 자료와 수집, 리포트도 함께 점검합니다.${sc.ui_at ? ` 마지막 화면 점검은 ${kstDate(sc.ui_at)} ${hhmm(sc.ui_at)}입니다.` : ''}</p>
        <div class="stat-row"><div><div class="k">고칠 것</div><div class="v">${sc.open.length}</div><div class="s">담당자가 차례로 고칩니다</div></div><div><div class="k">고친 것</div><div class="v">${sc.fixed_n}</div><div class="s">다시 점검해 사라진 것만 셉니다</div></div></div>
        ${[['고칠 것', sc.open], ['최근에 고친 것', sc.fixed]].map(([h, L]) => L.length ? `<details class="acc" ${h === '고칠 것' ? 'open' : ''}><summary><b>${h}</b><span class="muted small">${L.length}건</span></summary><ul class="sc-l">${L.map(x => `<li><i class="tag ${x.fixed ? 'green' : 'gold'}">${esc(x.kind)}</i><span>${esc(x.text)}<small>${kstDate(x.fixed || x.since)} ${x.fixed ? '고침' : '찾음'}</small></span></li>`).join('')}</ul></details>` : '').join('')}</div>` : ''}
        ${m.trials?.length ? `<h2 class="sec" style="margin-top:24px">더 정확한 산식 찾기</h2><p class="small muted">범위의 폭은 그대로 두고, 그 안에서 끝날 확률을 더 정확하게 맞히는 방법을 매일 겨룹니다. 지난 10년을 네 시기로 나눠 모든 시기에서 나아지고 사흘 연속 통과한 것만 씁니다.</p>
        ${[...new Set(m.trials.map(x => x.name))].map(n => { const L = m.trials.filter(x => x.name === n), on = L.filter(x => m.rules[x.hz]?.name === n), ok = L.filter(x => x.ok), av = a => a.reduce((p, c) => p + c, 0) / a.length, H = { '1w': '1주', '1m': '1개월', '3m': '3개월', '6m': '6개월', '12m': '12개월' };
          return `<details class="acc"><summary><b>${esc(n)}</b><span class="tag ${on.length ? 'green' : ok.length ? 'gold' : ''}">${on.length ? '사용 중' : ok.length ? '검증 중' : '탈락'}</span></summary><div style="padding:4px 16px 14px"><p class="small">${esc(L[0].what)}.</p><table class="t"><tr><th>기간</th><th class="n">확률의 오차</th><th class="n">가격의 오차</th><th class="n">결과</th></tr>${L.map(x => `<tr><td>${H[x.hz]}</td><td class="n">${pct(-av(x.prob))}</td><td class="n">${x.price ? pct(-av(x.price)) : '그대로'}</td><td class="n">${m.rules[x.hz]?.name === n ? '사용 중' : x.ok ? `${m.rule_streak[x.hz + '|' + n] || 0}/${m.need}일` : '탈락'}</td></tr>`).join('')}</table><p class="small muted">−는 지금 산식보다 오차가 줄었다는 뜻입니다. 평균이 줄어도 한 시기라도 나빠지면 탈락입니다.</p></div></details>`; }).join('')}` : ''}
        <h2 class="sec" style="margin-top:24px">예측 보정</h2><p class="small muted">매일 어떤 조건에서 틀리는지 재고, 고친 것이 표본 밖에서도 나은지 확인합니다. 사흘 연속 통과한 것만 절반 크기로 다음 예측부터 반영하고, 통과하지 못하면 되돌립니다. 지난 예측은 고치지 않습니다.</p>
        <div class="grid2"><div class="panel"><h2 class="sec">지금 반영 중인 보정 ${m.active.length}개</h2>${m.active.map(a => `<p class="small"><b>${esc(nm(a.key))}</b><br>중앙값 ${a.shift > 0 ? '+' : ''}${a.shift} 시그마 · ${esc(a.since)}부터 · 표본 밖 오차 ${a.gain}% 감소</p>`).join('') || '<p class="small muted">아직 없습니다.</p>'}
          <h2 class="sec" style="margin-top:18px">검증 중 ${m.watch.length}개</h2>${m.watch.map(w => `<p class="small">${esc(nm(w.key))} <span class="tag gold">${w.days}/${w.need}일</span></p>`).join('') || '<p class="small muted">후보가 없습니다.</p>'}</div>
        <div class="panel"><h2 class="sec">직원 의견의 반영 폭</h2><p class="small">지금 ${m.tilt_scale}배 · 만기가 온 의견 ${m.settled}건${m.settled < 30 ? ' (30건이 넘으면 적중률에 맞춰 조정)' : ''}</p>
          <h2 class="sec" style="margin-top:18px">바꾼 기록</h2>${m.log.map(l => `<p class="small"><span class="num faint">${esc(l.day)}</span> <b>${esc(l.what)}</b><br>${esc(l.text)}</p>`).join('') || '<p class="small muted">아직 바꾼 것이 없습니다.</p>'}</div></div>
        ${wr.length ? `<h2 class="sec" style="margin-top:24px">리포트 글은 나아지고 있나</h2><div class="scroll-x"><table class="t"><tr><th>발행일</th><th class="n">편수</th><th class="n">초안 점수</th><th class="n">발행본 점수</th><th class="n">되풀이한 말</th><th class="n">다른 글과 같은 문장</th><th class="n">긴 문장</th></tr>
        ${wr.slice().reverse().map(w => `<tr><td class="num small" style="white-space:nowrap">${kstDate(w.date)}</td><td class="n">${w.n}</td><td class="n">${w.draft ?? '—'}</td><td class="n"><b>${w.score}</b></td><td class="n">${w.dup}</td><td class="n">${w.same}</td><td class="n">${w.long}</td></tr>`).join('')}</table></div>
        <p class="small muted">점수는 걸리는 데 없이 읽히는 문장의 비율입니다(100점 만점). 오른쪽 세 칸은 한 편에 평균 몇 곳인지입니다. 작성자는 지난 글에 남은 버릇을, 검토자는 지난번에 놓친 것을 받아 다음 글에서 고칩니다.</p>` : ''}`; }).catch(() => { tb.innerHTML = '<div class="empty"><b>아직 점검 기록이 없습니다</b></div>'; });
  };
  bindTabs(main, draw); draw(pre ? 'tk' : 'all'); keepTab(main);
}

function calib(bins) {
  const Wd = 360, Hd = 260, P = 34, X = v => P + v / 100 * (Wd - P - 10), Y = v => Hd - P + -v / 100 * (Hd - P - 10);
  return `<svg viewBox="0 0 ${Wd} ${Hd}" style="width:100%;max-width:420px;display:block" role="img" aria-label="보정 곡선">
    ${[0, 25, 50, 75, 100].map(v => `<line x1="${X(0)}" x2="${X(100)}" y1="${Y(v)}" y2="${Y(v)}" stroke="#e6e9ee"/><text x="${P - 6}" y="${Y(v) + 4}" font-size="10" fill="#8b95a1" text-anchor="end">${v}</text><text x="${X(v)}" y="${Hd - 14}" font-size="10" fill="#8b95a1" text-anchor="middle">${v}</text>`).join('')}
    <line x1="${X(0)}" y1="${Y(0)}" x2="${X(100)}" y2="${Y(100)}" stroke="#8b95a1" stroke-dasharray="3 4"/>
    ${bins.map(b => `<circle cx="${X(b.mid)}" cy="${Y(b.freq)}" r="${4 + Math.min(8, Math.log10(b.n) * 2)}" fill="rgba(27,79,156,.5)" stroke="#1b4f9c"/><text x="${X(b.mid) + 12}" y="${Y(b.freq) + 4}" font-size="10" fill="#1b4f9c">${b.bin} → ${b.freq}% (n=${b.n.toLocaleString()})</text>`).join('')}
    <text x="${X(50)}" y="${Hd - 1}" font-size="10" fill="#6b7684" text-anchor="middle">말한 상승 확률 (%)</text></svg>`;
}

// ---------------- 조직 ----------------
export async function viewOrg(main) {
  const S = await staff(); let floors;
  let cul; try { [floors, cul] = await Promise.all([api('org/floors.json'), api('org/culture.json')]); } catch (e) { return loadErr(main, e.message); }
  const flOf = room => floors.floors.find(f => f.rooms.some(r => r.id === room))?.id;
  main.innerHTML = `<div class="eyebrow">조직 · ${S.size}명</div><h1 class="title">조직</h1>
    ${tabsHtml([['tree', '조직도'], ['power', '순위'], ['hr', '인사 소식'], ['rel', '관계도']], 'tree')}<div id="ob"></div>`;
  const ob = main.querySelector('#ob');
  const all = [...S.values()];
  const node = (s, extra = '') => `<span class="node" data-staff="${s.id}" role="button" tabindex="0">${face(s)}${esc(s.title)} <small>${esc(s.name)}</small>${extra}</span>`;
  // 팀 안의 위아래: 사수가 같은 묶음에 있으면 그 아래로 들어간다. 실장 아래 선임연구원과 연구원, 지사장 아래 지사 사람들
  const more = (s, n, inner, open) => `<li>${node(s, `<button class="pl" aria-expanded="${!!open}" aria-label="${esc(s.title)} 아래 ${n}명 펼치고 접기">${open ? '−' : '+'}</button>`)}<ul class="rail" ${open ? '' : 'hidden'}>${inner}</ul></li>`;
  const rank3 = (list, open) => { const ids = new Set(list.map(s => s.id)), kids = i => list.filter(s => s.rel?.mentor === i), row = s => { const K = kids(s.id); return K.length ? more(s, K.length, K.map(row).join(''), open) : `<li>${node(s)}</li>`; }; return list.filter(s => !ids.has(s.rel?.mentor)).map(row).join(''); };
  const group = (name, list, room, open) => `<li><details><summary><span class="node team">${esc(name)} <small>${list.length}명${room ? ' · ' + flOf(room) : ''}</small></span></summary>
    <ul class="rail">${rank3(list, open)}</ul>${room ? `<a class="small" style="color:var(--acc);margin-left:14px" href="#/floor/${flOf(room)}">층으로 가기 →</a>` : ''}</details></li>`;
  const by = f => all.filter(f);
  // 조직도: 회장 아래 본부·연구소·컴플라이언스를 한 판씩 두고, 판 안은 책임자마다 한 칸이다. 팀장이 이끄는 팀은 임원과 같은 줄에 두지 않는다
  const team = (name, dept, room) => { const L = by(s => s.dept === dept); return L.length ? group(name, L, room) : ''; }, rail = L => `<ul class="rail">${L.join('')}</ul>`, lead = (id, n, inner) => S.get(id) ? more(S.get(id), n, inner) : inner; // 책임자 한 줄, 누르면 그 아래
  const col = (id, L) => `<section>${S.get(id) ? node(S.get(id)) : `<span class="node team lead">${id}</span>`}${rail(L)}</section>`, board = (id, name, cols) => `<li><div class="org-b"><header>${node(S.get(id))}<span class="tag">${name}</span></header><div class="org-g">${cols.join('')}</div></div></li>`;
  // 순위: 파워, 평판, 스트레스. 평판과 스트레스는 전날 저녁까지의 사내 시뮬레이션 상태다
  let RANK = 'power';
  const rank = async () => {
    const P = await api('society/people.json').catch(() => ({ people: {} })), X = id => P.people[id] || {}, thru = P.through ? `${+P.through.slice(5, 7)}.${+P.through.slice(8)} 저녁 기준` : '';
    const M = { power: ['파워', s => s.power, () => '#1b4f9c', '직급 50%, 평판 25%, 결재 성과 15%, 사내 신망 10%에 포상 가산점을 더한 값'], rep: ['평판', s => Math.round(X(s.id).rep), () => '#2f9e6e', `${thru} · 결재와 칭찬, 포상이 쌓인 값 (100점 만점)`],
      stress: ['스트레스', s => Math.round((X(s.id).stress || 0) * 100), v => v >= 55 ? '#c9524a' : v >= 40 ? '#d9a13b' : '#7f9fc4', `${thru} · 반려, 야근, 갈등이 쌓이면 오르고 쉬면 내려간다 (100점 만점, 55점부터 말과 표정에 드러난다)`] };
    ob.innerHTML = `<div class="co-sets three">${Object.entries(M).map(([id, m]) => `<button data-r="${id}" class="${id === RANK ? 'on' : ''}">${m[0]}</button>`).join('')}</div><p class="small muted" id="rn"></p><div id="rd"></div>
      <input class="search-in" id="pq" type="search" placeholder="이름, 업무, 종목, 학교, 경력으로 찾기" aria-label="순위에서 직원 찾기" style="margin-bottom:12px"><div id="pl"></div>`;
    const hay = s => [s.title, s.name, s.dept, s.rank, s.career, s.personality, s.duties, s.cover, (s.edu || []).map(e => [e.school, e.major]), (s.career_list || []).map(c => c.org)].flat(3).join(' ').toLowerCase();
    const pl = ob.querySelector('#pl'); let n = 30;
    const show = () => {
      const [, val, col, note] = M[RANK], L = all.filter(s => RANK === 'power' ? s.rank !== '비서' : P.people[s.id]).sort((a, b) => val(b) - val(a)), q = ob.querySelector('#pq').value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      const pv = P.prev?.v, pi = { power: 0, rep: 1, stress: 2 }[RANK], old = new Map(pv ? L.filter(s => pv[s.id]).sort((a, b) => pv[b.id][pi] - pv[a.id][pi]).map((s, i) => [s.id, i]) : []), now = new Map(L.filter(s => old.has(s.id)).map((s, i) => [s.id, i])); // 어제도 있던 사람끼리 견준다
      const move = s => { if (!pv) return ''; if (!old.has(s.id)) return '<em class="mv new">새로</em>'; const d = old.get(s.id) - now.get(s.id); return d ? `<em class="mv ${(d > 0) === (RANK !== 'stress') ? 'good' : 'bad'}" aria-label="${Math.abs(d)}계단 ${d > 0 ? '상승' : '하락'}">${d > 0 ? '▲' : '▼'}${Math.abs(d)}</em>` : '<em class="mv">–</em>'; };
      const more = s => RANK !== 'stress' ? '' : `<br><span class="faint small">${[X(s.id).ot ? `이달 야근 ${X(s.id).ot}분` : '', X(s.id).leave != null ? `남은 연차 ${X(s.id).leave}일` : ''].filter(Boolean).join(' · ')}</span>`;
      const R = L.map((s, i) => [s, i]).filter(([s]) => q.every(w => hay(s).includes(w))); // 순위 번호는 전체 순위 그대로 둔다
      ob.querySelector('#rn').textContent = note;
      pl.innerHTML = (pv && R.length ? `<div class="power-row hd"><span>순위</span><span></span><span>직원</span><span></span><span class="num">점수</span><span>변동<small>(전일 대비)</small></span></div>` : '') + R.slice(0, n).map(([s, i]) => `<div class="power-row ${pv ? 'mvd' : ''}" data-staff="${s.id}"><span class="num faint">${i + 1}</span>${face(s)}<span>${esc(s.title)} <span class="faint small num">${esc(s.name)}</span>${more(s)}</span><div class="pbar"><i style="width:${val(s)}%;background:${col(val(s))}"></i></div><span class="num">${val(s)}</span>${move(s)}</div>`).join('') + (R.length > n ? `<p style="text-align:center"><button class="btn" id="pm">더 보기 (남은 ${R.length - n}명)</button></p>` : '') || '<div class="empty">맞는 직원이 없습니다</div>';
      const pm = pl.querySelector('#pm'); if (pm) pm.onclick = () => { n += 30; show(); };
      const rd = ob.querySelector('#rd'); rd.innerHTML = '';
      if (RANK === 'stress' && L.length) { // 부서마다 얼마나 지쳐 있는지
        const D = new Map(); for (const s of L) (D.get(s.dept) || D.set(s.dept, []).get(s.dept)).push(val(s)); const avg = a => a.reduce((x, y) => x + y, 0) / a.length, hot = L.filter(s => val(s) >= 55).length;
        rd.innerHTML = `<div class="rk-sum"><div><b>${avg(L.map(val)).toFixed(0)}점</b><span>전체 평균</span></div><div><b>${hot}명</b><span>55점 이상</span></div><div><b>${L.filter(s => X(s.id).ot).length}명</b><span>이달 야근</span></div></div>
          <details class="acc"><summary><b>부서별 평균</b><span class="tag">${D.size}개 부서</span></summary><div class="grp-b">${[...D].map(([d, a]) => [d, avg(a), a.length]).sort((a, b) => b[1] - a[1]).map(([d, v, c]) => `<div class="power-row dept"><span>${esc(d)} <span class="faint small">${c}명</span></span><div class="pbar"><i style="width:${v}%;background:${col(v)}"></i></div><span class="num">${v.toFixed(0)}</span></div>`).join('')}</div></details>`; }
    };
    ob.querySelector('#pq').oninput = () => { n = 30; show(); };
    ob.querySelectorAll('[data-r]').forEach(b => b.onclick = () => { RANK = b.dataset.r; n = 30; ob.querySelectorAll('[data-r]').forEach(x => x.classList.toggle('on', x === b)); show(); });
    show();
  };
  const draw = k => {
    if (k === 'tree') {
      const desks = ['bigtech', 'semi', 'growth', 'consumer', 'health'], C = {
        cio: [...desks.map(d => { const L = by(s => s.desk === d && s.id !== 'head_' + d && s.room?.startsWith(d + '_desk')); return lead('head_' + d, L.length, rank3(L)); }), /* 종목 하나가 팀 하나이고 그 팀을 이끄는 사람이 수석이다 */ ...(S.get('industry_head') ? [lead('industry_head', by(s => ['산업 동향 분석', '섹터 분석'].includes(s.dept)).length - 1, [group('산업 동향 분석팀', by(s => s.dept === '산업 동향 분석' && s.id !== 'industry_head'), 'industry_desk'), team('섹터 분석팀', '섹터 분석', 'sector_desk')].join(''))] : [team('산업 동향 분석팀', '산업 동향 분석', 'industry_desk'), team('섹터 분석팀', '섹터 분석', 'sector_desk')]), team('미국 야간 데스크', '미국 야간', 'night_desk'), team('여론 분석팀', '여론 분석', 'sns_desk'), team('규제·뉴스 데스크', '규제·뉴스', 'reg_desk'), team('신종목발굴팀', '신종목발굴', 'scout_desk')],
        ce: [lead('head_macro', by(s => s.room === 'macro_desk' || ['유가 분석', '금·가상자산 분석'].includes(s.dept)).length, [group('거시 담당', by(s => s.room === 'macro_desk'), 'macro_desk'), team('유가 분석팀', '유가 분석', 'oil_desk'), team('금·가상자산 분석팀', '금·가상자산 분석', 'alt_desk')].join(''))],
        qh: [team('Quant', 'Quant', 'quant_room'), team('기술적분석팀', '기술적분석', 'ta_desk')],
        hr_0: [group('HR', by(s => s.dept === 'HR' && s.id !== 'hr_0'), 'hr_desk'), team('정보공유팀', '정보공유', 'brief_desk'), team('기록연구팀', '기록연구', 'records_desk'), team('행정/서무', '행정/서무', 'ops_desk')],
        '부회장 직속': [group('부회장 비서실', by(s => s.room === 'vc_sec'), 'vc_sec'), team('클라이언트팀', '클라이언트', 'client_desk'), team('건물관리본부', '건물관리', 'facility_desk')],
        lab_deputy: [rank3(by(s => s.room === 'labs' || s.room === 'labs_b')), group('해외협력실', by(s => s.room === 'situation_room'), 'situation_room'), group(`해외 지사 ${new Set([...S.values()].map(x => x.branch).filter(Boolean)).size}곳`, by(s => !!s.branch), null)],
        '연구소장 직속': [group('연구소장 비서실', by(s => s.room === 'lab_sec'), 'lab_sec')],
        '감사본부장 직속': [group('컴플라이언스 부문', by(s => s.room === 'compliance'), 'compliance'), group('감사본부장 비서실', by(s => s.room === 'audit_sec'), 'audit_sec')] };
      C['회장 직속'] = [group('회장 비서실', by(s => s.room === 'chair_sec'), 'chair_sec')];
      const B = { vc: ['본부', ['cio', 'ce', 'qh', 'hr_0']], lab_head: ['연구소', ['lab_deputy']], audit_head: ['컴플라이언스 · 서열 밖 거부권', []] }, OWN = { chairman: '회장 직속', vc: '부회장 직속', lab_head: '연구소장 직속', audit_head: '감사본부장 직속' };
      // 뻗어 나가는 조직도: 위에서 아래로 갈라지고, 고른 가지가 금색으로 이어진다. 누르면 그 아래 조직이 펼쳐진다
      let one = 'vc', two = 'cio'; const S_ = Object.fromEntries([...S.keys()].map(k => [k, 1]));
      const pick = (id, on, extra = '') => { const s = S.get(id); return `<div class="ox-c"><button class="ox-n ${on ? 'on' : ''}" ${extra || `data-o="${id}"`}>${face(s)}<b>${esc(s.title.replace(/\s*\(.*\)/, ''))}</b><small>${esc(s.name)}</small></button>${on && OWN[id] ? `<button class="ox-s ${two === OWN[id] ? 'on' : ''}" data-o="${OWN[id]}"><i></i><span>${OWN[id].replace(' ', '<br>')}</span></button>` : ''}</div>`; }; // 직속 조직은 임원과 같은 줄에 두지 않고 그 옆의 작은 동그라미로 둔다
      const wire = () => { const box = ob.querySelector('.ox'), svg = ob.querySelector('.ox-l'); if (!box) return; const q = box.getBoundingClientRect(), R = [...box.querySelectorAll('.ox-r')].map(r => [...r.querySelectorAll('.ox-n')].map(e => { const b = e.getBoundingClientRect(); return { x: b.left + b.width / 2 - q.left, t: b.top - q.top, b: b.bottom - q.top, on: e.classList.contains('on') }; })), P = [];
        for (let i = 0; i + 1 < R.length; i++) { const p = R[i].find(n => n.on); for (const c of R[i + 1]) { const y = (Math.max(...R[i].map(n => n.b)) + c.t) / 2, dx = c.x - p.x, r = Math.min(12, Math.abs(dx) / 2, (c.t - y)), g = Math.sign(dx); P.push([c.on, Math.abs(dx) < 1 ? `M${p.x} ${p.b + 3}V${c.t - 3}` : `M${p.x} ${p.b + 3}V${y - r}Q${p.x} ${y} ${p.x + g * r} ${y}H${c.x - g * r}Q${c.x} ${y} ${c.x} ${y + r}V${c.t - 3}`]); } }
        const l = two in S_ ? R.at(-1).find(n => n.on) : null, pn = box.querySelector('.ox-p').getBoundingClientRect().top - q.top; if (l) P.push([true, `M${l.x} ${l.b + 3}V${pn}`]);
        svg.setAttribute('viewBox', `0 0 ${q.width} ${q.height}`); svg.innerHTML = P.sort((a, b) => a[0] - b[0]).map(([on, d]) => `<path d="${d}" fill="none" stroke="${on ? '#c9a24b' : '#c3cddd'}" stroke-width="${on ? 2.2 : 1.5}" stroke-linecap="round"/>`).join(''); };
      const spread = () => { const s = S.get(two); ob.querySelector('#ox').innerHTML = `<div class="ox"><svg class="ox-l" aria-hidden="true"></svg><div class="ox-r">${pick('chairman', true, 'data-staff="chairman"')}</div><div class="ox-r">${Object.keys(B).map(id => pick(id, id === one)).join('')}</div>${B[one][1].length ? `<div class="ox-r">${B[one][1].map(id => pick(id, id === two)).join('')}</div>` : ''}
        <div class="ox-p org"><header>${s ? node(s) : `<b>${esc(two)}</b>`}<span class="tag">${esc(B[one][0])}</span></header>${rail(C[two].filter(Boolean))}</div></div>`; wire(); };
      ob.innerHTML = `<div id="ox"></div><details class="acc" style="margin-top:16px"><summary><b>전체 조직도 펼치기</b></summary><div class="org" style="padding:14px 12px 18px">${node(S.get('chairman'))}${rail([group('회장 비서실', by(s => s.room === 'chair_sec'), 'chair_sec'), ...Object.entries(B).map(([id, [n, L]]) => board(id, n, [...L, OWN[id]].map(x => col(x, C[x]))))])}</div></details>`;
      spread(); ob.querySelector('#ox').onclick = e => { const b = e.target.closest('[data-o]'); if (!b) return; const id = b.dataset.o; if (B[id]) { one = id; two = B[id][1][0] || OWN[id]; } else two = two === id && !S.get(id) ? B[one][1][0] || id : id; spread(); }; // 직속 동그라미는 다시 누르면 접힌다
      new ResizeObserver(wire).observe(ob.querySelector('#ox'));
    }
    if (k === 'power') rank();
    if (k === 'hr') ob.innerHTML = `${cul.hr_news.map(n => `<div class="hrn"><span class="num faint">${n.date}</span><span><b>${esc(n.title)}</b><br><span class="muted">${esc(n.text)}</span>${n.by && S.get(n.by) ? `<br><span class="small faint">올린 사람 · ${esc(S.get(n.by).title)}</span>` : ''}</span></div>`).join('')}
      <h2 class="sec" style="margin-top:26px">이번에 합류한 팀</h2><div style="display:flex;flex-wrap:wrap;gap:8px">${all.filter(s => s.new && s.rank !== '리서치 어시스턴트').map(who).join('')}</div>
      `;
    if (k === 'rel') ob.innerHTML = relGraph(S);
  };
  ob.addEventListener('click', e => { const b = e.target.closest('.pl'); if (!b) return; e.stopPropagation(); const u = b.closest('li').querySelector(':scope > .rail'); u.hidden = !u.hidden; b.setAttribute('aria-expanded', !u.hidden); b.textContent = u.hidden ? '+' : '−'; }, true); // 플러스는 펼치기, 이름은 프로필
  bindTabs(main, draw); draw('tree'); keepTab(main);
  ob.addEventListener('keydown', e => { const n = e.target.closest('[data-staff]'); if (n && e.key === 'Enter') n.click(); });
}

function relGraph(S) {
  const ids = ['chairman', 'vc', 'cio', 'ce', 'qh', 'lab_head', 'audit_head', 'head_bigtech', 'head_semi', 'head_growth', 'head_consumer', 'head_health', 'head_macro', 'ta_0', 'nvda_sr', 'lab_0', 'comp_0', 'macro_1'];
  const Wd = 760, Hd = 560, cx = Wd / 2, cy = Hd / 2;
  const pos = Object.fromEntries(ids.map((id, i) => { const a = -Math.PI / 2 + i / ids.length * Math.PI * 2, r = i === 0 ? 0 : 220; return [id, i === 0 ? [cx, cy] : [cx + Math.cos(a) * r * 1.25, cy + Math.sin(a) * r]]; }));
  const lines = [];
  for (const id of ids) {
    const s = S.get(id), p = pos[id];
    if (s.rel.mentor && pos[s.rel.mentor]) lines.push(`<line x1="${p[0]}" y1="${p[1]}" x2="${pos[s.rel.mentor][0]}" y2="${pos[s.rel.mentor][1]}" stroke="#1b4f9c" stroke-width="1.2" opacity=".7"/>`);
    if (s.rel.rival && pos[s.rel.rival] && id < s.rel.rival) lines.push(`<line x1="${p[0]}" y1="${p[1]}" x2="${pos[s.rel.rival][0]}" y2="${pos[s.rel.rival][1]}" stroke="#d64545" stroke-width="1.2" stroke-dasharray="5 4"/>`);
    for (const c of s.rel.collab) if (pos[c] && id < c) lines.push(`<line x1="${p[0]}" y1="${p[1]}" x2="${pos[c][0]}" y2="${pos[c][1]}" stroke="#12a150" stroke-width="1"/>`);
  }
  return `<div class="panel"><div style="display:flex;gap:18px;font-size:13px;flex-wrap:wrap" class="muted"><span><b style="color:var(--acc)">━</b> 사수·부사수</span><span><b style="color:var(--down)">╍</b> 경쟁</span><span><b style="color:var(--up)">━</b> 협력</span><span class="faint">주요 인물 ${ids.length}명 · 이름을 누르면 프로필</span></div>
    <svg viewBox="0 0 ${Wd} ${Hd}" style="width:100%;display:block" role="img" aria-label="관계도">${lines.join('')}
    ${ids.map(id => { const s = S.get(id), [x, y] = pos[id]; return `<g data-staff="${id}" style="cursor:pointer"><circle cx="${x}" cy="${y}" r="24" fill="#eef1f5" stroke="#1b4f9c"/><clipPath id="c-${id}"><circle cx="${x}" cy="${y}" r="23"/></clipPath>
      <image href="${facePng(s)}" x="${x - 28}" y="${y - 22}" width="56" height="50" clip-path="url(#c-${id})"/><text x="${x}" y="${y + 40}" text-anchor="middle" font-size="11.5" fill="#191f28">${esc(s.title.replace('·플랫폼', ''))}</text></g>`; }).join('')}</svg></div>`;
}
import { portrait } from './chars.js';
const facePng = s => portrait(s.look, s.pid || s.id);

// ---------------- 운영 ----------------
export async function viewStatus(main) {
  let s; try { s = await api('status.json'); } catch (e) { return loadErr(main, e.message); }
  main.innerHTML = `<div class="eyebrow">운영 · ${kstDate(s.date)}</div><h1 class="title">운영</h1>
    <p class="muted">마지막 실행 ${kstTime(s.generated_at)} KST.</p>
    <div class="grid2"><div><h2 class="sec"><span class="rn">I</span>오늘 근무 블록</h2><table class="t"><tr><th>블록 · 예정과 실제 시작</th><th>상태</th><th>AI</th></tr>
      ${s.blocks.map(b => `<tr><td>${esc(b.name)}${b.note ? `<div class="small faint">${esc(b.note)}</div>` : ''}<div class="num small">예정 ${esc(b.plan)}${b.start ? ` · 시작 ${b.start}` : ''}</div></td><td><span class="st ${b.status}">${esc(b.status)}</span></td><td class="small" style="white-space:nowrap">${b.ai ? '사용' : '없음'}</td></tr>`).join('')}</table></div>
    <div><h2 class="sec"><span class="rn">II</span>비서실 브리핑</h2><ol class="brief">${s.briefing.map(l => `<li>${esc(l)}</li>`).join('')}</ol>
      <h2 class="sec" style="margin-top:26px"><span class="rn">III</span>데이터 제공처</h2><table class="t">${s.providers.map(p => `<tr><td>${esc(p.name)}</td><td><span class="st ${p.state}">${esc(p.state)}</span></td><td class="num small faint">${p.last ? kstTime(p.last) : ''} ${esc(p.detail || '')}</td></tr>`).join('')}</table></div></div>
    <hr class="rule"><h2 class="sec"><span class="rn">IV</span>실행 기록 (마지막 실행)</h2>
    <table class="t">${s.runs.map(r => `<tr><td>${esc(r.step)}</td><td class="num small">${kstTime(r.start)}~${kstTime(r.end)}</td><td><span class="st ${r.ok ? '완료' : '실패'}">${r.ok ? '완료' : '실패'}</span></td><td class="small faint">${esc(r.detail || '')}</td></tr>`).join('')}</table>
    <h2 class="sec" style="margin-top:26px"><span class="rn">V</span>실패·지연 기록 (최근 7일)</h2>
    ${s.failures.length ? `<table class="t">${s.failures.map(f => `<tr><td class="num small">${esc(f.start?.slice(0, 16).replace('T', ' '))}</td><td>${esc(f.step)}</td><td class="small faint">${esc(f.detail || '')}</td></tr>`).join('')}</table>` : '<div class="empty">최근 7일 실패 기록 없음</div>'}`;
}

// ---------------- 사규 ----------------
export async function viewRules(main) {
  const R = await api('org/rules.json').catch(() => null); if (!R) return loadErr(main, '사규를 불러오지 못했습니다');
  main.innerHTML = `<div class="eyebrow">사내 규정</div><h1 class="title">정관과 내규</h1>${tabsHtml(R.books.map(b => [b.id, b.name]), R.books[0].id)}<div id="rb"></div>`;
  // 법조문 꼴로 보인다: 장은 가운데, 조는 제목 뒤에 본문이 이어지고, 문단이 여럿이면 ①②③ 항으로 센다. 끝에 부칙
  const ymd = d => d.split('-').map(Number), hang = n => String.fromCharCode(0x2460 + n);
  const art = a => { const P = a.slice(1), [, no, nm] = a[0].match(/^(제\d+조)\s*\((.+)\)$/) || [, a[0], '']; return `<div class="art" data-a="${esc(a[0])}"><p><b>${esc(no)}${nm ? `(${esc(nm)})` : ''}</b> ${P.length > 1 ? `${hang(0)} ` : ''}${esc(P[0] || '')}</p>${P.slice(1).map((x, n) => `<p class="hang">${hang(n + 1)} ${esc(x)}</p>`).join('')}</div>`; };
  const draw = k => { const b = R.books.find(x => x.id === k), [y, m, d] = ymd(b.from), all = b.chapters.reduce((n, c) => n + c.articles.length, 0);
    main.querySelector('#rb').innerHTML = `<article class="law"><header><h2>${esc(b.name)}</h2><p>[시행 ${y}. ${m}. ${d}.] 전문 ${b.chapters.length}장 ${all}조 · 소관 ${esc(R.owner || '컴플라이언스')}</p></header><p class="law-a">${esc(b.about)}.</p>
      ${b.chapters.map((c, n) => `<details class="acc law-c" ${n ? '' : 'open'}><summary><b>${esc(c.title)}</b><span class="small muted">${esc(c.articles[0][0].match(/제\d+조/)?.[0] || '')}${c.articles.length > 1 ? `~${esc(c.articles.at(-1)[0].match(/제\d+조/)?.[0] || '')}` : ''}</span></summary><div class="law-b">${c.articles.map(art).join('')}</div></details>`).join('')}
      <section class="law-e"><h3>부칙</h3><p><b>제1조(시행일)</b> 이 ${esc(b.name === '정관' ? '정관' : b.name === '취업규칙' ? '규칙' : '지침')}은 ${y}년 ${m}월 ${d}일부터 시행한다.</p>${(b.history || []).length ? `<p><b>제2조(개정 연혁)</b></p>${b.history.map(h => `<p class="hang">${esc(h)}</p>`).join('')}` : ''}</section></article>`; };
  bindTabs(main, draw); draw(R.books[0].id);
  const [bk, at] = (hashArg('a') || '').split('~'); // 찾기에서 고른 조문
  if (at) { main.querySelector(`[data-tab="${CSS.escape(bk)}"]`)?.click(); reveal([...main.querySelectorAll('[data-a]')].find(x => x.dataset.a === at)); } else keepTab(main);
}

document.addEventListener('click', e => { if (e.target.closest('#req')) openDesk(); }); // 종목 보드의 종목 요청도 민원 창구에서 받는다
// ---------------- 오너 서한: 오너의 승인이 있어야 하는 일을 회사가 청한다 ----------------
export async function viewOwner(main) {
  const [S, L] = await Promise.all([staff(), api('owner.json').catch(() => [])]), wait = L.filter(x => x.status === '대기');
  main.innerHTML = `<div class="eyebrow">오너께 올리는 글</div><h1 class="title">오너 서한</h1><p class="small muted">분석하던 종목을 빼는 일, 공개 범위와 저장소에 닿는 일은 오너의 승인이 있어야 시행합니다. 승인을 기다리는 서한 ${wait.length}통, 지난 서한 ${L.length - wait.length}통.</p>
    ${L.map(x => `<article class="reply" style="margin:16px 0"><header><div class="lh-mark">A</div><div class="lh-name">AURUM</div><div class="lh-sub">${x.kind === 'stock' ? 'CLIENT DESK' : 'COMPLIANCE'} · SEOUL</div></header>
      <p class="lt-date">${kstTime(x.at)} <span class="tag ${x.status === '승인' ? 'green' : x.status === '반려' ? 'red' : 'gold'}">${x.status === '대기' ? '승인 대기' : esc(x.status)}</span></p><p class="lt-to">오너께</p><p class="lt-re">${esc(x.title)}</p>
      <p class="lt-main">${esc(x.why)}</p><h3>${x.kind === 'stock' ? '승인하시면 달라지는 것' : `고치려는 조문 · ${esc(x.article)}`}</h3><ul>${x.text.map(t => `<li>${esc(t)}</li>`).join('')}</ul>
      <p>${x.kind === 'stock' ? '승인하시면 창구 담당이 근무하는 시간에 처리해 그다음 날부터 뺍니다. 반려하시면 담당 팀이 그대로 이어 맡습니다.' : '심의 회의와 감사본부장의 검토를 마쳤습니다. 승인하시면 그날부터 시행하고, 반려하시면 지금 조문을 그대로 둡니다.'}</p><p style="text-align:right">${esc(S.get(x.from)?.title || '컴플라이언스')} 올림</p>
      ${x.status === '대기' ? `<p class="links"><button class="btn on" data-ans="승인" data-id="${esc(x.id)}">승인</button> <button class="btn" data-ans="반려" data-id="${esc(x.id)}">반려</button></p><div data-st="${esc(x.id)}"></div>` : `<p class="small faint">${kstTime(x.decided)} ${esc(x.status)}${x.note ? ` · ${esc(x.note)}` : ''}</p>`}</article>`).join('') || '<div class="empty"><b>지금 승인을 기다리는 서한이 없습니다</b>컴플라이언스가 오너의 승인이 있어야 하는 일을 올리면 여기에 옵니다.</div>'}
    ${deskLinked() ? '<p style="margin-top:18px"><button class="btn" id="unlink">이 기기 연결 끊기</button> <span class="small faint">이 기기에 저장한 접수용 토큰을 지웁니다.</span></p>' : ''}`;
  main.querySelectorAll('[data-ans]').forEach(b => b.onclick = () => fileIssue(main.querySelector(`[data-st="${b.dataset.id}"]`), { title: `[${b.dataset.ans}] ${b.dataset.id}`, label: 'owner-approval', done: '다음 갱신(약 5분) 때 서한에 표시됩니다.' }));
  const ul = main.querySelector('#unlink'); if (ul) ul.onclick = () => { deskUnlink(); ul.parentElement.innerHTML = '<span class="small muted">연결을 끊었습니다.</span>'; };
}

// ---------------- 1F 민원 데스크 ----------------
const reqTag = s => `<span class="tag ${s === '편입' ? 'green' : s === '반려' ? 'red' : 'gold'}">${esc({ 편입: '추가', 편출: '삭제' }[s] || s)}</span>`;
// 창구 담당의 근무시간: 지금 자리에 있는지, 아니면 언제 나오는지 (평일만 근무한다)
function deskHours(s) {
  const n = nowKst(), m = n.getHours() * 60 + n.getMinutes(), [a, b] = s?.hours || [540, 1170], work = d => d % 7 > 0 && d % 7 < 6, d = n.getDay();
  if (work(d) && m >= a + 8 && m < b - 5) return { open: true, say: '약 5분 안에 창구 담당이 처리합니다.' };
  let k = work(d) && m < a + 8 ? 0 : 1; while (!work(d + k)) k++;
  return { open: false, say: `창구 담당이 ${k === 0 ? '오늘' : k === 1 ? '내일' : '일월화수목금토'[(d + k) % 7] + '요일'} ${String(Math.floor(a / 60)).padStart(2, '0')}:${String(a % 60).padStart(2, '0')}쯤 출근하면 처리합니다.` };
}
export async function openDesk() {
  const [own, req, inq, uni, S] = await Promise.all([api('owner.json').catch(() => []), api('requests.json').catch(() => ({ items: [] })), api('inquiries.json').catch(() => []), api('universe.json').catch(() => ({ stocks: [] })), staff()]);
  const when = deskHours(S.get('client_1')), wait = req.waiting || [], team = t => [...S.values()].filter(s => s.cover?.length === 1 && s.cover[0] === t).length;
  openModal(`<div class="sheet-body"><div class="eyebrow">1F · 민원 창구</div><h2 class="title" style="font-size:22px">무엇을 도와드릴까요</h2>
    <p class="desk-now ${when.open ? 'on' : ''}"><b>${when.open ? '창구 담당 근무 중' : '창구 담당 퇴근'}</b>접수는 언제든 됩니다. ${when.say}</p>
    ${wait.length ? `<h3 class="ph">처리를 기다리는 접수 ${wait.length}건</h3><ul class="nl">${wait.map(x => `<li><span class="tag gold">${esc(x.kind)}</span> ${esc(x.q)} <span class="num faint small">${kstTime(x.at)} 접수</span></li>`).join('')}</ul>` : ''}
    ${own.some(x => x.status === '대기') ? `<p><a class="btn on" data-close href="#/owner">승인을 기다리는 서한 ${own.filter(x => x.status === '대기').length}통</a></p>` : ''}
    <h3 class="ph">질의</h3><form id="iq" class="desk-f"><textarea name="q" required maxlength="200" rows="2" placeholder="예: 엔비디아 현금흐름은 믿을 만한가 / 금리가 더 오르면 어떤 종목이 힘든가" aria-label="질문"></textarea><button class="btn on">질의 접수</button></form><div id="iqs"></div>
    <p class="small muted">맞는 부서로 보내, 담당 어시스턴트가 기안하고 전문가가 검토해 과장 전결로 회신합니다. 맡은 사람이 자리에 있을 때 답합니다.</p>
    <p><a class="btn" data-close href="#/inbox">답신함 ${inq.length}통</a></p>${inq.length ? `<ul class="nl">${inq.slice(0, 3).map(x => `<li><a data-close href="#/inquiry/${x.id}"><span class="tag gold">${esc(x.kind)}</span> ${esc(x.q)} <span class="num faint small">${kstTime(x.at)}</span></a></li>`).join('')}</ul>` : ''}
    <h3 class="ph" style="margin-top:22px">종목 분석 지시</h3><p class="small" style="margin:0"><b>종목 추가</b></p><form id="rq" class="desk-f"><input name="q" required maxlength="40" placeholder="종목명 또는 티커 (예: Netflix, NFLX)" aria-label="종목명 또는 티커"><button class="btn on">접수</button></form><div id="rqs"></div>
    <p class="small muted">종목을 확인하면 HR이 담당 팀을 신설하고, 자리가 모자라면 건물관리본부가 방을 새로 냅니다. 미국과 파리 상장 종목을 받습니다.</p>
    <details class="acc cat-s"><summary><b>종목 삭제</b><span class="tag">${uni.stocks.length}종목에서 고르기</span></summary><div style="padding:12px"><div class="chips" id="dl">${uni.stocks.map(s => `<button type="button" data-t="${s.ticker}">${esc(s.name)}</button>`).join('')}</div><div id="dls"></div></div></details>
    ${req.items.length ? `<ul class="nl">${req.items.slice(0, 6).map(x => `<li>${reqTag(x.status)} <b>${esc(x.name || x.q)}</b> <span class="num faint small">${kstTime(x.at)}</span><br><span class="small">${esc(x.reason)}</span></li>`).join('')}</ul>` : ''}
    <p class="small faint" style="margin-top:14px">이 화면에서 바로 접수됩니다. 처음 한 번만 오너의 기기를 연결합니다.</p></div>`, sh => {
    sh.querySelector('#iq').onsubmit = async e => { e.preventDefault(); const q = new FormData(e.target).get('q').trim(); if (q && await fileIssue(sh.querySelector('#iqs'), { title: `[질의] ${q.slice(0, 60)}`, body: `### 질문\n\n${q}`, label: 'inquiry', done: `${when.say} 회신은 답신함으로 옵니다.` })) e.target.reset(); };
    sh.querySelector('#rq').onsubmit = async e => { e.preventDefault(); const q = new FormData(e.target).get('q').trim(); if (q && await fileIssue(sh.querySelector('#rqs'), { title: `[종목 요청] ${q}`, body: `### 요청 종류\n\n편입\n\n### 종목명\n\n${q}\n\n### 티커\n\n${q}\n\n### 이유\n\n오너 지시`, label: 'stock-request', done: `${when.say} 종목을 확인하면 HR이 팀을 꾸립니다.` })) e.target.reset(); };
    sh.querySelectorAll('#dl button').forEach(b => b.onclick = () => { const s = uni.stocks.find(x => x.ticker === b.dataset.t), box = sh.querySelector('#dls');
      sh.querySelectorAll('#dl button').forEach(x => x.classList.toggle('on', x === b));
      box.innerHTML = `<p class="small"><b>${esc(s.name)}(${s.ticker})</b> 분석을 멈춰 달라고 접수합니다. 바로 빠지지 않습니다. 클라이언트팀이 오너 서한으로 여쭙고, 오너가 승인하면 그다음 날부터 새 예측을 내지 않습니다. 담당 팀 ${team(s.ticker)}명의 자리도 없어집니다. 지난 예측과 리포트는 남고, 이미 낸 예측은 만기까지 채점합니다. 나중에 다시 추가할 수 있습니다.</p><button class="btn on">${esc(s.name)} 삭제 승인 요청</button><div></div>`;
      box.querySelector('.btn').onclick = async e => { const go = e.currentTarget; go.disabled = true; if (!await fileIssue(box.lastElementChild, { title: `[종목 삭제] ${s.name}`, body: `### 요청 종류\n\n편출\n\n### 종목명\n\n${s.name}\n\n### 티커\n\n${s.ticker}\n\n### 이유\n\n오너 지시`, label: 'stock-request', done: `${when.say} 오너 서한이 도착하면 거기서 승인하거나 반려합니다.` })) go.disabled = false; }; });
  });
}

// ---------------- 회신 봉투와 답신함 ----------------
const SEEN = 'aurum_inq_seen';
const seen = () => { try { return JSON.parse(localStorage.getItem(SEEN)) || []; } catch { return []; } }; // 이 기기에서 열어 본 회신 (없어도 화면은 그대로 돈다)
const mark = id => { try { localStorage.setItem(SEEN, JSON.stringify([...new Set([...seen(), id])].slice(-300))); } catch { } };
const letter = (x, S) => { const p = S.get(x.expert), li = a => a.map(t => `<li>${esc(t)}</li>`).join('');
  return `<article class="reply"><header><div class="lh-mark">A</div><div class="lh-name">AURUM</div><div class="lh-sub">RESEARCH · SEOUL</div></header>
    <p class="lt-date">${kstTime(x.at)}</p><p class="lt-to">오너께</p><p class="lt-re">물으신 것 · ${esc(x.q)}</p>
    <p class="lt-main">${esc(x.summary)}</p>${(x.more || []).map(t => `<p>${esc(t)}</p>`).join('')}
    ${x.basis?.length ? `<h3>근거</h3><ul>${li(x.basis)}</ul>` : ''}${x.flip?.length ? `<h3>생각을 바꿀 조건</h3><ul>${li(x.flip)}</ul>` : ''}${x.deep ? `<h3>덧붙이는 말</h3><p>${esc(x.deep)}</p>` : ''}${x.gaps ? `<h3>확인하지 못한 것</h3><p>${esc(x.gaps)}</p>` : ''}
    <footer><div><p>${esc(p?.title || '')} 드림</p><p class="lt-name">${esc(p?.name || '')}</p><p class="small">${x.steps.map(s => `${esc(s.step)} ${esc(S.get(s.who)?.title || '')}`).join(' · ')}</p></div><div class="lt-seal">A</div></footer>
    <p class="lt-fine">AURUM의 회신은 AI가 만든 추정이며 투자 권유가 아닙니다. 투자 판단과 책임은 이용자에게 있습니다.</p></article>`; };
export async function openLetter(x) { const S = await staff(); mark(x.id); openModal(`<div class="reply-wrap">${letter(x, S)}<p class="reply-act"><a class="btn" href="#/inbox" data-close>답신함</a><a class="btn ghost" href="#/inquiry/${x.id}" data-close>결재 과정 보기</a></p></div>`, sh => sh.classList.add('paper')); }
// 봉투: 화면 가운데에 뜨고, 누르면 열려 답신이 나온다
export function showEnvelope(x, more = 0) {
  document.getElementById('env')?.remove();
  const d = document.createElement('div'); d.id = 'env'; d.className = 'env-back';
  d.innerHTML = `<button class="env" aria-label="도착한 회신 열기"><span class="env-flap"></span><span class="env-seal">A</span><span class="env-to">오너께</span><span class="env-from">AURUM 민원 창구</span></button><p class="env-hint">${x.status === '대기' ? '승인을 청하는 서한이' : '회신이'} 도착했습니다${more ? ` (외 ${more}통)` : ''}<br><small>봉투를 눌러 여세요</small></p><button class="env-later">나중에</button>`;
  document.body.appendChild(d);
  d.querySelector('.env').onclick = () => { d.classList.add('open'); setTimeout(() => { d.remove(); if (x.status === '대기') { mark(x.id); PAGE.hash = '#/owner'; } else openLetter(x); }, 620); }; // 승인을 청하는 글이면 오너 서한으로
  d.querySelector('.env-later').onclick = () => d.remove(); // 닫기만 한다. 다음에 다시 뜬다
}
export async function checkInbox() {
  if (document.getElementById('env') || document.querySelector('.sheet')) return;
  const [own, all] = await Promise.all([api('owner.json').catch(() => []), api('inquiries.json').catch(() => [])]), s = seen(), n = [...all, ...own.filter(x => x.status === '대기')].filter(x => !s.includes(x.id));
  if (n.length) showEnvelope(n[n.length - 1], n.length - 1); // 가장 오래 기다린 것부터
}
export async function viewInbox(main) {
  const S = await staff(), all = await api('inquiries.json').catch(() => []), s = seen();
  main.innerHTML = `<div class="eyebrow">1F 민원 창구</div><h1 class="title">답신함</h1><p class="small muted">받은 회신 ${all.length}통${all.some(x => !s.includes(x.id)) ? ` · 안 읽은 것 ${all.filter(x => !s.includes(x.id)).length}통` : ''}</p>
    <div class="inbox">${all.map(x => `<button class="inb ${s.includes(x.id) ? '' : 'new'}" data-i="${x.id}"><span class="inb-env"><i></i></span><span class="inb-t"><b>${esc(x.q)}</b><em>${esc(S.get(x.expert)?.title || '')} · ${esc(x.kind)} · ${kstTime(x.at)}</em></span>${s.includes(x.id) ? '' : '<span class="tag red">새 회신</span>'}</button>`).join('') || '<div class="empty"><b>아직 받은 회신이 없습니다</b><a class="btn" href="#/floor/1F?room=window_desk">민원 창구에서 질의하기</a></div>'}</div>`;
  main.querySelectorAll('.inb').forEach(b => b.onclick = () => { b.classList.remove('new'); b.querySelector('.tag')?.remove(); openLetter(all.find(x => String(x.id) === b.dataset.i)); });
}

// 질의 회신: 보고서 형식
export async function viewInquiry(main, id) {
  const S = await staff(), all = await api('inquiries.json').catch(() => []), x = all.find(r => String(r.id) === String(id));
  if (!x) { main.innerHTML = '<div class="empty"><b>회신을 찾지 못했습니다</b><a href="#/" style="color:var(--acc)">빌딩으로</a></div>'; return; }
  const p = i => S.get(i), li = a => a.map(t => `<li>${esc(t)}</li>`).join('');
  main.innerHTML = `<a class="back-tl" href="#/floor/1F?room=window_desk" aria-label="민원 창구로">BACK</a><div class="eyebrow">질의 회신 · ${esc(x.kind)}${x.subject ? ' · ' + esc(x.subject) : ''} · ${esc(x.level)}</div>
    <h1 class="title" style="font-size:25px">${esc(x.q)}</h1>
    <div class="stamps">${x.steps.map(s => `<div class="stamp"><div class="seal ok">${esc(s.step)}${face(p(s.who))}</div>${esc(p(s.who)?.title || '')}</div>`).join('')}</div>
    <div class="reader"><article class="prose"><p style="font-size:18.5px"><b>핵심 답변.</b> ${esc(x.summary)}</p>${(x.more || []).map(t => `<p>${esc(t)}</p>`).join('')}
      ${x.basis?.length ? `<h2>근거</h2><ul>${li(x.basis)}</ul>` : ''}${x.flip?.length ? `<h2>생각을 바꿀 조건</h2><ul>${li(x.flip)}</ul>` : ''}
      ${x.deep ? `<h2>담당 전문가의 보완 답변</h2><p>${esc(x.deep)}</p>` : ''}${x.gaps ? `<h2>확인하지 못한 것</h2><p>${esc(x.gaps)}</p>` : ''}
      <h2>누가 답했나</h2><p><button class="facebtn" data-staff="${x.expert}">${face(p(x.expert))}<span>${esc(p(x.expert)?.title)}</span></button> ${esc(x.expert_note)}. ${x.stance ? `이 사안을 ${esc(x.stance)}.` : ''}</p>
      <ol class="small">${x.steps.map(s => `<li><b>${esc(s.step)}</b> ${esc(p(s.who)?.title || '')} · ${kstTime(s.at)} · ${esc(s.note)}</li>`).join('')}</ol>
      <p class="small muted">출처: ${esc((x.sources || []).join(', '))}${x.ticker ? ` · <a href="#/stock/${x.ticker}" style="color:var(--acc)">종목 화면</a>` : ''}</p>
</article></div>`;
}

// ---------------- 소개 ----------------
export async function viewAbout(main) {
  const S = await staff(), [cul, uni] = await Promise.all([api('org/culture.json'), api('universe.json')]);
  main.innerHTML = `<div class="eyebrow">소개</div><h1 class="title">정보와 논리로, 확률을 정직하게</h1>
    <p class="lede">AURUM은 라틴어로 금입니다. 지정한 개별 종목의 주가를 10개 기간으로 예측하고, 그 근거와 과거 성적을 함께 공개하는 AI 리서치 회사입니다.</p>
    <section class="about-sec"><div class="lab">A<b>AURUM 정신</b></div><div><p style="font-size:20px;color:var(--acc2);margin-top:0">${esc(cul.motto)}</p>
      <ul class="credo">${cul.credo.map(c => `<li>${esc(c)}</li>`).join('')}</ul><p class="muted">${cul.ritual.map(esc).join(' · ')}</p></div></section>
    <section class="about-sec"><div class="lab">B<b>일하는 방식</b></div><div><p>리서치 하우스, 전략 컨설팅, 사모펀드의 운영 관행을 정리해 부서마다 맞는 것을 가져왔습니다.</p>
      ${cul.practice.map(p => `<h3 class="ph">${esc(p.from)} → ${esc(p.to)}</h3><ul class="muted">${p.rules.map(r => `<li>${esc(r)}</li>`).join('')}</ul>`).join('')}</div></section>
    <section class="about-sec"><div class="lab">I<b>회사 소개</b></div><div><p>직원 ${S.size}명은 모두 AI 캐릭터입니다. 애널리스트부터 회장까지 각자 성격과 분석 성향이 다르고, 성과에 따라 영향력이 달라집니다. 성격과 관계는 회사 판단에 비계량 요소로 들어갑니다. 늘 낙관적인 사람의 상향은 조금 덜어 보고, 친한 사이의 같은 의견은 낮춰 보며, 경쟁 상대가 같은 결론을 내면 높여 봅니다. 누구의 의견이 왜 더 무겁게 반영됐는지는 종목 화면에 그대로 적습니다.</p>
      <p>리포트는 직원들이 씁니다. 담당자가 기안하고, 상사가 검토해 돌려보내고, 고쳐서 다시 올리고, 협조와 결재를 거쳐 발행합니다. 오간 의견과 고친 문장은 사내의 결재 기록에 남습니다.</p>
      <p class="muted">분석 대상 종목 ${uni.stocks.length}개 · 부서 ${new Set([...S.values()].map(s => s.dept)).size}곳 · 직원 ${S.size}명 · 미국과 파리 두 거래소 · 오늘 시가부터 5년까지 10개 기간</p><p class="small faint">인원과 조직도는 HR이 채용, 이동, 계약 종료를 명부에 올리는 대로 바뀝니다.</p></div></section>
    <section class="about-sec"><div class="lab">II<b>예측 방법</b></div><div><div class="flow">
      ${[['8F', '1 · Quant', '기준 예측', '과거 수익률과 변동성으로 기간별 분포를 낸다. "의견 없는 상태"의 기준선.'],
        ['5F', '2 · 종목팀', '담당자의 목표가', '수석과 담당 애널리스트가 1·3·12개월 목표가를 가격 하나로 낸다.'],
        ['9F', '3 · 위원회', '회사 목표가', '직급·평판·성적에 성격과 관계를 더해 가중하고, 회사의 가격 하나를 정한다.'],
        ['8F', '4 · Quant', '나란히 채점', '기준 예측과 회사 목표가를 따로 채점한다. 맞힌 사람은 평판과 파워가 오른다.']].map(([f, k, b, s]) => `<button onclick="navigator.standalone?location.replace('#/floor/${f}'):location.hash='#/floor/${f}'"><span class="k">${k}</span><b>${b}</b><span>${s}</span></button>`).join('')}
      </div><p class="small muted">회사 목표가는 담당 애널리스트들이 분석해 낸 가격을 파워와 지난 성적으로 가중해 정합니다. 퀀트의 산식은 견줄 기준이고 만기에는 서로를 검증합니다. 산식에서 평소 움직임의 2.5배보다 먼 값만 거르고, 성격과 관계가 한 사람의 가중치를 바꾸는 폭은 30%까지입니다. 만기 성적이 쌓이면 담당자의 가격을 얼마나 믿을지도 스스로 조정합니다. 장기 기대수익은 연 6%로 두고, 최근 변동성(EWMA)과 장기 변동성을 기간에 따라 섞어, 실제 가격이 목표가의 ±5%·±10%·±30% 안에서 끝날 확률을 셈합니다. 6개월 이상 기간의 상승 확률에는 그 종목이 과거 같은 기간에 실제로 오른 빈도를 섞습니다. 상장 후 250거래일 미만이면 흔들림을 1.5배 크게 잡습니다.</p></div></section>
    <section class="about-sec"><div class="lab">III<b>채점 방법</b></div><div><p>모든 예측은 발행 시각과 함께 추가 전용 원장에 기록하고 고치지 않습니다. 만기가 되면 절대 오차율, 방향 적중, 범위에 든 비율, 분위수 손실로 자동 채점합니다. 대표 성적은 기준선(어제 종가 그대로) 대비 스킬 점수입니다.</p>
      <p>긴 기간은 매일 낸 예측의 기간이 겹쳐 독립된 표본이 아닙니다. 그래서 겹침을 감안한 유효 표본 수를 함께 적고, 표본이 30 미만이면 색을 입히지 않습니다. 개장 15분 전 이후에 기록된 오늘 예측은 지각으로 표시하고 채점에서 뺍니다.</p></div></section>
    <section class="about-sec"><div class="lab">IV<b>한계와 면책</b></div><div><p>예측은 적중을 보장하지 않습니다. 단기 기간에서 기준선을 이기기는 매우 어렵고, 기준선을 못 이기는 기간은 성적표에 그대로 보입니다. 시세는 무료 제공처의 지연 시세이며, 모든 시각은 KST입니다. 빌딩 화면의 업무 연출은 이벤트 기록의 재연이고, AI 부서 가동 전의 장면은 시연으로 표시합니다.</p>
      <p style="border-left:2px solid var(--acc);padding-left:14px">AURUM의 예측은 AI가 만든 확률적 추정이며 투자 권유가 아닙니다. 투자 판단과 책임은 이용자에게 있습니다.</p></div></section>
    <section class="about-sec"><div class="lab">V<b>알림 받는 법</b></div><div><p>텔레그램 채널과 이메일 알림은 <span class="tag">미연동</span> 상태입니다. 연결하기 전에는 이 사이트에서 확인해 주세요. 이메일 수신은 운영자에게 요청합니다.</p>
      <p class="muted">저장소: ${REPO_URL ? `<a href="${REPO_URL}" target="_blank" rel="noopener" style="color:var(--acc)">${REPO_URL}</a>` : '공개 저장소 개설 전 (0단계)'}</p></div></section>`;
}
