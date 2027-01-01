// 움직임 엔진 자체 검사: node tests/sim_check.mjs
import assert from 'node:assert';
import { readFileSync, readdirSync } from 'node:fs';
import { world, timeline, stateAt, commuters, mins, hm } from '../site/js/sim.js';
import { seatGroups } from '../site/js/local.js';
const J = p => JSON.parse(readFileSync(new URL(`../${p}`, import.meta.url)));
const W = world(J('company/roster.json'), J('company/floors.json'));
// 탕비실·라운지의 모든 자리: 방 안에 있고, 같은 방에서 두 사람이 겹치지 않는다
const WM = world(J('company/roster.json'), J('company/floors_m.json')); // 세로 배치도 같은 검사를 통과해야 한다
for (const X of [W, WM]) for (const f of X.floors) for (const r of f.rooms) {
  for (const s of r.seats) assert(s.screen || (s.x > r.rect[0] + 8 && s.x < r.rect[0] + r.rect[2] - 8 && s.y > r.rect[1] + 30 && s.y < r.rect[1] + r.rect[3] - 4), `${f.id} ${r.id}: 방 밖 자리 ${s.id} (${X === WM ? '세로' : '가로'})`);
  const G = seatGroups(r, f.id); if (!G || r.id === 'rest_12') continue; // rest_12 는 좁아 소파가 이어져 있다
  const P = G.flat(), [x, y, w, h] = r.rect;
  for (const p of P) assert(p.x > x + 10 && p.x < x + w - 10 && p.y > y + 40 && p.y < y + h - 14, `${r.id} 방 밖 자리 ${JSON.stringify(p)}`);
  P.forEach((p, i) => P.slice(i + 1).forEach(q => assert(Math.hypot(p.x - q.x, p.y - q.y) >= 22, `${r.id} 겹치는 자리 ${JSON.stringify([p, q])}`)));
}
for (const f of readdirSync(new URL('../data/events', import.meta.url)).slice(-(process.env.DAYS || 5))) {
  const d = J(`data/events/${f}`), evs = [...d.real, ...d.demo].sort((a, b) => a.t.localeCompare(b.t)), TL = timeline(W, evs, d.date), TLM = timeline(WM, evs, d.date);
  const seen = new Set(); let talk = 0;
  { // 한 탁자에는 한 무리만 (탁자가 모자랄 때만 함께 쓴다)
    const use = new Map();
    for (const l of TL.by.values()) for (const iv of l) if (iv.role === 'gather' && iv.g != null) { const k = iv.at + '#' + iv.g; (use.get(k) || use.set(k, new Map()).get(k)).set(iv.ev, iv); }
    for (const [k, m] of use) { const L = [...m.values()], n = seatGroups(W.room.get(k.split('#')[0]), W.roomFloor.get(k.split('#')[0])).length;
      for (const a of L) for (const b of L) if (a !== b && a.s < b.e && b.s < a.e) { const busy = new Set([...TL.by.values()].flat().filter(x => x.role === 'gather' && x.at === a.at && x.s < b.e && x.e > b.s).map(x => x.ev)).size; assert(busy > n, `${d.date} ${k}: 빈 탁자가 있는데 한 탁자에 두 무리`); } }
  }
  // 걸어 들어오지 않고 나타나는 사람이 없다: 본사 사람의 일은 모두 출근해 있는 시간 안에 있다
  for (const [id, l] of TL.by) if (W.staff.get(id)?.tz_off == null && !W.staff.get(id)?.guest) for (const x of l) assert(TL.pres.get(id).some(([a, b]) => x.s >= a - 1 && x.s <= b + 1), `${d.date} ${id} ${hm(x.s)} ${x.ev.type}: 출근하지 않은 사람이 나타남`);
  for (let T = 0; T < 1440; T += 1) {
    for (const id of W.staff.keys()) {
      const s = stateAt(W, TL, id, T);
      if (T % 7 === 0) { const m = stateAt(WM, TLM, id, T); assert(m && Number.isFinite(m.x) && Number.isFinite(m.y), `${d.date} ${T} ${id} 세로`); }
      assert(s && Number.isFinite(s.x) && Number.isFinite(s.y), `${d.date} ${T} ${id}`);
      if (s.filler) seen.add(s.filler); if (s.why) seen.add(s.why); if (s.say) talk++;
    }
    if (T > 700 && T < 1050 && TL.wd > 0 && TL.wd < 6) assert.equal(commuters(W, TL, T).filter(c => !W.staff.get(c.id)?.guest && !TL.att?.get(c.id)?.length).length, 0, // 면접 보러 온 손님과 반차·조기 퇴근은 낮에도 드나든다
       `${d.date} ${T}: 근무 시간에 거리를 걷는 사람`);
  }
  const live = d.date === new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10); // 진행 중인 날은 지금까지의 일만 있다
  assert(!live || d.demo.every(e => mins(e.t) <= new Date(Date.now() + 9 * 3600e3).getUTCHours() * 60 + new Date(Date.now() + 9 * 3600e3).getUTCMinutes() + 1), `${d.date}: 아직 오지 않은 시각의 이벤트가 공개됨`);
  if (live) { console.log(d.date, '진행 중 (미래 이벤트 없음 확인)'); continue; }
  if (TL.wd > 0 && TL.wd < 6) for (const k of ['커피챗', 'chat', 'wc', '점심', '보고 중', '회의 중', '퇴근', '출근 전', '출근 중', '야간조']) assert(seen.has(k), `${d.date}: ${k} 장면 없음`);
  // 반려된 사람은 같은 상사에게 다시 보고하고 승인받는다
  const left = d.demo.filter(r => r.type === 'reject' && !d.demo.some(e => e.type === 'approve' && e.target === r.target && e.actor === r.actor && mins(e.t) > mins(r.t)));
  if (left.length) console.log(d.date, '그날 안에 재보고하지 못함', left.map(r => r.target).join(' ')); // 지난 기록의 흠으로 사이트 갱신을 세우지 않는다 (재보고는 society.again 이 챙긴다)
  console.log(d.date, '대화', talk, [...seen].join(' '));
}
