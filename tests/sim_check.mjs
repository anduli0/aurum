// 움직임 엔진 자체 검사: node tests/sim_check.mjs
import assert from 'node:assert';
import { readFileSync, readdirSync } from 'node:fs';
import { world, timeline, stateAt, commuters, mins } from '../site/js/sim.js';
const J = p => JSON.parse(readFileSync(new URL(`../${p}`, import.meta.url)));
const W = world(J('company/roster.json'), J('company/floors.json'));
for (const f of readdirSync(new URL('../data/events', import.meta.url)).slice(-5)) {
  const d = J(`data/events/${f}`), evs = [...d.real, ...d.demo].sort((a, b) => a.t.localeCompare(b.t)), TL = timeline(W, evs, d.date);
  const seen = new Set(); let talk = 0;
  for (let T = 0; T < 1440; T += 1) {
    for (const id of W.staff.keys()) {
      const s = stateAt(W, TL, id, T);
      assert(s && Number.isFinite(s.x) && Number.isFinite(s.y), `${d.date} ${T} ${id}`);
      if (s.filler) seen.add(s.filler); if (s.why) seen.add(s.why); if (s.say) talk++;
    }
    if (T > 700 && T < 1050) assert.equal(commuters(W, TL, T).length, 0, `${d.date} ${T}: 근무 시간에 거리를 걷는 사람`);
  }
  const live = d.date === new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10); // 진행 중인 날은 지금까지의 일만 있다
  assert(!live || d.demo.every(e => mins(e.t) <= new Date(Date.now() + 9 * 3600e3).getUTCHours() * 60 + new Date(Date.now() + 9 * 3600e3).getUTCMinutes() + 1), `${d.date}: 아직 오지 않은 시각의 이벤트가 공개됨`);
  if (live) { console.log(d.date, '진행 중 (미래 이벤트 없음 확인)'); continue; }
  if (TL.wd > 0 && TL.wd < 6) for (const k of ['커피챗', 'chat', 'wc', '점심', '보고 중', '회의 중', '퇴근', '출근 전', '출근 중', '야간조']) assert(seen.has(k), `${d.date}: ${k} 장면 없음`);
  // 반려된 사람은 같은 상사에게 다시 보고하고 승인받는다
  for (const r of d.demo.filter(e => e.type === 'reject')) assert(d.demo.some(e => e.type === 'approve' && e.target === r.target && e.actor === r.actor && mins(e.t) > mins(r.t)), `${d.date} ${r.target} 재보고 없음`);
  console.log(d.date, '대화', talk, [...seen].join(' '));
}
