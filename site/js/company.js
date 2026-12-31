import { tower } from './local.js';
// 사내 화면: 활동 일지, 메신저, 익명 게시판, 공지·교육, 시사 브리핑, 회의록, 포상·평판. 그리고 해외 지사 지구본.
// 사람 사이의 일은 사내 시뮬레이션(규칙 기반 에이전트)이고, 시장 수치만 실제 수집 자료다.
import { api, esc, face, staff, kstTime, todayKst, nowKst, loadErr, popover } from './util.js';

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
  const tab = q.get('tab') || 'log';
  const D = await api(`society/${day}.json`);
  const live = day === today, cut = live ? nowMin() : 1440, seen = x => tmin(x.t) <= cut;
  const TABS = [['log', '활동 일지'], ['msg', '사내 메신저'], ['board', '익명 게시판'], ['notice', '공지·브리핑'], ['minutes', '회의록'], ['people', '포상·평판']];
  main.innerHTML = `
    <div class="eyebrow">사내망 · ${esc(day)}${live ? ' · 실시간' : ''}</div>
    <h1 class="title">사내</h1>
    
    <div class="co-bar"><div class="tabs" role="tablist">${TABS.map(([k, l]) => `<button data-t="${k}" class="${k === tab || (k === 'notice' && tab === 'brief') ? 'on' : ''}">${l}</button>`).join('')}</div>
      <select id="co-day" aria-label="날짜">${days.slice().reverse().map(d => `<option ${d === day ? 'selected' : ''}>${d}</option>`).join('')}</select></div>
    <div id="co-body"></div>`;
  const go = (t, d = day) => location.hash = `#/company?tab=${t}&d=${d}`;
  main.querySelectorAll('[data-t]').forEach(b => b.onclick = () => go(b.dataset.t));
  main.querySelector('#co-day').onchange = e => go(tab, e.target.value);
  const body = main.querySelector('#co-body');
  const both = (el, ...a) => { el.innerHTML = '<div></div><hr class="rule"><div></div>'; brief(el.children[0], ...a); notice(el.children[2], ...a); }; // 정보공유팀이 내는 시사 브리핑과 공지·교육을 한 탭에
  const R = { log, msg, board, notice: both, brief: both, minutes, people }[tab] || log;
  R(body, D, P, S, seen, live, days.filter(d => d <= day).slice(-7));
}

// 활동 로그 한 줄을 누르면 그 일의 실제 대화를 팝업에서 한 줄씩 다시 재생한다
const GATHER = ['coffee', 'lunch', 'dinner'];
async function replay(D, S, x, cx, cy) {
  const E = (await api(`events/${D.date}.json`).catch(() => ({ demo: [] }))).demo || [];
  const ev = E.find(e => e.t === x.t && e.dlg && (x.who || []).includes(e.actor)) || E.find(e => e.t === x.t && e.dlg);
  if (!ev) return popover(`<b>${esc(x.cat)}</b><p>${esc(x.text)}</p><p class="small muted">이 일은 대화 기록 없이 진행됐습니다.</p>`, cx, cy);
  const W = ev.with || ev.with_ || [];
  const who = k => GATHER.includes(ev.type) ? [ev.actor, ...W][+k] : k === 'A' ? ev.actor : k === 'B' ? ev.target : W[+k];
  popover(`<div class="eyebrow">${esc(x.cat)} · ${kstTime(x.t)}</div>
    <div class="faces" style="margin:6px 0">${[ev.actor, ...(GATHER.includes(ev.type) ? W : [ev.target, ...W])].filter(i => S.get(i)).slice(0, 6).map(i => `<button class="facebtn" data-staff="${i}">${face(S.get(i))}<span class="small">${esc(t2(S.get(i)))}</span></button>`).join('')}</div>
    <ul class="dlg" id="rp"></ul><button class="btn ghost" id="rp-again" style="margin-top:8px">▶ 다시 보기</button>`, cx, cy);
  let k = 0, timer = null;
  const play = () => { clearInterval(timer); k = 0; const ul = document.getElementById('rp'); if (!ul) return; ul.innerHTML = '';
    timer = setInterval(() => { const ul = document.getElementById('rp'); if (!ul || k >= ev.dlg.length) return clearInterval(timer);
      const [sp, text] = ev.dlg[k++], s = S.get(who(sp)); ul.insertAdjacentHTML('beforeend', `<li><b>${esc(s ? t2(s) : '')}</b> ${esc(text)}</li>`); }, 1100); };
  document.getElementById('rp-again').onclick = play; play();
}

function pending() { return ''; }

function log(el, D, P, S, seen, live) {
  const L = D.log.filter(seen), cats = [...new Set(D.log.map(x => x.cat))];
  const rel = D.relations || [];
  const up = rel.filter(r => r.d_aff >= 5).slice(0, 5), riv = rel.filter(r => r.d_riv >= 4).slice(0, 4), down = rel.filter(r => r.d_aff <= -5).slice(0, 3);
  const pair = r => `${t2(S.get(r.pair[0]))} · ${t2(S.get(r.pair[1]))}`;
  const card = (ttl, list, f) => list.length ? `<div class="panel co-card"><div class="eyebrow">${ttl}</div><ul class="co-ul">${list.map(f).join('')}</ul></div>` : '';
  const counts = cats.map(c => [c, L.filter(x => x.cat === c).length]).filter(x => x[1]);
  el.innerHTML = `
    <div class="co-grid">
      <div>
        <div class="chips" id="lf"><button data-c="" class="on">전체 ${L.length}</button>${counts.map(([c, n]) => `<button data-c="${esc(c)}"><i class="dot" style="background:${CAT[c] || '#888'}"></i>${esc(c)} ${n}</button>`).join('')}</div>
        <ol class="feed" id="feed">${L.slice().reverse().map(x => `<li data-c="${esc(x.cat)}" data-t="${esc(x.t)}" style="cursor:pointer"><span class="tm num">${kstTime(x.t)}</span><i class="dot" style="background:${CAT[x.cat] || '#888'}"></i>
          <div><b class="small">${esc(x.cat)}</b>${x.kind === '수시' ? ' <span class="tag red">수시 소집</span>' : x.kind === '정기' ? ' <span class="tag">정기</span>' : ''}${x.info ? ' <span class="tag gold">정보 교류</span>' : ''}<br>${esc(x.text)}
          <div class="faces">${(x.who || []).slice(0, 4).map(i => `<button class="facebtn" data-staff="${i}">${face(S.get(i))}</button>`).join('')}</div></div></li>`).join('') || '<li class="muted">아직 기록이 없습니다.</li>'}</ol>
        ${pending(D.log.length - L.length, live)}
      </div>
      <aside>
        ${D.awards && seen({ t: D.awards.date + 'T16:00' }) ? `<div class="panel gilt co-card"><div class="eyebrow">이달의 포상</div>${D.awards.winners.map(w => `<p><b class="medal m-${w.medal}">${w.medal}</b> <button class="facebtn" data-staff="${w.id}">${face(S.get(w.id))}<span>${t2(S.get(w.id))}</span></button><br><span class="small faint">${esc(w.reason)} · 파워 +${w.bonus}</span></p>`).join('')}</div>` : ''}
        ${card('오늘 가까워진 사이', up, r => `<li>${pair(r)} <span class="num up">친밀 +${r.d_aff}</span><br><span class="small faint">${esc(r.why || '')} · 지금 ${r.aff}</span></li>`)}
        ${card('경쟁이 깊어진 사이', riv, r => `<li>${pair(r)} <span class="num down">경쟁 +${r.d_riv}</span><br><span class="small faint">${esc(r.why || '')} · 지금 ${r.riv}</span></li>`)}
        ${card('서먹해진 사이', down, r => `<li>${pair(r)} <span class="num down">친밀 ${r.d_aff}</span><br><span class="small faint">${esc(r.why || '')}</span></li>`)}
        <div class="panel co-card"><div class="eyebrow">오늘 회사에 들어온 소식 (실제 자료)</div><ul class="co-ul">${(D.items || []).map(it => `<li>${esc(it.text)}<br><span class="small faint">사내에서 ${it.reach}명에게 퍼졌다</span></li>`).join('') || '<li class="muted small">큰 움직임이 없었다.</li>'}</ul></div>
        ${D.dissent ? `<div class="panel co-card"><div class="eyebrow">연구소 이견</div><p class="small">본부(평균 관점 ${D.dissent[0].toFixed(2)})와 연구소(${D.dissent[1].toFixed(2)})의 시장 관점 차이가 커져 조율 회의가 수시로 소집됐다.</p></div>` : ''}
      </aside>
    </div>`;
  el.querySelector('#feed').onclick = e => { if (e.target.closest('.facebtn')) return; const li = e.target.closest('li[data-t]'); if (!li) return; const x = L.find(y => y.t === li.dataset.t && y.cat === li.dataset.c); if (x) replay(D, S, x, e.clientX, e.clientY); };
  el.querySelectorAll('#lf button').forEach(b => b.onclick = () => {
    el.querySelectorAll('#lf button').forEach(x => x.classList.toggle('on', x === b));
    el.querySelectorAll('#feed li[data-c]').forEach(li => li.hidden = b.dataset.c && li.dataset.c !== b.dataset.c);
  });
}

function msg(el, D, P, S, seen, live, days = []) {
  const M = D.messenger.filter(seen), chs = new Map();
  for (const m of M) { if (!chs.has(m.ch)) chs.set(m.ch, []); chs.get(m.ch).push(m); }
  const name = ch => ch.startsWith('grp:') ? ch.slice(4).replace(/-[\w]+$/, ' 약속방') : ch.slice(3).split('|').map(i => S.get(i)?.title || i).join(' · ');
  const list = [...chs.entries()].sort((a, b) => b[1][b[1].length - 1].t.localeCompare(a[1][a[1].length - 1].t));
  const people = [...new Set(M.flatMap(m => [m.from, m.to, ...(m.ch.startsWith('dm:') ? m.ch.slice(3).split('|') : [])]).filter(i => i && S.get(i)))].sort((a, b) => S.get(a).title.localeCompare(S.get(b).title, 'ko'));
  el.innerHTML = list.length ? `<div class="co-bar" style="margin-bottom:10px"><label class="small">사람별 대화 (최근 ${days.length}일) <select id="who"><option value="">사람 고르기</option>${people.map(i => `<option value="${i}">${esc(S.get(i).title)} · ${esc(S.get(i).name)}</option>`).join('')}</select></label></div><div class="msgr"><ul class="ch-list" id="chl">${list.map(([ch, ms], i) => `<li><button data-ch="${esc(ch)}" class="${i ? '' : 'on'}"><b>${esc(name(ch))}</b><span class="small faint">${kstTime(ms[ms.length - 1].t)} · ${esc(ms[ms.length - 1].text.slice(0, 22))}</span></button></li>`).join('')}</ul>
    <div class="chat" id="chat"></div></div>${pending(D.messenger.length - M.length, live)}` : '<div class="empty"><b>아직 오간 메시지가 없습니다</b>출근 시간이 지나면 대화가 시작됩니다.</div>';
  const show = ch => {
    const ms = chs.get(ch);
    el.querySelector('#chat').innerHTML = `<div class="chat-h">${esc(name(ch))}</div>` + ms.map((m, k) => {
      const s = S.get(m.from), mine = k && ms[0].from === m.from;
      return `<div class="bub ${ms[0].from === m.from ? 'l' : 'r'}"><button class="facebtn" data-staff="${m.from}">${face(s)}</button><div><span class="small faint">${t2(s)} · ${kstTime(m.t)}</span><p>${esc(m.text)}</p></div></div>`;
    }).join('');
  };
  // 사람 한 명을 고르면 최근 며칠 동안 그 사람이 낀 대화를 날짜·대화방별로 모두 보여 준다 (지나간 시각만)
  const byPerson = async id => {
    const all = [];
    for (const d of days) { const X = d === D.date ? D : await api(`society/${d}.json`).catch(() => null); if (X) all.push(...X.messenger.filter(m => X !== D || seen(m)).filter(m => m.from === id || m.to === id || m.ch.slice(3).split('|').includes(id)).map(m => ({ ...m, d }))); }
    const g = new Map(); for (const m of all) { const k = m.d + ' · ' + name(m.ch); if (!g.has(k)) g.set(k, []); g.get(k).push(m); }
    el.querySelector('#chat').innerHTML = `<div class="chat-h">${esc(S.get(id).title)}의 대화 ${all.length}건</div>` + ([...g.entries()].reverse().map(([k, ms]) => `<p class="small muted" style="margin:12px 0 4px">${esc(k)}</p>` + ms.map(m => { const s = S.get(m.from);
      return `<div class="bub ${m.from === id ? 'r' : 'l'}"><button class="facebtn" data-staff="${m.from}">${face(s)}</button><div><span class="small faint">${t2(s)} · ${kstTime(m.t)}</span><p>${esc(m.text)}</p></div></div>`; }).join('')).join('') || '<p class="muted">대화가 없습니다.</p>');
    el.querySelectorAll('[data-ch]').forEach(x => x.classList.remove('on'));
  };
  if (list.length) {
    el.querySelector('#who').onchange = e => e.target.value && byPerson(e.target.value);
    show(list[0][0]);
    el.querySelectorAll('[data-ch]').forEach(b => b.onclick = () => { el.querySelectorAll('[data-ch]').forEach(x => x.classList.toggle('on', x === b)); show(b.dataset.ch); });
  }
}

function board(el, D, P, S, seen, live) {
  const B = D.board.filter(seen);
  const tone = { 불만: 'red', 칭찬: 'green', 제안: 'gold', 질문: '', 잡담: '' };
  el.innerHTML = `
    <div class="posts">${B.slice().reverse().map(p => `<article class="panel post"><div><span class="tag ${tone[p.cat] || ''}">${esc(p.cat)}</span> <span class="small faint num">${kstTime(p.t)} · 익명</span></div>
      <h3>${esc(p.title)}</h3><p>${esc(p.body)}</p><div class="small faint">공감 ${p.likes} · 댓글 ${p.comments.length}</div>
      ${p.comments.length ? `<ul class="cm">${p.comments.map(c => `<li>익명 · ${esc(c)}</li>`).join('')}</ul>` : ''}</article>`).join('') || '<div class="empty"><b>아직 올라온 글이 없습니다</b></div>'}</div>${pending(D.board.length - B.length, live)}`;
}

function notice(el, D, P, S, seen, live) {
  const N = D.notices.filter(seen), T = D.trainings || [];
  el.innerHTML = `<div class="co-grid"><div><div class="eyebrow">사내 공지</div>
    ${N.slice().reverse().map(n => `<div class="panel notice-row"><span class="tag gold">${esc(n.cat)}</span> <span class="num small faint">${kstTime(n.t)}</span><h3>${esc(n.title)}</h3><p class="small">${esc(n.body)}</p>${n.ref ? `<a class="small" style="color:var(--acc)" href="${esc(n.ref)}">자세히 →</a>` : ''}</div>`).join('') || '<div class="empty">공지 없음</div>'}
    ${pending(D.notices.length - N.length, live)}</div>
    <aside><div class="eyebrow">교육훈련</div>
      
      ${T.map(t => `<div class="panel co-card"><span class="tag ${t.kind === '수시' ? 'red' : ''}">${esc(t.kind)}</span> <span class="num small faint">${kstTime(t.t)} · ${esc(t.room)}</span><h3 style="margin:6px 0">${esc(t.title)}</h3><p class="small">대상 ${esc(t.target)} · 강사 ${esc(t.lecturer)} · ${t.n}명 참석</p></div>`).join('') || '<p class="small muted">오늘은 교육 일정이 없습니다.</p>'}
    </aside></div>`;
}

function brief(el, D) {
  const b = D.briefing;
  el.innerHTML = b ? `<article class="panel gilt prose" style="max-width:820px"><div class="eyebrow">정보공유팀 · 사내 시사 브리핑</div><h2 style="margin:6px 0 14px">${esc(b.title)}</h2>
    ${b.lines.map(l => `<p>${esc(l)}</p>`).join('')}
    <h3>오늘의 개념: ${esc(b.concept.name)}</h3><p>${esc(b.concept.text)}</p>
    <p class="small faint">${esc(b.note)} <span class="tag green">실제 자료</span></p></article>
    ` : '<div class="empty">이날 브리핑 없음</div>';
}

function minutes(el, D, P, S, seen, live) {
  const M = D.meetings.filter(seen);
  el.innerHTML = M.length ? M.map(m => `<article class="panel mt-row"><div><span class="tag ${m.kind === '수시' ? 'red' : ''}">${esc(m.kind)}</span> <span class="num small faint">${kstTime(m.t)} · ${m.dur}분</span> ${SIM}</div>
    <h3>${esc(m.title)}</h3><p class="small">주재 <button class="facebtn" data-staff="${m.chair}">${face(S.get(m.chair))}<span>${t2(S.get(m.chair))}</span></button> · 참석 ${m.with.length}명</p>
    <ol class="minutes">${m.minutes.map(x => `<li>${esc(x)}</li>`).join('')}</ol>
    <div class="faces">${m.with.slice(0, 14).map(i => `<button class="facebtn" data-staff="${i}" title="${esc(S.get(i)?.title)}">${face(S.get(i))}</button>`).join('')}</div></article>`).join('')
    + pending(D.meetings.length - M.length, live) : '<div class="empty"><b>열린 회의가 없습니다</b>정기 회의 일정: 월 09:00 간부회의 · 월 10:30 연구소 정례 · 화·목 10:30 과장급 · 수 13:30 실무자 · 수 15:30 연구소 공동 실무자 · 화 17:00 해외 지사 화상 · 금 15:00 연구소 공동 티타임 · 매월 첫 월요일과 넷째 주 목요일 연구소 공동 간부회의</div>';
}

function people(el, D, P, S) {
  const ids = Object.keys(P.people);
  const top = k => ids.slice().sort((a, b) => P.people[b][k] - P.people[a][k]).slice(0, 8);
  const row = (i, v) => `<li><button class="facebtn" data-staff="${i}">${face(S.get(i))}<span>${t2(S.get(i))}</span></button><span class="num">${v}</span></li>`;
  el.innerHTML = `<div class="co-grid"><div>
    <div class="eyebrow">포상 이력 (월간 금·은·동상)</div>
    ${P.awards.length ? P.awards.slice().reverse().map(a => `<div class="panel gilt co-card"><b>${esc(a.month)}</b>${a.winners.map(w => `<p><b class="medal m-${w.medal}">${w.medal}</b> <button class="facebtn" data-staff="${w.id}">${face(S.get(w.id))}<span>${t2(S.get(w.id))}</span></button> <span class="small faint">${esc(w.reason)} · 파워 +${w.bonus}</span></p>`).join('')}</div>`).join('') : '<div class="empty">아직 포상이 없습니다. 매달 마지막 영업일에 시상합니다.</div>'}
    </div>
    <aside><div class="panel co-card"><div class="eyebrow">평판 상위</div><ol class="rank">${top('rep').map(i => row(i, P.people[i].rep.toFixed(0))).join('')}</ol></div>
      <div class="panel co-card"><div class="eyebrow">사내 정보통 (소식 전달 횟수)</div><ol class="rank">${top('shared').map(i => row(i, P.people[i].shared)).join('')}</ol></div>
      <div class="panel co-card"><div class="eyebrow">요즘 지친 사람 (스트레스)</div><ol class="rank">${top('stress').map(i => row(i, Math.round(P.people[i].stress * 100))).join('')}</ol></div></aside></div>`;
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
  const lt = off => { const n = nowKst(); const m = ((n.getHours() * 60 + n.getMinutes() + off * 60) % 1440 + 1440) % 1440; return [`${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`, m >= 520 && m < 1100]; };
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
  const { d3, land } = G, W = 640, H = 560;
  const svg = d3.select(el).html('').append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('role', 'img').attr('aria-label', sel ? `${sel.branch.country} 지도` : '해외 지사 지구본');
  const hasBranch = new Set(B.map(f => f.branch.iso));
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
    return;
  }
  const pr = d3.geoOrthographic().scale(250).translate([W / 2, H / 2]).rotate([-60, -25]).clipAngle(90);
  const path = d3.geoPath(pr);
  svg.append('circle').attr('cx', W / 2).attr('cy', H / 2).attr('r', 250).attr('fill', '#123a5a').attr('stroke', '#c9a24b');
  const grat = svg.append('path').datum(d3.geoGraticule10()).attr('fill', 'none').attr('stroke', 'rgba(226,194,122,.18)');
  const cs = svg.append('g').selectAll('path').data(land.features).join('path').attr('fill', d => hasBranch.has(String(d.id).padStart(3, '0')) ? '#4f8a5e' : '#2f5544').attr('stroke', '#123a5a').attr('stroke-width', .5)
    .style('cursor', d => hasBranch.has(String(d.id).padStart(3, '0')) ? 'pointer' : 'default')
    .on('click', (e, d) => { const iso = String(d.id).padStart(3, '0'); if (hasBranch.has(iso)) location.hash = `#/world?c=${iso}`; });
  cs.append('title').text(d => d.properties.name);
  const mk = svg.append('g').selectAll('g').data(B).join('g').style('cursor', 'pointer').on('click', (e, f) => location.hash = `#/world?c=${f.id}`);
  mk.append('circle').attr('r', 6).attr('fill', '#ffd27a').attr('stroke', '#17140f');
  mk.append('text').attr('x', 9).attr('y', 4).attr('font-size', 12).attr('fill', '#fff').attr('font-family', 'Pretendard Variable, sans-serif').text(f => f.branch.city);
  const draw = () => {
    cs.attr('d', path); grat.attr('d', path);
    mk.attr('transform', f => `translate(${pr([f.branch.lon, f.branch.lat])})`).style('display', f => d3.geoDistance([f.branch.lon, f.branch.lat], [-pr.rotate()[0], -pr.rotate()[1]]) < Math.PI / 2 ? null : 'none');
  };
  draw();
  let spin = true;
  svg.call(d3.drag().on('start', () => spin = false).on('drag', e => { const r = pr.rotate(); pr.rotate([r[0] + e.dx * .35, Math.max(-60, Math.min(60, r[1] - e.dy * .35))]); draw(); }));
  const t0 = performance.now();
  const turn = () => { if (!document.body.contains(el)) return; if (spin) { const r = pr.rotate(); pr.rotate([r[0] + .12, r[1]]); draw(); } requestAnimationFrame(turn); };
  requestAnimationFrame(turn);
}
