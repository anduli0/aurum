import { tower } from './local.js';
import { globe } from './globe.js';
// 사내 화면: 활동 일지, 메신저, 익명 게시판, 공지·교육, 시사 브리핑, 회의록, 포상·평판. 그리고 해외 지사 지구본.
// 사람 사이의 일은 사내 시뮬레이션(규칙 기반 에이전트)이고, 시장 수치만 실제 수집 자료다.
import { api, esc, face, staff, kstTime, todayKst, nowKst, loadErr, popover, md, messenger, roomsOf, reactions, fav, signLog, dayPick, reveal, hashArg, groupAcc, byDesk, seals, MSGR, BACK } from './util.js';
import { playMeeting, playCeremony, playEvent } from './meeting.js';
import { playReport, playTalk } from './report.js';

const SIM = '<span class="tag demo">시뮬레이션</span>';
const CAT = { 회의: '#3b6fd8', 커피챗: '#a8742a', 점심: '#2f9e6e', 저녁: '#d0645a', 티타임: '#9b6bc4', 보고: '#c48a1a', 교육: '#2a9fc4', 게시판: '#7a68c9', 포상: '#d4a017', 지사: '#22a36b', 일정: '#8b95a1', 휴게: '#5f8f7a' };
const nowMin = () => { const n = nowKst(); return n.getHours() * 60 + n.getMinutes(); };
const tmin = t => +t.slice(11, 13) * 60 + +t.slice(14, 16);
const t2 = s => s ? esc(s.title) : '';

export async function viewCompany(main, q) {
  let days, P, S;
  try { [days, P, S] = await Promise.all([api('society/index.json'), api('society/people.json'), staff()]); }
  catch (e) { return loadErr(main, e.message); }
  const today = todayKst(), day = q.get('d') && days.includes(q.get('d')) ? q.get('d') : days.includes(today) ? today : days[days.length - 1];
  const tab = q.get('tab') || 'home';
  const D = await api(`society/${day}.json`);
  const live = day === today, cut = live ? nowMin() : 1440, seen = x => tmin(x.t) <= cut;
  // 화면이 열 가지라 네 갈래로 묶는다. 윗줄에서 갈래를, 아랫줄에서 화면을 고른다
  const NAME = { home: '홈', notice: '공지·브리핑', log: '활동 일지', sign: '결재', work: '산출물', minutes: '회의록', plan: '일정', msg: '메신저', board: '익명 게시판', people: '포상·평판', build: '공사·개편' };
  const SETS = [['홈', ['home']], ['소식', ['notice', 'log']], ['업무', ['sign', 'work', 'minutes', 'plan', 'build']], ['소통', ['msg', 'board', 'people']]], now = tab === 'brief' ? 'notice' : tab, set = SETS.find(s => s[1].includes(now)) || SETS[1]; // 갈래를 누르면 늘 그 갈래의 첫 화면(가장 중요한 것)이 뜬다
  main.innerHTML = `
    <div class="intra-top"><span class="intra-logo">AURUM <b>인트라넷</b></span><span class="intra-day">${esc(day)}${live ? ' · 실시간' : ''}</span></div>
    
    <div class="co-sets" role="tablist">${SETS.map(([l, ks]) => `<button data-t="${ks[0]}" class="${l === set[0] ? 'on' : ''}">${l}</button>`).join('')}</div>
    <div class="co-bar">${set[1].length > 1 ? `<div class="co-sub" role="tablist">${set[1].map(k => `<button data-t="${k}" class="${k === now ? 'on' : ''}">${NAME[k]}</button>`).join('')}</div>` : ''}
      <select id="co-day" aria-label="날짜">${days.slice().reverse().map(d => `<option ${d === day ? 'selected' : ''}>${d}</option>`).join('')}</select></div>
    <div id="co-body"></div>`;
  const go = (t, d = day) => location.hash = `#/company?tab=${t}&d=${d}`;
  main.querySelectorAll('[data-t]').forEach(b => b.onclick = () => go(b.dataset.t));
  main.querySelector('#co-day').onchange = e => go(tab, e.target.value); dayPick(main.querySelector('#co-day')); if (['notice', 'build', 'plan'].includes(now)) main.querySelector('.daypick').hidden = true; // 공지와 공사는 모든 날의 것을 한곳에서 보고, 일정은 그 아래 달력에서 고른다
  const body = main.querySelector('#co-body');
  const R = { home, plan, log, msg, board, notice: news, brief: news, sign, work, minutes, people, build: (...a) => import('./works.js').then(m => m.viewWorks(...a)) }[tab] || log;
  try { await R(body, D, P, S, seen, live, days.filter(d => d <= day).slice(-7)); } catch (e) { console.error(e); body.innerHTML = '<div class="empty"><b>자료를 새로 올리는 중입니다</b>몇 분 뒤에 다시 열어 주세요.</div>'; } // 빈 화면으로 두지 않는다
}

// 활동 로그 한 줄을 누르면 그 일의 실제 대화를 팝업에서 한 줄씩 다시 재생한다
const GATHER = ['coffee', 'lunch', 'dinner'];
let REPLAY = null;
// 일지 한 줄에 이어진 장면. 같은 시각에 여러 대화가 있으니 이 줄에 적힌 사람들이 모두 있는 대화만 고른다
const sceneOf = (E, x) => { const all = e => new Set([e.actor, e.target, ...(e.with || e.with_ || [])]), need = (x.who || []).slice(0, 2), L = E.filter(e => e.t === x.t && e.dlg);
  return L.find(e => x.who?.length && x.who.every(i => all(e).has(i))) || L.find(e => need.length > 1 && need.every(i => all(e).has(i))); };
const stepOf = x => x.text.match(/^\[(기안|검토|수정|협조|결재)\]/)?.[1];
const docOf = (docs, x) => stepOf(x) && docs.find(d => x.text.includes(`'${d.title.slice(0, 26)}`) && (d.steps || d.approval).some(s => s.talk?.length));
async function replay(D, S, x, cx, cy, E, doc) {
  if (doc) return playReport(doc, S, stepOf(x));
  const ev = sceneOf(E, x);
  clearInterval(REPLAY); // 앞서 열어 둔 대화의 재생을 멈춘다 (두 대화가 한 창에 섞이지 않게)
  if (!ev) return popover(`<b>${esc(x.cat)}</b><p>${esc(x.text)}</p><p class="small muted">이 일은 대화 기록 없이 진행됐습니다.</p>`, cx, cy);
  if (ev.type === 'report' && S.get(ev.target)) { const min = e => +e.t.slice(11, 13) * 60 + +e.t.slice(14, 16), end = E.find(e => /^(approve|reject)$/.test(e.type) && e.actor === ev.target && e.target === ev.actor && min(e) >= min(ev) && min(e) - min(ev) <= (ev.dur || 5) + 2); return playTalk(ev, S, end?.type); }
  if (ev.type === 'ceremony') return playCeremony(ev, S);
  if (ev.type === 'meeting') return watch(ev, S, D.meetings.find(m => m.title === ev.title && m.chair === ev.actor));
  const W = ev.with || ev.with_ || [];
  const who = k => GATHER.includes(ev.type) ? [ev.actor, ...W][+k] : k === 'A' ? ev.actor : k === 'B' ? ev.target : W[+k];
  popover(`<div class="eyebrow">${esc(x.cat)} · ${kstTime(x.t)}</div>
    <div class="faces" style="margin:6px 0">${[ev.actor, ...(GATHER.includes(ev.type) ? W : [ev.target, ...W])].filter(i => S.get(i)).slice(0, 6).map(i => `<button class="facebtn" data-staff="${i}">${face(S.get(i))}<span class="small">${esc(t2(S.get(i)))}</span></button>`).join('')}</div>
    <ul class="dlg" id="rp"></ul><button class="btn ghost" id="rp-again" style="margin-top:8px">▶ 다시 보기</button>`, cx, cy);
  let k = 0;
  const play = () => { clearInterval(REPLAY); k = 0; const ul = document.getElementById('rp'); if (!ul) return; ul.innerHTML = '';
    const mine = REPLAY = setInterval(() => { if (!ul.isConnected || k >= ev.dlg.length) return clearInterval(mine);
      const [sp, text] = ev.dlg[k++], s = S.get(who(sp)); ul.insertAdjacentHTML('beforeend', `<li><b>${esc(s ? t2(s) : '')}</b> ${esc(text)}</li>`); }, 700); };
  document.getElementById('rp-again').onclick = play; play();
}

function pending() { return ''; }

// 일정표와 주간 업무 계획
async function plan(el, D, P, S) {
  const X = await api('plan.json').catch(() => null); if (!X) { el.innerHTML = '<div class="empty">일정표를 불러오지 못했습니다</div>'; return; }
  const F = await api('org/floors.json'), U = await api('universe.json'), room = id => { for (const f of F.floors) { const r = f.rooms.find(r => r.id === id); if (r) return `${f.id} ${r.name}`; } return ''; };
  const wdn = d => '일월화수목금토'[new Date(d + 'T12:00:00+09:00').getDay()], hhm = m => `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
  const COL = { 정기: '#1b4f9c', 심층: '#7a5ac8', 시장: '#c9a24b', 행사: '#12a150', 교육: '#12a150', 야간: '#d64545', 공사: '#b5651d' }, today = todayKst();
  const meet = x => x.items.filter(i => i.kind !== '시장'); let sel = X.days.find(x => x.date === today)?.date || X.days[0].date, ym = sel.slice(0, 7); const MS = [...new Set(X.days.map(x => x.date.slice(0, 7)))];
  const list = x => `<h3 class="ph">${+x.date.slice(5, 7)}월 ${+x.date.slice(8)}일 (${wdn(x.date)}) · ${x.items.length}건</h3><ul class="sched">${x.items.map(i => `<li><time>${hhm(i.m)}${i.dur ? `<small>${i.dur}분</small>` : ''}</time><div><span class="tag" style="background:${COL[i.kind] || '#6b7684'};color:#fff">${esc(i.kind)}</span> <b>${esc(i.title)}</b><p class="small muted">${[i.room && room(i.room), i.who && S.get(i.who) && '주재 ' + S.get(i.who).title, i.n && i.n + '명'].filter(Boolean).map(esc).join(' · ')}</p></div></li>`).join('') || '<li class="muted none">일정 없음</li>'}</ul>`;
  const cal = () => `<div class="cal"><div class="cal-m"><button data-go="-1" aria-label="지난달" ${ym === MS[0] ? 'disabled' : ''}>◀</button><b>${ym.slice(0, 4)}년 ${+ym.slice(5)}월</b><button data-go="1" aria-label="다음 달" ${ym === MS.at(-1) ? 'disabled' : ''}>▶</button></div><div class="cal-h">${['월', '화', '수', '목', '금', '토', '일'].map(d => `<span>${d}</span>`).join('')}</div><div class="cal-g">${'<span></span>'.repeat((new Date(X.days.find(x => x.date.startsWith(ym)).date + 'T12:00:00+09:00').getDay() + 6) % 7)}${X.days.filter(x => x.date.startsWith(ym)).map((x, k) => { const M = meet(x).sort((a, b) => (b.kind === '공사') - (a.kind === '공사')); return `<button data-d="${x.date}" class="${x.date === sel ? 'on' : ''} ${x.date === today ? 'now' : ''} ${x.date < today ? 'past' : ''}"><b>${+x.date.slice(8)}</b>${M.slice(0, 3).map(i => `<i style="background:${COL[i.kind] || '#6b7684'}">${esc(i.title)}</i>`).join('')}${M.length > 3 ? `<small>+${M.length - 3}</small>` : ''}</button>`; }).join('')}</div><p class="cal-key">${Object.entries(COL).filter(([k]) => k !== '교육').map(([k, c]) => `<span><i style="background:${c}"></i>${k === '행사' ? '행사·교육' : k}</span>`).join('')}</p></div>`;
  const w = X.week, end = new Date(Date.parse(w.week) + 4 * 864e5).toISOString().slice(0, 10);
  el.innerHTML = `<div class="co-grid"><div><div class="eyebrow">회의·일정 달력</div><div id="calbox"></div><div id="callist"></div></div>
    <aside><div class="eyebrow">주간 업무 계획 · ${+w.week.slice(5, 7)}.${+w.week.slice(8)}~${+end.slice(5, 7)}.${+end.slice(8)}</div>${U.desks.map(d => { const l = w.rows.filter(r => r.desk === d.id); return l.length ? `<details class="acc"><summary><span><b>${esc(d.name)}</b></span><span class="tag">${l.length}건</span></summary><ul class="sched">${l.map(r => `<li><time>${r.due}요일<small>까지</small></time><div><b>${esc(r.name)}</b> <button class="facebtn" data-staff="${r.who}">${face(S.get(r.who))}<span>${t2(S.get(r.who))}</span></button><p class="small">${esc(r.what)}</p></div></li>`).join('')}</ul></details>` : ''; }).join('')}<p class="small faint">과장이 ${kstTime(w.at)}에 정리</p></aside></div>`;
  const draw = () => { el.querySelector('#calbox').innerHTML = cal(); el.querySelector('#callist').innerHTML = list(X.days.find(x => x.date === sel)); el.querySelectorAll('.cal-g button').forEach(b => b.onclick = () => { sel = b.dataset.d; draw(); }); el.querySelectorAll('[data-go]').forEach(b => b.onclick = () => { ym = MS[MS.indexOf(ym) + +b.dataset.go]; sel = today.startsWith(ym) ? today : X.days.find(x => x.date.startsWith(ym)).date; draw(); }); }; draw();
}

// 인트라넷 첫 화면: 오늘 회사에서 벌어지는 일을 한눈에
async function home(el, D, P, S, seen, live) {
  const [flow, idx, inq, wk] = await Promise.all([api('reports/flow.json').catch(() => []), api('reports/index.json').catch(() => []), api('inquiries.json').catch(() => []), api(`work/${D.date}.json`).catch(() => ({ products: [], orders: [] }))]);
  const N = D.notices.filter(seen).slice().reverse(), B = D.board.filter(seen).slice().sort((a, b) => b.likes - a.likes), M = D.meetings.filter(seen).slice().reverse();
  const menu = N.find(n => n.cat === '식당'), go = (t, l) => `<a class="more" href="#/company?tab=${t}&d=${D.date}">${l} →</a>`;
  const card = (t, body, more = '') => `<section class="panel ic"><h3>${t}${more}</h3>${body}</section>`;
  const none = '<p class="small muted">아직 없습니다.</p>';
  el.innerHTML = `<div class="intra-grid">
    ${card('공지', N.filter(n => n.cat !== '식당').slice(0, 4).map(n => `<p><span class="tag gold">${esc(n.cat)}</span> ${esc(n.title)}</p>`).join('') || none, go('notice', '모두'))}
    ${card('오늘의 식단', menu ? `<ul class="menu-l">${menu.body.split(' / ').slice(0, 3).map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : none)}
    ${card('결재', `<p class="big"><b>${flow.filter(f => f.date === D.date).length}</b>건 진행 중 · <b>${idx.filter(r => r.date === D.date).length}</b>건 발행</p><p class="small muted">보고한 산출물 ${wk.products.length}건, 회의에서 맡은 일 ${wk.orders.length}건</p>`, go('sign', '결재 기록'))}
    ${card('익명 게시판', B.slice(0, 3).map(p => `<p><span class="tag">${esc(p.cat)}</span> ${esc(p.title)} <span class="faint small">공감 ${p.likes}</span></p>`).join('') || none, go('board', '모두'))}
    ${card('회의', M.slice(0, 3).map(m => `<p><span class="num faint small">${kstTime(m.t).slice(-5)}</span> ${esc(m.title)}</p>`).join('') || none, go('minutes', '회의록'))}
    ${card('오너 질의 회신', `<p><a class="btn" href="#/inbox">답신함 ${inq.length}통</a></p>` + inq.slice(0, 3).map(x => `<p><a href="#/inquiry/${x.id}" style="color:var(--acc)">${esc(x.q)}</a></p>`).join('') || '<p class="small muted">1F 민원 데스크에서 질의하면 이곳에 회신이 쌓입니다.</p>')}
    ${card('바로 가기', `<p class="links">${[['msg', '메신저'], ['log', '활동 일지'], ['plan', '일정·계획'], ['work', '업무 산출물'], ['people', '포상·평판']].map(([t, l]) => `<a class="btn" href="#/company?tab=${t}&d=${D.date}">${l}</a>`).join('')}<a class="btn" href="#/org">조직도</a><a class="btn" href="#/rules">정관·내규</a><a class="btn" href="#/floor/1F?room=window_desk">민원 데스크</a></p>`)}
  </div>`;
}

// 하루 수백 건이다: 갈래로 좁히고, 시간대로 접고, 한 번에 스무 건씩만 펼친다
const FEED = [['보고·결재', ['보고', '업무']], ['회의·일정', ['회의', '일정', '교육', '근무', '행사', '지사']], ['인사·평판', ['인사', '포상', '칭찬', '갈등', '신종목']], ['어울림', ['커피챗', '점심', '저녁', '티타임', '휴게']]];
const SLOT = [[0, '새벽', '00~06시'], [360, '아침', '06~09시'], [540, '오전', '09~12시'], [720, '점심 무렵', '12~14시'], [840, '오후', '14~18시'], [1080, '저녁', '18~21시'], [1260, '밤', '21~24시']];
async function log(el, D, P, S, seen, live) {
  const L = D.log.filter(seen), setOf = x => FEED.find(f => f[1].includes(x.cat))?.[0] || '그 밖', [evs, flow, idx] = await Promise.all([api(`events/${D.date}.json`).catch(() => ({})), api('reports/flow.json').catch(() => []), api('reports/index.json').catch(() => [])]), E = evs.demo || [], docs = [...flow, ...idx];
  // 오늘 달라진 사이: 한 쌍은 한 줄로. 누르면 까닭과 지금의 정도가 펼쳐진다
  const rel = (D.relations || []).filter(r => S.get(r.pair[0]) && S.get(r.pair[1]) && (Math.abs(r.d_aff) >= 5 || r.d_riv >= 4)), far = r => r.d_aff <= -5 || r.d_riv >= 4, TIES = [['가까워진 사이', rel.filter(r => !far(r)).sort((a, b) => b.d_aff - a.d_aff)], ['멀어지거나 겨룬 사이', rel.filter(far).sort((a, b) => a.d_aff - b.d_aff)]];
  const meter = (l, v, cls) => `<div class="tend"><span>${l}</span><div class="pbar ${cls}"><i style="width:${Math.max(0, Math.min(100, v))}%"></i></div><span class="num">${Math.round(v)}</span></div>`;
  const tie = r => `<details class="tie"><summary><span class="tie-f">${face(S.get(r.pair[0]))}${face(S.get(r.pair[1]))}</span><span class="tie-n">${esc(t2(S.get(r.pair[0])))}<br>${esc(t2(S.get(r.pair[1])))}</span><span class="tie-d">${r.d_aff ? `<b class="${r.d_aff > 0 ? 'hot' : 'cold'}">친밀 ${r.d_aff > 0 ? '+' : '−'}${Math.abs(r.d_aff)}</b>` : ''}${r.d_riv >= 4 ? `<b class="duel">경쟁 +${r.d_riv}</b>` : ''}</span></summary>
      <div class="tie-b">${r.why ? `<p class="small">${esc(r.why)}</p>` : ''}${meter('친밀', r.aff, '')}${meter('경쟁', r.riv, 'warn')}<p>${r.pair.map(i => `<button class="btn sm" data-staff="${i}">${esc(t2(S.get(i)))}</button>`).join(' ')}</p></div></details>`;
  const SETS = [...FEED.map(f => f[0]), '그 밖'].map(k => [k, L.filter(x => setOf(x) === k).length]).filter(x => x[1]), mine = L.filter(x => (x.who || []).some(i => fav.has(i))).length;
  const mark = x => { const doc = docOf(docs, x), ev = !doc && sceneOf(E, x); return doc || ['report', 'meeting', 'ceremony'].includes(ev?.type) ? '<span class="tag vid">▶ 영상</span>' : ev ? '<span class="tag">대화</span>' : ''; };
  const text = x => { const d = docOf(docs, x), c = d?.title.slice(0, 28); return (d && !x.text.includes(`'${d.title}'`) ? x.text.replace(`'${c}'`, `'${d.title}'`) : x.text).replace(/\.\.$/, '.'); }; // 제목이 잘린 옛 줄은 온전한 제목으로 보인다
  const row = x => `<li data-i="${L.indexOf(x)}" style="cursor:pointer"><span class="tm num">${kstTime(x.t)}</span><i class="dot" style="background:${CAT[x.cat] || '#888'}"></i>
          <div><b class="small">${esc(x.cat)}</b> ${mark(x)}${x.kind === '수시' ? ' <span class="tag red">수시 소집</span>' : x.kind === '정기' ? ' <span class="tag">정기</span>' : ''}${x.info ? ' <span class="tag gold">정보 교류</span>' : ''}<br>${esc(text(x))}
          <div class="faces">${(x.who || []).slice(0, 4).map(i => `<button class="facebtn" data-staff="${i}">${face(S.get(i))}</button>`).join('')}</div></div></li>`;
  const won = D.awards && seen({ t: D.awards.date + 'T16:00' }) ? D.awards.winners : [], news = D.items || [], nTie = rel.length + won.length;
  el.innerHTML = `
    <div class="co-sets three" id="lt" role="tablist">${[['log', '기록', L.length], ['tie', '사람 사이', nTie], ['in', '들어온 소식', news.length]].map(([k, l, n], i) => `<button data-p="${k}" role="tab" class="${i ? '' : 'on'}" aria-selected="${!i}">${l} <small>${n}</small></button>`).join('')}</div>
    <div data-pane="log">
        <input class="search-in" id="lq" type="search" placeholder="이름, 직책, 내용으로 좁히기" aria-label="활동 일지에서 찾기">
        <div class="chips wrap" id="lf"><button data-g="" class="on">전체 ${L.length}</button>${SETS.map(([k, n]) => `<button data-g="${k}">${k} ${n}</button>`).join('')}${mine ? `<button data-g="★">★ 관심 직원 ${mine}</button>` : ''}</div><div class="chips wrap sub" id="lc"></div>
        <div id="feed"></div>
        ${pending(D.log.length - L.length, live)}
    </div>
    <div data-pane="tie" hidden>
        ${won.length ? `<div class="panel gilt co-card"><div class="eyebrow">이달의 포상</div>${won.map(w => `<p><b class="medal m-${w.medal}">${w.medal}</b> ${w.left ? `<b>${esc(w.left)}</b>` : `<button class="facebtn" data-staff="${w.id}">${face(S.get(w.id))}<span>${t2(S.get(w.id))}</span></button>`}<br><span class="small faint">${esc(w.reason)} · 파워 +${w.bonus}</span></p>`).join('')}</div>` : ''}
        ${TIES.filter(([, v]) => v.length).map(([k, v]) => `<section class="ties"><h3>${k} <span class="faint">${v.length}</span></h3>${v.slice(0, 5).map(tie).join('')}${v.length > 5 ? `<details class="more"><summary>${v.length - 5}쌍 더 보기</summary>${v.slice(5).map(tie).join('')}</details>` : ''}</section>`).join('') || (won.length ? '' : `<div class="empty"><b>크게 달라진 사이가 없습니다</b>${live ? '하루가 끝나면 그날의 변화를 정리합니다.' : ''}</div>`)}
        ${D.dissent ? `<div class="panel co-card"><div class="eyebrow">연구소 이견</div><p class="small">본부(평균 관점 ${D.dissent[0].toFixed(2)})와 연구소(${D.dissent[1].toFixed(2)})의 시장 관점 차이가 커져 조율 회의가 수시로 소집됐다.</p></div>` : ''}
    </div>
    <div data-pane="in" hidden><p class="small muted">그날 아침 회사가 실제로 모은 자료입니다. 오른쪽은 사내에서 이 소식을 들은 사람의 수입니다.</p>
        ${news.length ? `<ul class="in-l">${news.slice().sort((a, b) => b.reach - a.reach).map(it => `<li><span>${esc(it.text)}</span><b class="num">${it.reach}명</b></li>`).join('')}</ul>` : '<div class="empty"><b>큰 움직임이 없었습니다</b></div>'}</div>`;
  el.querySelectorAll('#lt button').forEach(b => b.onclick = () => { el.querySelectorAll('#lt button').forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-selected', x === b); }); el.querySelectorAll('[data-pane]').forEach(x => { x.hidden = x.dataset.pane !== b.dataset.p; }); });
  const st = { g: '', c: '', q: '' }, box = el.querySelector('#feed'), sub = el.querySelector('#lc');
  const draw = () => {
    const in1 = L.filter(x => !st.g || (st.g === '★' ? (x.who || []).some(i => fav.has(i)) : setOf(x) === st.g)), cs = st.g && st.g !== '★' ? [...new Set(in1.map(x => x.cat))] : [];
    sub.innerHTML = cs.length > 1 ? `<button data-c="" class="${st.c ? '' : 'on'}">모두</button>${cs.map(c => `<button data-c="${esc(c)}" class="${st.c === c ? 'on' : ''}"><i class="dot" style="background:${CAT[c] || '#888'}"></i>${esc(c)} ${in1.filter(x => x.cat === c).length}</button>`).join('')}` : '';
    const W = st.q.toLowerCase().split(/\s+/).filter(Boolean), M = in1.filter(x => (!st.c || x.cat === st.c) && W.every(w => `${x.text} ${(x.who || []).map(i => t2(S.get(i)) + ' ' + (S.get(i)?.name || '')).join(' ')}`.toLowerCase().includes(w)));
    const by = SLOT.map(([a, l, h], k) => [l, h, M.filter(x => tmin(x.t) >= a && tmin(x.t) < (SLOT[k + 1]?.[0] ?? 1440)).reverse()]).filter(x => x[2].length).reverse();
    box.innerHTML = by.map(([l, h], i) => `<details class="acc" ${i ? '' : 'open'}><summary><span><b>${l}</b> <span class="muted small">${h}</span></span><span class="tag">${by[i][2].length}건</span></summary><ol class="feed"></ol></details>`).join('') || '<div class="empty"><b>맞는 기록이 없습니다</b></div>';
    box.querySelectorAll('details').forEach((d, i) => { const ol = d.querySelector('ol'), R = by[i][2]; let n = 0;
      const more = () => { ol.querySelector('.more-l')?.remove(); ol.insertAdjacentHTML('beforeend', R.slice(n, n += 20).map(row).join('') + (n < R.length ? `<li class="more-l"><button class="btn">더 보기 (남은 ${R.length - n}건)</button></li>` : '')); const b = ol.querySelector('.more-l button'); if (b) b.onclick = more; };
      const fill = () => { if (d.open && !n) more(); }; d.addEventListener('toggle', fill); fill(); });
  };
  box.onclick = e => { if (e.target.closest('.facebtn')) return; const li = e.target.closest('li[data-i]'); if (li) { const x = L[+li.dataset.i]; replay(D, S, x, e.clientX, e.clientY, E, docOf(docs, x)); } }; // 누른 바로 그 줄
  el.querySelectorAll('#lf button').forEach(b => b.onclick = () => { st.g = b.dataset.g; st.c = ''; el.querySelectorAll('#lf button').forEach(x => x.classList.toggle('on', x === b)); draw(); });
  sub.onclick = e => { const b = e.target.closest('button'); if (b) { st.c = b.dataset.c; draw(); } };
  el.querySelector('#lq').oninput = e => { st.q = e.target.value.trim(); draw(); };
  draw();
}

async function msg(el, D, P, S, seen, live, days = []) {
  const inv = m => [m.from, m.to, ...(m.ch.startsWith('dm:') ? m.ch.slice(3).split('|') : [])];
  const all = [];
  for (const d of days) { const X = d === D.date ? D : await api(`society/${d}.json`).catch(() => null); if (X) all.push(...X.messenger.filter(m => X !== D || seen(m))); }
  const people = [...new Set(all.flatMap(inv))].filter(i => i && S.get(i)).sort((x, y) => S.get(x).title.localeCompare(S.get(y).title, 'ko'));
  el.innerHTML = `<details class="acc ms-who"><summary><b>메신저 검색</b><span class="small muted" id="whol">전체</span></summary><div class="who-b"><input class="search-in" id="whoq" type="search" placeholder="이름이나 직책으로 찾기" aria-label="사람 찾기">
    <ul class="who-l"><li><button data-w="">전체</button></li>${people.map(i => `<li><button data-w="${i}">${esc(S.get(i).title)} <span class="faint small">${esc(S.get(i).name)}</span></button></li>`).join('')}</ul></div></details><div id="ms"></div>`;
  const show = id => { MSGR.set(location.hash + '#who', id); messenger(el.querySelector('#ms'), id ? roomsOf(all, id) : D.messenger.filter(seen), S, id || null); }; // 사람을 고르면 최근 7일
  const box = el.querySelector('.ms-who');
  box.querySelectorAll('[data-w]').forEach(b => b.onclick = () => { box.querySelector('#whol').textContent = b.dataset.w ? S.get(b.dataset.w).title : '전체'; box.open = false; show(b.dataset.w); });
  box.querySelector('#whoq').oninput = e => { const q = e.target.value.trim().toLowerCase(); box.querySelectorAll('.who-l li').forEach(li => li.hidden = !!q && !li.textContent.toLowerCase().includes(q)); };
  const was = BACK.on && MSGR.get(location.hash + '#who'); if (was && S.get(was)) box.querySelector('#whol').textContent = S.get(was).title; // 되돌아왔을 때는 보던 사람의 메신저 그대로
  show(was || '');
}

function board(el, D, P, S, seen, live) {
  const B = D.board.filter(seen);
  const tone = { 불만: 'red', 고충: 'red', '지원 요청': 'gold', 칭찬: 'green', 제안: 'gold', 질문: '', 잡담: '' };
  el.innerHTML = `
    <div class="posts">${B.slice().reverse().map(p => `<article class="panel post"><div><span class="tag ${tone[p.cat] || ''}">${esc(p.cat)}</span> <span class="small faint num">${kstTime(p.t)} · 익명</span></div>
      <h3>${esc(p.title)}</h3><p>${esc(p.body)}</p>${cms(timed(p), S)}<div data-react="b${esc(p.t + p.title)}" data-likes="${warm(p)}" data-comments="${nCm(timed(p))}"></div></article>`).join('') || '<div class="empty"><b>아직 올라온 글이 없습니다</b></div>'}</div>${pending(D.board.length - B.length, live)}`;
  reactions(el);
}

// 공지·브리핑: 길게 늘어놓지 않고 갈래마다 단추로 나눈다. 글은 제목만 보이고 누르면 펼쳐진다
const GROUP = [['brief', '시사 브리핑', null], ['hire', '채용', n => /채용|후임/.test(n.title)], ['hr', '인사', n => ['인사', 'HR'].includes(n.cat)], ['event', '행사·포상', n => ['행사', '포상', '신년사'].includes(n.cat)],
  ['food', '식당', n => n.cat === '식당'], ['edu', '교육', n => n.cat === '교육'], ['rule', '규정', n => n.cat === '규정'], ['etc', '그 밖', n => n.cat !== '브리핑']];
// 댓글이 달린 시각: 글이 올라온 뒤로 조금씩 달리고, 답글은 그 댓글 뒤에 달린다. 아직 오지 않은 시각의 것은 보이지 않는다
const seed = s => { let h = 7; for (const c of s) h = (h * 31 + c.charCodeAt(0)) >>> 0; return h; };
const timed = p => { const now = Date.now(), key = p.t + p.title, as = o => typeof o === 'string' ? { text: o } : { ...o }; let t = Date.parse(p.t);
  return (p.comments || []).map((c, i) => { c = as(c); const h = seed(key + c.text + i); t += (i ? 2 + h % 47 : 3 + h % 26) * 6e4 + h % 60 * 1e3; c.at = t; let u = t; c.re = (c.re || []).map((r, k) => { r = as(r); const g = seed(c.text + r.text + k); u += (1 + g % 17) * 6e4; r.at = u; return r; }).filter(r => r.at <= now); return c; }).filter(c => c.at <= now); };
const warm = p => { const m = (Date.now() - Date.parse(p.t)) / 6e4; return p.likes == null ? null : Math.round(p.likes * Math.min(1, Math.max(0, m) / 180) ** .6); }; // 공감도 글이 올라온 뒤 세 시간에 걸쳐 모인다
const ago = at => { const m = Math.floor((Date.now() - at) / 6e4); return m < 1 ? '방금' : m < 60 ? `${m}분 전` : kstTime(new Date(at + 324e5).toISOString().slice(0, 16) + '+09:00'); };
const cms = (L, S) => L.length ? `<ul class="cm">${L.map(o => { const nm = x => x.by ? `<b>${esc(t2(S.get(x.by)) || '')}</b>` : '익명 ·', tm = x => `<time>${ago(x.at)}</time>`;
  return `<li>${nm(o)} ${esc(o.text)} ${tm(o)}${o.re.length ? `<ul class="re">${o.re.map(q => `<li>${nm(q)} ${esc(q.text)} ${tm(q)}</li>`).join('')}</ul>` : ''}</li>`; }).join('')}</ul>` : '';
const nCm = L => L.reduce((n, c) => n + 1 + c.re.length, 0);

let FOUND = null; addEventListener('hashchange', () => { FOUND = null; }); // 찾기에서 고른 공지로 이미 갔는가 (새 자료로 다시 그릴 때 또 끌고 가지 않는다)
// 공지 게시판: 모든 날의 공지를 제목만 열 개씩 보인다. 필독은 어느 쪽에서든 맨 위에 고정하고, 누르면 그 자리에서 펼쳐진다
// 새 화면이 자료보다 몇 분 먼저 나갈 때가 있다. 목록 파일이 아직 없으면 날마다의 기록에서 모은다
const noticeList = () => api('notices.json').catch(async () => { const D = await Promise.all((await api('society/index.json')).map(d => api(`society/${d}.json`).then(x => [d, x]).catch(() => null)));
  return D.filter(Boolean).flatMap(([d, x]) => [...(x.notices || []), ...(x.briefing ? [{ t: `${d}T06:40+09:00`, title: x.briefing.title, cat: '브리핑', body: '', brief: true }] : [])]).sort((a, b) => b.t.localeCompare(a.t)); });
const PER = 10, plain = n => n.title.replace(/^\[[^\]]+\]\s*/, '');
async function news(el, D, P, S) {
  const goal = hashArg('n'), key = location.hash + '#news', st = { g: 'all', p: 0, ...(BACK.on ? MSGR.get(key) : {}) }, day = n => n.t.slice(0, 10), now = Date.now(), nk = n => n.t + n.title;
  const kind = n => n.brief ? 'brief' : GROUP.find(g => g[2]?.(n))?.[0] || 'etc', lab = k => GROUP.find(g => g[0] === k)?.[1] || '그 밖', same = {};
  // 같은 시각에 쏟아진 한 사람짜리 채용은 한 줄로, 아침의 채용 결정과 면접 뒤의 결과는 나중 것 하나로
  const one1 = /팀 직원 1명 채용$/, all = (await noticeList()).filter(n => Date.parse(n.t) <= now).filter(n => { if (!one1.test(n.title)) return true; const g = (same[n.t] ||= { ...n, keys: [], names: [] }); g.keys.push(nk(n)); g.names.push(plain(n).replace(' 팀 직원 1명 채용', '')); return g.names.length === 1; })
    .map(n => one1.test(n.title) && same[n.t].names.length > 3 ? { ...same[n.t], title: `[인사] 종목팀 ${same[n.t].names.length}곳 직원 ${same[n.t].names.length}명 채용`, body: same[n.t].names.join(', ') + ' 팀에 차트 분석 담당 애널리스트를 한 명씩 뽑았다.' } : n);
  const once = new Map(), list = []; for (const n of all) { const id = kind(n) === 'hire' ? day(n) + (/^종목팀/.test(plain(n)) ? '종목팀' : plain(n).replace(/^(\d+F|F|PH|B1|A\d)\s+/, '')) : nk(n), old = once.get(id); if (old) old.keys = [...(old.keys || [nk(old)]), ...(n.keys || [nk(n)])]; else { once.set(id, n); list.push(n); } }
  const today = todayKst(), pins = list.filter(n => n.pin && n.pin >= today), of = g => list.filter(n => !pins.includes(n) && (g === 'all' || kind(n) === g)), G = [['all', '전체'], ...GROUP.map(g => [g[0], g[1]])].filter(([g]) => of(g).length);
  if (goal && FOUND !== goal) { const k = of('all').findIndex(n => (n.keys || [nk(n)]).includes(goal)); st.g = 'all'; st.p = Math.max(0, Math.floor(k / PER)); }
  el.innerHTML = `<div class="chips wrap" id="ng">${G.map(([g, l]) => `<button data-g="${g}">${l} ${of(g).length}</button>`).join('')}</div><div id="news" class="nb"></div><div class="pg" id="pg"></div>`;
  const box = el.querySelector('#news'), pg = el.querySelector('#pg');
  const row = n => `<details class="acc news-i" data-n="${esc((n.keys || [nk(n)]).join('\n'))}"><summary>${pins.includes(n) ? '<i class="tag red">필독</i>' : `<i class="tag k-${kind(n)}">${lab(kind(n))}</i>`}<b>${esc(plain(n))}</b><span class="num small faint">${day(n) === today ? kstTime(n.t).slice(-5) : `${+n.t.slice(5, 7)}.${+n.t.slice(8, 10)}`}</span></summary><div class="news-b"></div></details>`;
  const fill = async (d, n) => { // 펼칠 때 내용을 채운다
    const b = d.querySelector('.news-b'); if (b.dataset.on) return; b.dataset.on = 1;
    if (n.brief) { const X = await api(`society/${day(n)}.json`).catch(() => ({})); return brief(b, X); }
    b.innerHTML = `<p>${esc(n.body)}</p>${n.by ? `<p class="small muted">작성 ${esc(n.by)}</p>` : ''}${n.table ? `<div class="scroll-x"><table class="t ntb"><tr>${n.table.head.map(x => `<th>${esc(x)}</th>`).join('')}</tr>${n.table.rows.map((r, k, L) => `<tr>${r.map((x, c) => `<td>${c === 0 && k && L[k - 1][0] === x ? '' : esc(x)}</td>`).join('')}</tr>`).join('')}</table></div>` : ''}<div class="vids"></div>${n.ref ? `<a class="small" style="color:var(--acc)" href="${esc(n.ref)}">자세히 →</a>` : ''}
      ${n.rec?.length ? `<div class="recs"><b class="recs-h">면접 녹화</b>${n.rec.map(x => `<div data-iv="${esc(x)}"></div>`).join('')}</div>` : ''}${cms(timed(n), S)}<div data-react="n${esc(nk(n))}" ${n.likes != null ? `data-likes="${warm(n)}" data-comments="${nCm(timed(n))}"` : ''}></div>`;
    reactions(b);
    b.querySelectorAll('[data-iv]').forEach(async v => { // 면접 녹화: 이용자가 보는 것이다. 단추를 누르면 팝업으로 재생한다
      const x = await api(`interviews/${v.dataset.iv}.json`).catch(() => null); if (!x) return v.remove();
      const won = (x.rounds[1]?.with || []).length - 1, all = +(n.title.match(/직원 (\d+)명/)?.[1] || 0); v.innerHTML = `<b>${esc(x.where)}${won > 0 && all > won ? `<small class="iv-n">합격 ${all}명 가운데 ${won}명이 나온 한 조의 녹화입니다. 나머지 ${all - won}명은 다른 조에서 봤습니다.</small>` : ''}</b><span>${x.rounds.map((_, i) => `<button class="btn sm" data-r="${i}">▶ ${i ? '임원 면접' : '2차 면접'}</button>`).join('')}</span>`;
      const SS = new Map([...S, ...x.cast.map(c => [c.id, c])]);
      v.querySelectorAll('[data-r]').forEach(k => k.onclick = async () => { const r = x.rounds[+k.dataset.r]; playMeeting(r, SS, { title: r.title, minutes: r.minutes, room: await roomName(r.target), kind: '면접 녹화', head: '면접 기록', cand: new Set(x.cast.map(c => c.id)) }); });
    });
    if (!['event', 'edu'].includes(kind(n))) return; // 행사와 교육은 그날의 영상을 단다
    const E = ((await api(`events/${day(n)}.json`).catch(() => ({}))).demo || []).filter(e => Date.parse(e.t) <= now && e.dlg?.length && (kind(n) === 'event' ? e.type === 'ceremony' : e.type === 'meeting' && /사내 교육|보수교육/.test(e.title || '')));
    const w = ['우수 직원', '시상', '환영', '시무', '신년'].find(x => n.title.includes(x)), V = E.filter(e => w ? (e.title || '').includes(w) : n.title.includes((e.title || '').replace(/^[^:]*:\s*/, '')));
    b.querySelector('.vids').innerHTML = V.map((e, i) => `<button class="btn sm" data-v="${i}">▶ ${esc(e.title)}</button>`).join(' ');
    b.querySelectorAll('[data-v]').forEach(x => x.onclick = () => { const e = V[+x.dataset.v]; e.type === 'ceremony' ? playCeremony(e, S) : watch(e, S, null); });
  };
  const draw = () => {
    MSGR.set(key, { g: st.g, p: st.p }); const L = of(st.g), n = Math.max(1, Math.ceil(L.length / PER)); st.p = Math.min(st.p, n - 1); const page = [...pins, ...L.slice(st.p * PER, st.p * PER + PER)];
    el.querySelectorAll('[data-g]').forEach(b => b.classList.toggle('on', b.dataset.g === st.g));
    box.innerHTML = page.map(row).join('');
    box.querySelectorAll('.news-i').forEach((d, i) => d.addEventListener('toggle', () => { if (d.open) fill(d, page[i]); }));
    const a = Math.max(0, Math.min(st.p - 2, n - 5)), P = Array.from({ length: Math.min(5, n) }, (_, i) => a + i); // 쪽 번호는 다섯 개씩
    pg.innerHTML = n > 1 ? `<button data-p="${st.p - 1}" ${st.p ? '' : 'disabled'} aria-label="앞 쪽">‹</button>${P.map(p => `<button data-p="${p}" class="${p === st.p ? 'on' : ''}" ${p === st.p ? 'aria-current="page"' : ''}>${p + 1}</button>`).join('')}<button data-p="${st.p + 1}" ${st.p < n - 1 ? '' : 'disabled'} aria-label="다음 쪽">›</button><span class="small faint">${st.p + 1} / ${n}쪽 · ${L.length}건</span>` : '';
    pg.querySelectorAll('[data-p]').forEach(b => b.onclick = () => { st.p = +b.dataset.p; draw(); el.querySelector('#ng').scrollIntoView({ block: 'nearest' }); });
  };
  el.querySelectorAll('[data-g]').forEach(b => b.onclick = () => { st.g = b.dataset.g; st.p = 0; draw(); });
  draw();
  const hit = goal && [...box.querySelectorAll('[data-n]')].find(x => x.dataset.n.split('\n').includes(goal)); if (hit) { hit.open = true; if (FOUND !== goal) { FOUND = goal; reveal(hit); } }
}

// 시사 브리핑: 한 덩어리로 늘어놓지 않고 종목·거시·인물·개념으로 나눈다
function brief(el, D) {
  const b = D.briefing; if (!b) { el.innerHTML = '<div class="empty">이날 브리핑 없음</div>'; return; }
  const k = l => /관련 보도/.test(l) ? '인물' : /종목/.test(l) ? '종목' : '거시', G = [['종목', []], ['거시', []], ['인물', []]]; b.lines.forEach(l => G.find(g => g[0] === k(l))[1].push(l));
  const P = [...G.filter(g => g[1].length).map(([n, L]) => [n === '종목' ? '종목의 움직임' : n === '거시' ? '거시 지표' : '주요 인물 보도', n === '인물'
    ? `<ul class="who-l">${L.map(l => { const m = l.match(/^(.+?) 관련 보도[는은] (\d+)건.*주제는 (.+?)(이었|였)다/); return m ? `<li><b>${esc(m[1])}</b><span>${esc(m[3])}</span><em class="num">${m[2]}건</em></li>` : `<li>${esc(l)}</li>`; }).join('')}</ul>` : L.map(l => `<p>${esc(l)}</p>`).join('')]),
    [`오늘의 개념: ${esc(b.concept.name)}`, `<p>${esc(b.concept.text)}</p>`]];
  el.innerHTML = `<h2 class="sec" style="margin:4px 0 12px">${esc(b.title)}</h2>${P.map(([h, x], i) => `<details class="acc news-i" ${i ? '' : 'open'}><summary><b>${h}</b></summary><div class="news-b">${x}</div></details>`).join('')}<p class="small faint">${esc(b.note)} <span class="tag green">실제 자료</span></p>`;
}

// 결재 기록: 지금 결재선에 있는 문서와, 그날 결재가 끝난 리포트가 어떤 의견과 수정을 거쳤는지
const KIND = { daily: '통합 리포트', research: '연구소', trends: '유가·거시·발언', quant: '퀀트 일보', notes: '종목 노트' };
async function sign(el, D, P, S) {
  const [flow, idx, uni] = await Promise.all([api('reports/flow.json').catch(() => []), api('reports/index.json').catch(() => []), api('universe.json')]);
  const run = flow.filter(f => f.date === D.date || f.away && D.date === todayKst()), done = idx.filter(r => r.date === D.date && r.approval.some(a => a.talk || a.changes));
  const goal = hashArg('doc'); // 쪽지의 첨부에서 온 문서
  const seq = ['기안', '검토', '수정', '협조', '결재'], one = (d, open) => { const ch = (d.steps || d.approval).reduce((n, a) => n + (a.changes?.length || 0), 0);
    return `<details class="acc" data-doc="${esc(d.id)}" ${open && !goal ? 'open' : ''}><summary><span><b>${esc(d.title)}</b><br><span class="muted small">${esc(d.kind_name)} · 기안 ${esc(t2(S.get(d.author)))}${d.stage && d.plan?.['발행'] ? ` · ${esc(d.edition || '')} ${kstTime(d.plan['발행'])} 발행 예정` : ''}</span></span><span class="tag ${d.stage && d.stage !== '발행' ? 'gold' : 'green'}">${d.stage === '발행' ? '결재 완료' : d.stage ? `${esc(d.stage)} ${d.away ? '대기' : '차례'}` : `발행 · 고친 곳 ${ch}`}</span></summary>${(s => s ? `<div style="padding:0 16px">${s}</div>` : '')(seals(d, S))}${(d.steps || d.approval).some(a => a.talk?.length) ? `<p style="padding:14px 16px 0;margin:0"><button class="btn on" data-rep="${esc(d.id)}">▶ 보고 녹화 보기</button></p>` : ''}${signLog(d, S)}</details>`; };
  el.innerHTML = `${run.length ? `<h2 class="sec">결재 진행 중 ${run.length}건</h2><div class="sl-sum">${seq.map(s => `<div><b>${run.filter(f => f.stage === s).length}</b><span>${s}</span></div>`).join('')}</div>${run.map((d, i) => one(d, !i)).join('')}` : ''}
    ${done.length ? `<h2 class="sec" style="margin-top:22px">결재가 끝난 리포트 ${done.length}건</h2>${done.length > 6 ? groupAcc(done, d => KIND[d.kind] || d.kind_name, d => one(d), Object.values(KIND), { [KIND.notes]: l => byDesk(l, uni, d => one(d)) }) : done.map((d, i) => one(d, !i && !run.length)).join('')}` : ''}
    ${run.length || done.length ? '' : '<div class="empty"><b>이날 결재 기록이 없습니다</b></div>'}`;
  if (goal) { const hit = [...run, ...done].find(d => d.id === goal || d.title.startsWith(goal)), box = hit && [...el.querySelectorAll('[data-doc]')].find(x => x.dataset.doc === hit.id);
    if (box) { box.open = true; if (FOUND !== goal) { FOUND = goal; reveal(box); } } else el.insertAdjacentHTML('afterbegin', '<p class="desk-now"><b>찾는 문서가 이날 결재 기록에 없습니다</b>반려되었거나 다른 날의 문서입니다. 위에서 날짜를 바꿔 보세요.</p>'); }
  el.querySelectorAll('[data-rep]').forEach(b => b.onclick = () => playReport([...run, ...done].find(d => d.id === b.dataset.rep), S));
}

const roomName = async id => { const f = await api('org/floors.json').catch(() => null); for (const x of f?.floors || []) for (const r of x.rooms) if (r.id === id) return `${x.id} ${r.name}`; return ''; };
const watch = async (ev, S, m) => playEvent(ev, S, { title: m?.title, minutes: m?.minutes || ev.minutes, room: await roomName(ev.target) });

async function minutes(el, D, P, S, seen, live) {
  const M = D.meetings.filter(seen), E = ((await api(`events/${D.date}.json`).catch(() => ({}))).demo || []).filter(e => e.type === 'meeting' && e.dlg?.length && seen(e) && (e.kind !== '면접' || e.rec)); // 녹화가 이어지지 않은 옛 면접은 지원자가 없어 목록에 두지 않는다
  const of = m => E.findIndex(e => e.title === m.title && e.actor === m.chair) , used = new Set(M.map(of));
  const rec = i => i < 0 ? '' : `<button class="btn on" data-rec="${i}">▶ 회의 녹화 보기</button>`;
  const rest = E.map((e, i) => [e, i]).filter(([, i]) => !used.has(i)).reverse();
  el.innerHTML = (M.length ? M.slice().reverse().map((m, i) => `<details class="acc mt-row" ${i ? '' : 'open'}><summary><span><b>${esc(m.title)}</b><br><span class="num small faint">${kstTime(m.t)} · ${m.dur}분</span></span><span class="tag ${m.kind === '수시' ? 'red' : ''}">${esc(m.kind)}</span></summary><div class="grp-b">${SIM}<p class="small">주재 <button class="facebtn" data-staff="${m.chair}">${face(S.get(m.chair))}<span>${t2(S.get(m.chair))}</span></button> · 참석 ${m.with.length}명</p>
    <p>${rec(of(m))}</p><ol class="minutes">${m.minutes.map(x => `<li>${esc(x)}</li>`).join('')}</ol>
    <div class="faces">${m.with.slice(0, 14).map(i => `<button class="facebtn" data-staff="${i}" title="${esc(S.get(i)?.title)}">${face(S.get(i))}</button>`).join('')}</div>
    <div data-react="m${esc(m.t + m.title)}"></div></div></details>`).join('') : '')
    + (rest.length ? `<h2 class="sec" style="margin-top:22px">팀·지사 회의 녹화</h2><div class="rec-l">${groupAcc(rest, ([e]) => e.kind === '면접' ? '면접' : /교육/.test(e.title || '') ? '교육' : S.get(e.actor)?.branch ? '해외 지사 회의' : S.get(e.actor)?.dept === '연구소' ? '연구소 회의' : '본사 회의', ([e, i]) => `<button data-rec="${i}"><i>▶</i><span><b>${esc(e.title || '회의')}</b><small>${kstTime(e.t)} · 주재 ${esc(t2(S.get(e.actor)))} · ${(e.with || []).length}명</small></span></button>`, ['본사 회의', '연구소 회의', '해외 지사 회의'])}</div>` : '')
    + (M.length || rest.length ? pending(D.meetings.length - M.length, live) : '<div class="empty"><b>열린 회의가 없습니다</b></div>');
  el.querySelectorAll('[data-rec]').forEach(b => b.onclick = () => { const e = E[+b.dataset.rec]; watch(e, S, M.find(m => m.title === e.title && m.chair === e.actor)); });
  reactions(el);
}

// 업무 산출물: 보고 때 들고 간 판단과 상사의 검사 결과, 회의에서 맡은 일
async function work(el, D, P, S) {
  const Wk = await api(`work/${D.date}.json`).catch(() => ({ products: [], orders: [] }));
  const who = i => S.get(i) ? `<button class="facebtn" data-staff="${i}">${face(S.get(i))}<span>${esc(t2(S.get(i)))}</span></button>` : '';
  const ps = Wk.products.slice().reverse(), od = Wk.orders.slice().reverse(), goal = hashArg('doc');
  const row = p => `<details class="wp" data-doc="${esc(p.subj || p.claim)}"><summary><span class="tag ${p.ok ? 'green' : 'red'}">${p.ok ? '통과' : '보완'}</span><span class="num faint small">${esc(p.t)}</span><b>${esc(p.subj || p.claim)}</b><em>${esc(t2(S.get(p.by)))}</em></summary>
        <div class="wp-b"><p>${who(p.by)} <span class="faint">→</span> ${who(p.to)}</p><h3>${esc(p.claim)}</h3><p>${esc(p.why)}</p><p class="small muted">생각을 바꿀 조건: ${esc(p.flip)}</p><p class="small"><b>${esc(t2(S.get(p.to)))}</b> ${esc(p.word)}</p>${p.order ? `<p class="small"><span class="tag gold">맡은 일</span> ${esc(p.order)}</p>` : ''}</div></details>`;
  el.innerHTML = `${od.length ? `<details class="acc" ${od.length < 6 ? 'open' : ''}><summary><b>회의에서 맡은 일</b><span class="tag">${od.length}건 · 마침 ${od.filter(o => o.state === '완료').length}</span></summary><div class="scroll-x"><table class="t"><tr><th>맡은 사람</th><th>할 일</th><th>정한 회의</th><th>상태</th></tr>
    ${od.map(o => `<tr><td>${who(o.who)}</td><td>${esc(o.do)}${o.result ? `<div class="small muted">${esc(o.result)}</div>` : ''}</td><td class="small">${esc(o.from)}<br><span class="faint num">${kstTime(o.at)}</span></td><td><span class="tag ${o.state === '완료' ? 'green' : 'gold'}">${esc(o.state)}</span></td></tr>`).join('')}</table></div></details>` : ''}
    <h2 class="sec" style="margin-top:22px">보고한 산출물 ${ps.length}건 <span class="small muted">통과 ${ps.filter(p => p.ok).length} · 보완 ${ps.filter(p => !p.ok).length}</span></h2>
    ${ps.length ? [...ps.reduce((m, p) => { const k = S.get(p.by)?.dept || '기타'; (m.get(k) || m.set(k, []).get(k)).push(p); return m; }, new Map())].sort((x, y) => y[1].length - x[1].length).map(([dept, l]) => `<details class="acc"><summary><span><b>${esc(dept)}</b></span><span class="tag">${l.length}건${l.some(p => !p.ok) ? ` · 보완 ${l.filter(p => !p.ok).length}` : ''}</span></summary>
      ${l.slice(0, 8).map(row).join('')}${l.length > 8 ? `<details class="wp-more"><summary>나머지 ${l.length - 8}건</summary>${l.slice(8).map(row).join('')}<button class="wp-less">접기</button></details>` : ''}</details>`).join('') : '<div class="empty"><b>아직 보고된 산출물이 없습니다</b></div>'}`;
  el.querySelectorAll('.wp-less').forEach(b => b.onclick = () => { const d = b.closest('.wp-more'); d.open = false; d.scrollIntoView({ block: 'center' }); });
  const hit = goal && [...el.querySelectorAll('[data-doc]')].find(x => x.dataset.doc.startsWith(goal)); if (hit) { hit.open = true; if (FOUND !== goal) { FOUND = goal; reveal(hit); } }
}

function people(el, D, P, S) {
  const ids = Object.keys(P.people);
  const top = k => ids.slice().sort((a, b) => P.people[b][k] - P.people[a][k]).slice(0, 8);
  const who = i => `<button class="facebtn" data-staff="${i}">${face(S.get(i))}<span>${t2(S.get(i))}</span></button>`;
  const thru = P.through ? `${+P.through.slice(5, 7)}.${+P.through.slice(8)}` : '', rank = (ttl, col, k, f, per) => `<div class="panel co-card"><div class="eyebrow">${ttl}</div><p class="small faint" style="margin:2px 0 6px">${per}</p><table class="t rk"><thead><tr><th>순위</th><th>직원</th><th class="n">${col}</th></tr></thead><tbody>${top(k).map((i, n) => `<tr><td class="num">${n + 1}</td><td>${who(i)}</td><td class="n">${f(P.people[i][k])}</td></tr>`).join('')}</tbody></table></div>`;
  el.innerHTML = `<div class="co-grid"><div>
    <div class="eyebrow" style="margin-bottom:2px">월간 포상 이력</div><p class="small faint" style="margin:0 0 8px">받은 이유의 횟수는 그 달 1일부터 시상일까지 센 것</p>
    ${(P.awards = P.awards.length ? P.awards : D.awards ? [D.awards] : []).length ? `<div class="panel co-card scroll-x"><table class="t rk"><thead><tr><th>달</th><th>상</th><th>직원</th><th>받은 이유</th><th class="n">파워 가점</th></tr></thead><tbody>${P.awards.slice().reverse().flatMap(a => a.winners.map((w, n) => `<tr><td class="num">${n ? '' : esc(a.month)}</td><td><b class="medal m-${w.medal}">${w.medal}</b></td><td>${w.left ? esc(w.left) : who(w.id)}</td><td>${esc(w.reason)}</td><td class="n">+${w.bonus}점</td></tr>`)).join('')}</tbody></table></div>` : '<div class="empty">아직 포상이 없습니다. 매달 마지막 영업일에 시상합니다.</div>'}
    </div>
    <aside>${rank('평판 상위', '평판 (100점 만점)', 'rep', v => v.toFixed(0) + '점', `${thru} 저녁 기준 · 결재와 칭찬, 포상이 쌓인 값`)}
      ${rank('사내 정보통', '소식 전달 횟수', 'shared', v => v + '회', `집계 기간 12.14~${thru} · 회의와 대화에서 소식을 전한 횟수`)}
      ${rank('요즘 지친 사람', '스트레스 (100점 만점)', 'stress', v => Math.round(v * 100) + '점', `${thru} 저녁 기준`)}</aside></div>`;
}

// ---------- 해외 지사 지구본 ----------
let GEO = null;
async function geo() {
  if (!GEO) GEO = Promise.all([import('https://cdn.jsdelivr.net/npm/d3@7.9.0/+esm'), import('https://cdn.jsdelivr.net/npm/topojson-client@3.1.0/+esm'),
    fetch('https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/countries-110m.json').then(r => r.json())])
    .then(([d3, topo, w]) => ({ d3, land: topo.feature(w, w.objects.countries) })).catch(e => { GEO = null; throw e; });
  return GEO;
}

export async function viewWorld(main, q) {
  let floors, roster;
  try { [floors, roster] = await Promise.all([api('org/floors.json'), api('org/roster.json')]); } catch (e) { return loadErr(main, e.message); }
  const B = floors.floors.filter(f => f.branch);
  const staffOf = fid => roster.staff.filter(s => s.branch === fid);
  const lt = off => { const n = nowKst(); const m = ((n.getHours() * 60 + n.getMinutes() + off * 60) % 1440 + 1440) % 1440; const D2 = new Date(+n + off * 60000); return [`${D2.getMonth() + 1}.${D2.getDate()} ${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`, m >= 520 && m < 1100]; };
  const sel = q.get('c') && (B.find(f => f.id === q.get('c')) || B.find(f => f.branch.iso === q.get('c'))); // 지사 id 우선, 나라 번호도 받는다
  main.innerHTML = `<a class="back-tl" href="${sel ? '#/world' : '#/'}" aria-label="${sel ? '지구본으로 돌아가기' : '빌딩으로 돌아가기'}">BACK</a><div class="eyebrow">해외 · 해외 지사 ${B.length}곳</div>
    <h1 class="title">${sel ? `${esc(sel.branch.country)} · AURUM ${esc(sel.branch.city)} 지사` : '해외 지사'}</h1>

    
    <div class="world-wrap"><div class="globe-stage" id="gs"><p class="muted small" style="padding:20px">지도를 불러오는 중</p></div>
      <aside class="panel"><div class="eyebrow">지사 목록 · 현지 시각</div><ul class="br-list">${B.map(f => { const [t, on] = lt(f.branch.off); return `<li><a href="#/world?c=${f.id}" class="${sel === f ? 'on' : ''}"><b>${esc(f.branch.city)}</b> <span class="small faint">${esc(f.branch.country)}</span><span class="num small">${t} ${on ? '<span class="tag green">근무 중</span>' : '<span class="tag">업무 외</span>'}</span></a>
        <a class="small" style="color:var(--acc)" href="#/floor/${f.id}">지사 들어가기 →</a> <span class="small faint">${staffOf(f.id).length}명</span></li>`; }).join('')}</ul>
        ${sel ? `<div class="eyebrow" style="margin-top:16px">${esc(sel.branch.city)} 지사 직원</div><p>${staffOf(sel.id).map(s => `<button class="facebtn" data-staff="${s.id}">${face(s)}<span>${esc(s.title)}</span></button>`).join('<br>')}</p>` : ''}</aside></div>`;
  const el = main.querySelector('#gs');
  let G;
  try { G = await geo(); } catch { el.innerHTML = '<div class="empty"><b>지도 자료를 불러오지 못했습니다</b>오른쪽 목록에서 지사로 바로 들어갈 수 있습니다.</div>'; return; }
  const { d3, land } = G, W = 640, H = sel ? 560 : 600;
  const svg = d3.select(el).html('').append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('role', 'img').attr('aria-label', sel ? `${sel.branch.country} 지도` : '해외 지사 지구본');
  if (sel) { // 나라 지도와 그 경제 중심지의 AURUM 지사 빌딩
    const ft = land.features.find(f => String(f.id).padStart(3, '0') === sel.branch.iso);
    const pr = d3.geoMercator();
    if (ft && sel.branch.iso !== '702') pr.fitExtent([[40, 40], [W - 40, H - 40]], ft); else pr.center([sel.branch.lon, sel.branch.lat]).scale(9000).translate([W / 2, H / 2]);
    const path = d3.geoPath(pr);
    svg.append('rect').attr('width', W).attr('height', H).attr('fill', '#0f2234');
    svg.append('g').selectAll('path').data(land.features).join('path').attr('d', path).attr('fill', d => d === ft ? '#3e6b4a' : '#22313d').attr('stroke', '#0f2234').attr('stroke-width', .6);
    const [x, y] = pr([sel.branch.lon, sel.branch.lat]);
    const g = svg.append('a').attr('href', `#/floor/${sel.id}`).attr('aria-label', `${sel.branch.city} 지사 들어가기`).append('g').attr('class', 'bldg').attr('transform', `translate(${x},${y})`);
    const lh = (new Date().getUTCHours() + 9 + sel.branch.off + 48) % 24;
    g.html(`${tower(sel.id, lh < 6 || lh >= 19)}
      <text y="22" text-anchor="middle" font-family="Pretendard Variable, sans-serif" font-size="13" fill="#fff">${esc(sel.branch.city)} 지사 · 누르면 들어갑니다</text>`);
    svg.style('cursor', 'pointer').on('click', () => { location.hash = `#/floor/${sel.id}`; }); // 지도 어디를 눌러도 그 지사로 들어간다
    return;
  }
  globe(el, svg, d3, land, B, W, H);
}
