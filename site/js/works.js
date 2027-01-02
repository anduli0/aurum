// 공사: 외부 업체의 인부와 현장, 그리고 계약 대장과 개편 기록 화면. 기록은 scripts/works.py 와 scripts/reform.py 가 만든다.
import { api, esc, face, kstDate } from './util.js';
import { drawChar } from './chars.js';
import { cone, tape, stack, bags } from './garden.js';

const DAY = [570, 990]; // 인부가 일하는 시간 09:30~16:30
const LUNCH = [720, 780];
// 그 날 그 시각에 그 층에서 하는 공사
export const onSite = (list, fid, day) => (list || []).filter(p => p.floor === fid && p.from && p.from <= day && day <= p.to && new Date(day + 'T12:00:00+09:00').getDay() % 6);
export const building = (list, day) => (list || []).find(p => p.do === 'floor' && p.from && p.from <= day && day <= p.to);

const LOOK = [['#f0cfb4', '#2b211a', '#e8762d'], ['#e3b994', '#1d1814', '#d9a520'], ['#f4d8c2', '#4a3527', '#e8762d'], ['#d9a77f', '#231b15', '#3f7a5a'], ['#efcbad', '#37291f', '#e8762d'], ['#e8c09c', '#15110e', '#d9a520']]
  .map(([skin, hair, vest], i) => ({ g: 'm', skin, hair, style: 'short', eyes: '#4a3b33', eye: ['round', 'sharp'][i % 2], brow: 'soft', mouth: 'smile', face: 'soft', suit: '#4c5866', pattern: 'plain', vest: false, tie: '#4c5866', tie_kind: 'none', pants: '#39424d', shoes: '#4a3526', bottom: 'pants', beard: i % 3 === 1 ? 'stubble' : 'none', blush: '#eba58f', acc: [], sneaker: true, h: .97 + (i % 3) * .03, vest_: vest }));
function worker(c, x, y, i, t, walk) {
  const L = LOOK[i % LOOK.length], flip = walk ? walk < 0 : i % 2 === 1;
  c.save(); c.translate(x, y); c.scale(1.12, 1.12);
  drawChar(c, L, { dir: walk ? 'side' : 'front', flip, walk: walk ? t * 5 + i : null, t: t + i });
  const k = L.h, bob = walk ? Math.abs(Math.sin((t * 5 + i) * 2)) * 2 : 0; c.scale(flip ? -k : k, k); c.translate(0, -bob);
  c.fillStyle = L.vest_; c.beginPath(); c.roundRect(-6.4, -17.4, 12.8, 9.6, 2.4); c.fill(); c.fillStyle = '#f7f3c8'; c.fillRect(-6.4, -13.2, 12.8, 1.7); c.fillRect(-3.6, -17.2, 1.5, 9.2); c.fillRect(2.1, -17.2, 1.5, 9.2); // 안전 조끼
  c.fillStyle = '#f5c32c'; c.beginPath(); c.ellipse(0, -37.4, 12.4, 10.6, 0, Math.PI, 0); c.fill(); c.beginPath(); c.roundRect(-14, -38.6, 28, 3, 1.5); c.fill(); c.fillStyle = 'rgba(255,255,255,.45)'; c.fillRect(-1.6, -47.6, 3.2, 9); // 안전모
  c.restore();
}
function ladder(c, x, y) { c.strokeStyle = '#c9a24b'; c.lineWidth = 2.2; c.beginPath(); c.moveTo(x - 10, y); c.lineTo(x - 2, y - 42); c.lineTo(x + 2, y - 42); c.lineTo(x + 10, y); for (let i = 1; i < 5; i++) { c.moveTo(x - 9 + i * 1.8, y - i * 8.6); c.lineTo(x + 9 - i * 1.8, y - i * 8.6); } c.stroke(); }

// 층 위에 현장을 그린다. 방이 아직 없으면(새로 내는 방) 그 줄 끝 방 앞의 복도에서 일한다
export function drawSite(c, fl, list, day, T, t) {
  for (const p of onSite(list, fl.id, day)) {
    const r = fl.rooms.find(q => q.id === p.room), n = r || fl.rooms.find(q => q.id === p.near) || fl.rooms[0]; if (!n) continue;
    const [rx, ry, rw, rh] = n.rect, yard = r?.spots?.parts?.yard;
    const inside = r && !r.seats.length; // 사람이 앉은 방은 그 앞 복도에 자재를 두고 드나든다
    const [x, y, w, h] = yard ? [yard[0] + yard[2] * .08, yard[1] + yard[3] * .3, yard[2] * .84, yard[3] * .52] : inside ? [rx + 12, ry + rh - 62, rw - 24, 54] : fl.spine ? [rx + Math.max(0, rw / 2 - 110), n.cy - 14, Math.min(220, rw), 34] : [Math.max(90, Math.min(fl.w - 240, rx + rw / 2 - 110)), fl.corridor[0] + 8, 220, fl.corridor[1] - 14];
    const on = T >= DAY[0] && T < DAY[1] && !(T >= LUNCH[0] && T < LUNCH[1]), N = Math.min(p.crew, Math.max(2, Math.floor(w / 34)), yard ? 8 : 5);
    if (!yard) { stack(c, x + w - 54, y + 16, 3, ['#d8cbb2', '#c9b998']); if (w > 170) bags(c, x + 4, y + 8, 2); ladder(c, x + w * .5, y + 14); for (const a of [0, 1]) cone(c, x + 8 + a * (w - 16), y + h); tape(c, x + 18, x + w - 18, y + h); }
    if (on) for (let i = 0; i < N; i++) { // 저마다 자리를 오가며 일한다
      const span = w / N, cyc = (t * .16 + i * .37) % 1, go = cyc < .34, back = cyc >= .5 && cyc < .84, f = go ? cyc / .34 : cyc < .5 ? 1 : back ? 1 - (cyc - .5) / .34 : 0;
      worker(c, x + span * (i + .22) + f * span * .5, y + h * (.55 + (i % 2) * .3), i, t, go ? 1 : back ? -1 : 0);
    }
    const s = `공사 중 · ${p.firm || ''}`; c.font = '700 10.5px "Pretendard Variable"'; c.textAlign = 'center'; const tw = c.measureText(s).width + 16, tx = Math.max(tw / 2 + 4, Math.min(fl.w - tw / 2 - 4, x + w / 2)); c.fillStyle = 'rgba(20,24,32,.86)'; c.beginPath(); c.roundRect(tx - tw / 2, y - 50, tw, 18, 9); c.fill(); c.fillStyle = '#ffd777'; c.fillText(s, tx, y - 37.5);
  }
}

// 건물 바깥: 층을 올리는 동안 옥상에 크레인과 비계가 선다
export function craneSvg(x, w, top) {
  const cx = x + w * .965, T = top - 10, up = T - 52;
  return `<g>${Array.from({ length: 12 }, (_, i) => `<path d="M${x + 6 + i * (w - 12) / 12} ${T} v-26 h${(w - 12) / 12} v26 M${x + 6 + i * (w - 12) / 12} ${T - 13} h${(w - 12) / 12}" fill="none" stroke="#8a7440" stroke-width="1.4"/>`).join('')}<g stroke="#e0a021" stroke-width="2.6" fill="none"><path d="M${cx} ${T} V${up} M${cx - 20} ${up} H${cx + 86} M${cx} ${up - 12} L${cx + 82} ${up} M${cx} ${up - 12} L${cx - 18} ${up}"/></g><path d="M${cx + 66} ${up} v22" stroke="#333"/><rect x="${cx + 54}" y="${up + 22}" width="24" height="7" fill="#9aa3ab"><animateTransform attributeName="transform" type="translate" values="0 0;0 14;0 0" dur="7s" repeatCount="indefinite"/></rect></g>`;
}

// 새로 올린 층을 층 차례에 끼운다 (본관은 13F 위, 연구소는 A4 위)
export function withNew(order, floors) {
  const out = order.slice(), num = id => +id.replace(/\D/g, '');
  for (const f of floors.filter(f => !f.branch && !out.includes(f.id)).sort((a, b) => num(a.id) - num(b.id))) { const k = f.id[0] === 'A' ? out.indexOf('A4') : out.findIndex(q => /^\d+F$/.test(q) || q === 'PH'); out.splice(k < 0 ? 0 : k, 0, f.id); }
  return out;
}

// ---------- 공사·계약·개편 화면 ----------
const won = v => { const a = Math.floor(v / 10000), b = v % 10000; return (a ? `${a}억${b ? ' ' + b.toLocaleString() + '만' : ''}` : `${b.toLocaleString()}만`) + ' 원'; };
const md = d => `${+d.slice(5, 7)}월 ${+d.slice(8, 10)}일`;
const ORDER = ['요청', '현장', '의결', '공고', '개찰', '계약', '착공', '준공'];
const WORD = { 요청: '요청', 현장: '현장 확인', 의결: '간부회의', 공고: '입찰 공고', 개찰: '견적 비교', 계약: '계약', 착공: '공사', 준공: '준공 검사' };
export async function viewWorks(el, D, P, S) {
  const [L, R] = await Promise.all([api('org/works.json').catch(() => []), api('org/reforms.json').catch(() => [])]);
  const firms = {}; for (const p of L) if (p.score) (firms[p.firm] ||= []).push(p.score);
  const card = p => { const at = ORDER.indexOf(p.now), steps = p.steps.map(s => s.k);
    return `<details class="wk" ${p.now === '준공' ? '' : 'open'}><summary><header><div><h3>${esc(p.name)}</h3><p>${esc(p.floor)} · ${esc(p.size)} · ${esc(p.via)}</p></div><span class="tag ${p.now === '준공' ? 'green' : 'gold'}">${p.now === '준공' ? '마침' : WORD[p.now] + (p.now === '계약' ? '함' : ' 중')}</span></header></summary>
      <p class="wk-why">${esc(p.why)}.</p><ol class="wk-st">${steps.map(k => `<li class="${ORDER.indexOf(k) <= at ? 'on' : ''}"><i></i>${WORD[k]}<small>${md(p.steps.find(s => s.k === k).d)}</small></li>`).join('')}</ol>
      ${p.firm ? `<dl class="wk-d"><div><dt>맡은 곳</dt><dd>${esc(p.firm)}</dd></div><div><dt>금액</dt><dd>${won(p.price)}</dd></div><div><dt>준공 ${p.now === '준공' ? '' : '예정'}</dt><dd>${md(p.to)}${p.late ? ` <small class="mv bad">${md(p.due)}에서 늦어짐</small>` : ''}</dd></div>${p.open ? `<div><dt>쓰는 날</dt><dd>${md(p.open)}부터</dd></div>` : ''}<div><dt>준공 점수</dt><dd>${p.score ? p.score + '점' : '공사 뒤에'}</dd></div></dl>` : ''}
      ${p.late ? `<p class="small">늦어진 까닭: ${esc(p.late)}.</p>` : ''}<p class="small muted">${esc(p.method)}, 근무일 ${p.days || ''}일 계획. ${esc(p.method_why)}.</p>
      ${p.bids?.length > 1 ? `<details><summary>받은 견적 ${p.bids.length}곳</summary><table class="t"><tr><th>업체</th><th class="n">금액</th><th class="n">공기</th><th class="n">지난 준공</th><th class="n">평가</th></tr>${p.bids.map(b => `<tr class="${b.firm === p.firm ? 'on' : ''}"><td>${esc(b.firm)}</td><td class="n">${won(b.price)}</td><td class="n">${b.days}일</td><td class="n">${b.past ? b.past + '점' : '처음'}</td><td class="n"><b>${b.point}</b></td></tr>`).join('')}</table><p class="small muted">이번에 가장 무겁게 본 것은 ${esc(p.pick)}입니다.</p></details>` : ''}</details>`; };
  const who = i => S.get(i) ? `<button class="facebtn" data-staff="${i}">${face(S.get(i))}<span>${esc(S.get(i).title)}</span></button>` : '';
  const vote = x => `<details class="wk"><summary><header><div><h3>${esc(x.name)}</h3><p>${kstDate(x.date)} · ${esc(x.kind)}</p></div><span class="tag ${x.ok ? 'green' : 'red'}">${x.ok ? '의결' : '부결'} ${x.votes.filter(v => v.ok).length} : ${x.votes.filter(v => !v.ok).length}</span></header></summary>
      <p class="wk-why">${esc(x.what)} ${esc(x.why)}</p>${who(x.by)}<details><summary>임원들의 의견</summary><ul class="wk-v">${x.votes.map(v => `<li><i class="tag ${v.ok ? 'green' : 'red'}">${v.ok ? '찬성' : '반대'}</i><span><b>${esc(S.get(v.who)?.title || '')}</b> ${esc(v.say)}</span></li>`).join('')}</ul></details></details>`;
  const now = L.filter(p => p.now !== '준공'), old = L.filter(p => p.now === '준공'), F = Object.entries(firms).map(([n, v]) => [n, Math.round(v.reduce((a, b) => a + b, 0) / v.length), v.length]).sort((a, b) => b[1] - a[1]);
  const none = (b, s) => `<div class="empty"><b>${b}</b>${s}</div>`, TABS = [['now', '진행 중', now.length, () => now.map(card).join('') || none('지금 하는 공사가 없습니다', '팀을 나누거나 자리가 모자라면 여기에 나타납니다.')],
    ['vote', '개편', R.length, () => R.slice(0, 20).map(vote).join('') || none('아직 정한 개편이 없습니다', '간부회의가 의결하면 여기에 남습니다.')],
    ['old', '마친 공사', old.length, () => old.slice(0, 30).map(card).join('') || none('마친 공사가 없습니다', '준공 검사를 마치면 여기로 옮깁니다.')],
    ['firm', '업체', F.length, () => F.length ? `<table class="t"><tr><th>업체</th><th class="n">맡은 공사</th><th class="n">준공 점수</th></tr>${F.map(([n, v, k]) => `<tr><td>${esc(n)}</td><td class="n">${k}건</td><td class="n"><b>${v}</b></td></tr>`).join('')}</table><p class="small muted">다음 업체를 고를 때 이 점수를 봅니다.</p>` : none('아직 점수를 받은 업체가 없습니다', '준공 검사 때 점수를 매깁니다.')]];
  const draw = k => { el.innerHTML = `<div class="co-sets wks" role="tablist">${TABS.map(([id, l, n]) => `<button data-k="${id}" class="${id === k ? 'on' : ''}">${l}${n ? ` <small>${n}</small>` : ''}</button>`).join('')}</div>${TABS.find(x => x[0] === k)[3]()}`; el.querySelectorAll('[data-k]').forEach(b => b.onclick = () => draw(b.dataset.k)); };
  draw((TABS.find(x => x[2]) || TABS[0])[0]); // 내용이 있는 첫 갈래부터
}
