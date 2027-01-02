// 이벤트 기록 → 직원별 시간 구간 → 임의의 시각 T에서 각 직원이 어디서 무엇을 하는지.
// 빌딩 화면(층별 인원·활동·출퇴근)과 층 내부(캐릭터 연출)가 같은 결과를 쓴다.
// 쉬는 행동(커피, 잡담, 화장실, 점심)은 직원 id와 날짜로 정해지는 고정 난수라 모든 방문자가 같은 장면을 본다.
import { COFFEE, SMALL, NIGHT, REPLY, SOLO, tint } from './talk.js';
import { seatGroups } from './local.js';

export function hash(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
export function rand(...k) { let a = hash(k.join('|')); return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

export const mins = iso => { const m = iso.match(/T(\d\d):(\d\d)/); return +m[1] * 60 + +m[2]; };
export const hm = m => `${String(Math.floor(m / 60) % 24).padStart(2, '0')}:${String(Math.floor(m % 60)).padStart(2, '0')}`;

const DUR = { work_start: 15, work_done: 1, consult: 4, meeting: 20, report_queue: 3, report: 2, approve: 2, reject: 2,
  praise: 3, reprimand: 3, forecast_publish: 3, report_publish: 3, client_request: 5, alert: 3, promotion: 5, demotion: 5,
  coverage_add: 5, coverage_drop: 5, rally: 2, ceremony: 20 };

export function world(roster, floors) {
  const staff = new Map(roster.staff.map(s => [s.id, s]));
  const room = new Map(), roomFloor = new Map();
  for (const f of floors.floors) for (const r of f.rooms) { room.set(r.id, r); roomFloor.set(r.id, f.id); }
  // 손님(면접 지원자)은 자리가 없다. 1층 라운지의 빈 곳이 기다리는 자리다
  const wait = s => { const r = room.get('client_lounge') || floors.floors.find(f => f.id === '1F').rooms[0]; return { room: r, seat: { x: r.rect[0] + 50 + (s.k % 6) * 46, y: r.rect[1] + 110 + Math.floor(s.k / 6) * 44 }, floor: roomFloor.get(r.id) }; };
  const seatOf = id => { const s = staff.get(id); if (s?.guest) return wait(s); if (!s || !s.seat) return null; const r = room.get(s.seat[0]); if (!r?.seats[s.seat[1]]) return null; /* 명부와 층 자료가 서로 다른 때의 것이면 자리가 아직 없을 수 있다 */ return { room: r, seat: r.seats[s.seat[1]], floor: roomFloor.get(r.id) }; };
  const lobby = floors.floors.find(f => f.id === '1F'), lab = floors.floors.find(f => f.id === 'A1');
  const mid = f => f.corridor[0] + f.corridor[1] / 2, G = f => f.gate || [f.w - 34, mid(f)], L = f => f.open ? f.elevator : f.spine ? [f.elevator[0], f.elevator[1] + 34] : [40, mid(f)]; // 세로 배치에서는 층 자료의 정문·엘리베이터 자리를 쓴다
  // 연구소는 독립성을 위해 별관 A1에 따로 정문을 둔다. 연구소 사람은 그 문으로 드나든다
  const door = s => s.dept === '연구소' && !s.branch && lab ? { floor: 'A1', gate: G(lab), lift: L(lab) } : { floor: '1F', gate: G(lobby), lift: L(lobby) };
  return { staff, room, roomFloor, floors: floors.floors, seatOf, gate: G(lobby), lift: L(lobby), door };
}

// 이벤트 → 구간. role: 연출 종류, me: 대본에서 이 사람의 배역(A 보고자, B 상대, 숫자 참석자)
// 그날의 손님을 세계에 들인다 (전날 손님은 내보낸다)
export function guests(W, ev) {
  for (const [i, s] of W.staff) if (s.guest) W.staff.delete(i);
  for (const e of ev) (e.guests || []).forEach((g, k) => W.staff.set(g.id, { ...g, guest: true, k, arrive: mins(e.t) - 14 - (hash(g.id) % 12) * .35, leave: mins(e.t) + (e.dur || 16) + 2 + (hash(g.id + 'o') % 14) * .4, // 한꺼번에 정문에 몰리지 않게 저마다 조금씩 다른 때에 오고 간다
    dept: '지원자', rank: '지원자', room: 'client_lounge', personality: [] }));
}

export function timeline(W, ev, day) {
  guests(W, ev); // 층 화면과 빌딩 화면 모두: 그날의 손님이 로비로 들어오고 정문으로 나간다
  const by = new Map(), marks = [], att = new Map(), tables = new Map(); // tables: 방마다 탁자를 쓰는 시간
  const put = (id, iv) => { if (!W.staff.has(id)) return; if (!by.has(id)) by.set(id, []); by.get(id).push(iv); };
  for (const e of ev) {
    const s = mins(e.t), d = e.dur ?? DUR[e.type] ?? 3, base = { s, e: s + d, ev: e, demo: !!e.demo, me: 'A' };
    const tgtRoom = W.room.has(e.target) ? e.target : null, away = tgtRoom && tgtRoom !== W.staff.get(e.actor)?.room;
    const B = { ...base, me: 'B', bubble: false };
    switch (e.type) {
      case 'work_start': put(e.actor, e.lap != null && tgtRoom ? { ...base, role: 'lap', at: tgtRoom, chair: e.lap } : { ...base, role: away ? 'room' : 'work', at: tgtRoom }); break;
      case 'work_done': put(e.actor, { ...base, role: away ? 'room' : 'hold', at: tgtRoom }); break;
      case 'attend': (att.get(e.actor) || att.set(e.actor, []).get(e.actor)).push(e); break; // 연차, 반차, 조기 퇴근
      case 'consult': put(e.actor, { ...base, role: 'visit', at: e.target }); put(e.target, { ...B, role: 'listen' }); break;
      case 'tour': // 입사 인사: HR이 앞에 서고 새 직원들이 뒤에 나란히 선다
        put(e.actor, { ...base, role: 'visit', at: e.target }); put(e.target, { ...B, role: 'listen' });
        (e.with || []).forEach((p, i) => put(p, { ...B, role: 'tour', at: e.target, me: String(i), k: i })); break;
      case 'meeting': case 'rally':
        put(e.actor, { ...base, role: e.type === 'rally' ? 'podium' : 'present', at: e.target });
        (e.with || []).forEach((p, i) => put(p, { ...B, role: e.type === 'rally' ? 'cheer' : 'meet', at: e.target, chair: i, me: String(i) }));
        (e.guests || []).forEach((g, i) => put(g.id, { ...B, s: s - 5, role: 'meet', at: e.target, chair: (e.with || []).length + i, me: 'g' + i })); // 안내를 받아 조금 먼저 걸어온다
        break;
      case 'report_queue': put(e.actor, { ...base, role: 'queue', at: e.target }); break;
      case 'report': put(e.actor, { ...base, role: 'office', at: e.target }); put(e.target, { ...B, role: 'listen', mood: 'stern' }); break;
      case 'approve': case 'reject': { // 보고자는 결재가 끝날 때까지 상사 앞에 서 있는다
        const no = e.type === 'reject', office = W.seatOf(e.actor)?.room.type === 'office';
        put(e.actor, { ...base, role: 'listen', mood: no ? 'stern' : 'smile' });
        put(e.target, { ...B, role: office ? 'office' : 'fx', at: e.actor, fx: no ? 'reject' : 'approve', mood: no ? 'sad' : 'smile' }); break;
      }
      case 'praise': case 'reprimand': {
        const good = e.type === 'praise';
        put(e.actor, { ...base, role: 'visit', at: e.target, mood: good ? 'smile' : 'stern' });
        put(e.target, { ...B, role: 'listen', fx: good ? 'star' : 'sweat', mood: good ? 'smile' : 'sad' }); break;
      }
      case 'forecast_publish': case 'report_publish': case 'client_request':
        marks.push({ ...base, kind: e.type, room: e.target });
        put(e.actor, { ...base, role: away ? 'room' : 'work', at: tgtRoom }); break;
      case 'ceremony': { const n = e.winners ?? 3; // 시상식: 주재자와 수상자는 단상, 나머지는 객석
        put(e.actor, { ...base, role: 'stage', at: e.target, k: -1 });
        (e.with || []).forEach((p, i) => put(p, { ...B, role: i < n ? 'stage' : 'crowd', at: e.target, me: String(i), k: i < n ? i : i - n, of: (e.with || []).length - n, bubble: i < n })); break; }
      case 'coffee': case 'lunch': case 'dinner': case 'rest': // 사내 시뮬레이션의 모임: 탕비실·구내식당·다이닝룸에 둘러앉는다
        { const rm = W.room.get(e.target), G = rm && !rm.spots?.tables ? seatGroups(rm, W.roomFloor.get(rm.id)) : null; let g; // 비어 있는 탁자를 잡는다
          if (G) { const L = tables.get(rm.id) || tables.set(rm.id, []).get(rm.id), used = new Set(L.filter(x => x.s < base.e && x.e > base.s).map(x => x.g)); g = G.findIndex((_, i) => !used.has(i)); if (g < 0) g = L.length % G.length; L.push({ s: base.s, e: base.e, g }); }
          put(e.actor, { ...base, role: 'gather', at: e.target, me: '0', k: 0, g, mood: 'smile' });
          (e.with || []).forEach((p, i) => put(p, { ...B, role: 'gather', at: e.target, me: String(i + 1), k: i + 1, g, bubble: true, mood: 'smile' })); }
        break;
      case 'alert': put(e.actor, { ...base, role: 'fx', fx: 'sweat', mood: 'sad' }); break;
      case 'promotion': put(e.actor, { ...base, role: 'fx', fx: 'star', mood: 'smile' }); break;
      default: put(e.actor, { ...base, role: 'work' });
    }
  }
  for (const l of by.values()) l.sort((a, b) => a.s - b.s);
  const wd = new Date(day + 'T12:00:00+09:00').getUTCDay(); // 0=일
  const TL = { by, marks, att, day, wd, pres: new Map(), fill: new Map(), soc: ev.some(e => e.sim) };
  for (const id of W.staff.keys()) { // 자동 실행 기록(시세 수집, 집계)은 밤낮 없이 남지만 담당자를 불러내지 않는다: 근무 중일 때만 그 사람이 하는 일로 보인다
    const P = presence(W, TL, id); TL.pres.set(id, P);
    if (by.has(id)) by.set(id, by.get(id).filter(x => P.some(([a, b]) => x.s >= a - 1 && x.s <= b + 1))); }
  buildBreaks(W, TL);
  return TL;
}

// ---------- 출퇴근 ----------
// 근무 구간 목록 [출근, 퇴근]. 야간조(nights: 월=0…금=4)는 그날 밤에 나와 다음 날 새벽에 간다.
function presence(W, TL, id) {
  const s = W.staff.get(id), l = (TL.by.get(id) || []).filter(x => x.demo), r = rand('pres', id, TL.day), wd = TL.wd, out = [];
  if (s.guest) return [[s.arrive, s.leave]];
  if (s.tz_off != null) { // 해외 지사: 현지 08:40~18:20 근무를 KST로 옮긴다. 현지 어제와 오늘 두 날을 본다
    for (const back of [0, 1]) {
      const lwd = (wd - back + 7) % 7; if (lwd === 0 || lwd === 6) continue;
      const a = 520 + r() * 20 - s.tz_off * 60 - back * 1440, b = 1100 + r() * 40 - s.tz_off * 60 - back * 1440;
      if (b > 0 && a < 1440) out.push([Math.max(-9, a), Math.min(1450, b)]);
    }
    for (const x of l) if (!out.some(([a, b]) => x.s >= a && x.e <= b)) out.push([x.s - 5, x.e + 5]);
    return out;
  }
  const N = s.nights || [];
  if (N.includes(wd - 2)) out.push([-9, 405 + r() * 35]);          // 어제 밤 당번: 마감(06:00)을 정리하고 넘겨준 뒤 퇴근한다
  const night = N.includes(wd - 1), off = night || N.includes(wd - 2);
  const day = l.filter(x => x.s < 1240);
  if (wd === 6 || wd === 0) { if (day.length) out.push([day[0].s - 20 - r() * 10, day[day.length - 1].e + 10 + r() * 20]); }
  else if (wd > 0 && !off) {
    const hh = s.hours; // 평소 출퇴근 시각은 성격이 정한다 (scripts/habits.py). 앞뒤로 잡힌 일이 있으면 그 일에 맞춘다
    const A = TL.att.get(id) || [], k = x => A.find(e => e.kind === x), go = k('오후 반차') || k('조기 퇴근'), am = k('오전 반차');
    if (k('연차')) { if (day.length) out.push([day[0].s - 5, day[day.length - 1].e + 8]); } // 쉬는 날. 꼭 해야 할 일이 잡혀 있으면 그때만 나온다
    else {
      const a = Math.min(am ? am.m - 4 - r() * 8 : hh[0] - 8 + r() * 16, day.length ? day[0].s - 5 - r() * 4 : 1e9);
      const b = Math.max(go ? go.m + r() * 6 : hh[1] - 3 + r() * 24, day.length ? day[day.length - 1].e + 3 + r() * 5 : 0);
      out.push([a, b]);
    }
  }
  if (night) out.push([1235 + r() * 30, 1450]); // 20:35부터: 유럽 장을 이어 보고 개장을 준비한다
  return out;
}
const STREET = .45, walk = () => Math.min(3.5, Math.max(.12, .05 * PACE.w)); // 거리에서 정문까지 걷는 시간과 로비를 지나는 시간(분). 빠르게 다시 볼 때는 로비를 3초쯤에 지나게 늘린다

// 빌딩 앞 거리: 지금 출근하거나 퇴근하는 사람만. f 는 0(길 끝) → 1(정문)
export function commuters(W, TL, T) {
  const out = [];
  for (const [id, l] of TL.pres) if (W.staff.get(id).tz_off == null) for (const [a, b] of l) {
    const i = a - walk() - STREET, o = b + walk();
    if (a > 0 && T >= i && T < i + STREET) out.push({ id, dir: 'in', f: (T - i) / STREET });
    if (b < 1440 && T >= o && T < o + STREET) out.push({ id, dir: 'out', f: 1 - (T - o) / STREET });
  }
  return out;
}

// ---------- 쉬는 행동 ----------
function buildBreaks(W, TL) {
  if (TL.wd === 0) return;
  const put = (id, iv) => { if (!TL.fill.has(id)) TL.fill.set(id, []); TL.fill.get(id).push(iv); };
  const free = (id, s, e) => TL.pres.get(id).some(([a, b]) => s > a + 6 && e < b - 4)
    && !(TL.by.get(id) || []).some(x => x.s < e + 2 && x.e > s - 1) && !(TL.fill.get(id) || []).some(x => x.s < e + 3 && x.e > s - 3);
  // 점심 자리: 본사와 연구소는 13F 식당, 지사는 자기 층 탕비실. 약속이 잡힌 식탁은 비워 두고, 자리가 다 차면 밖에서 먹는다
  const chairs = new Map(), used = [];
  const seatsAt = key => { if (chairs.has(key)) return chairs.get(key); const L = [];
    if (key === 'HQ') for (const rid of ['canteen', 'dining_room']) { const rm = W.room.get(rid); (rm?.spots?.tables || []).forEach((tb, ti) => tb.chairs.forEach((ch, ci) => L.push({ rid, ti, x: ch[0], y: ch[1], floor: W.roomFloor.get(rid), face: ci >= tb.chairs.length / 2 ? 'back' : 'front' }))); }
    else { const fl = W.floors.find(x => x.id === key), rm = fl?.rooms.find(x => x.type === 'pantry'); if (rm) seatGroups(rm, key).flat().forEach(p => L.push({ rid: rm.id, x: p.x, y: p.y, floor: key, face: p.face })); }
    chairs.set(key, L); return L; };
  for (const l of TL.by.values()) for (const x of l) { const tb = x.ev && ['lunch', 'dinner', 'coffee', 'rest'].includes(x.ev.type) && W.room.get(x.ev.target)?.spots?.tables; if (tb) used.push({ rid: x.ev.target, ti: (x.ev.table ?? hash(x.ev.t + x.ev.actor)) % tb.length, s: x.s, e: x.e }); }
  const lunchSeat = (id, f, s, e, k) => { const L = seatsAt(f.branch ? f.id : 'HQ'), n = L.length;
    for (let i = 0; i < n; i++) { const c = L[(Math.floor(k * n) + i) % n]; if (used.some(u => u.rid === c.rid && (u.ti != null && u.x == null ? u.ti === c.ti : u.x === c.x && u.y === c.y) && u.s < e + 2 && u.e > s - 2)) continue; used.push({ rid: c.rid, x: c.x, y: c.y, s, e }); return { x: c.x, y: c.y, floor: c.floor, face: c.face }; }
    return {}; };
  for (const f of W.floors) {
    const ids = [...W.staff.values()].filter(s => !s.guest && W.seatOf(s.id)?.floor === f.id && !W.seatOf(s.id).seat.screen).map(s => s.id);
    if (!ids.length) continue;
    const pantry = f.rooms.find(r => r.type === 'pantry') || f.rooms.find(r => r.type === 'lounge'), wcs = f.rooms.filter(r => r.type === 'wc');
    for (const id of ids) { // 점심, 화장실, 기지개
      const cafe = W.staff.get(id).room === 'lobby_cafe'; // 바리스타는 점심 손님이 빠진 뒤에 먹는다
      const r = rand('life', id, TL.day), noon = (cafe ? 840 : 690) + r() * 55, d = 32 + r() * 14, g = W.staff.get(id).look.g;
      const wc = wcs.find(x => x.gender === g) || wcs[0]; // 남녀 화장실을 나눠 쓴다
      if (TL.wd < 6 && free(id, noon, noon + d)) put(id, { s: noon, e: noon + d, kind: 'lunch', ...lunchSeat(id, f, noon, noon + d, rand('table', id, TL.day)()) });
      for (const base of [470, 640, 830, 980, 1390, 60, 240]) {
        const s = base + r() * 90, d2 = 3 + r() * 2, k = r();
        if (k < 0.55 && wc && free(id, s, s + d2)) { // 남자는 소변기에 서거나 칸에 들어간다. 이미 쓰는 자리는 피한다
          const U = wc.spots.urinal || [], all = [...U.map(p => [p, 1]), ...U.map(p => [p, 1]), ...wc.spots.stand.map(p => [p, 0])].filter(([p]) => !(TL.wcUse || []).some(u => u.x === p[0] && u.y === p[1] && u.f === f.id && u.s < s + d2 + 1 && u.e > s - 1)), k2 = r();
          if (all.length) { const [p, stand] = all[Math.floor(k2 * all.length)], e = s + (stand ? d2 * .6 : d2); (TL.wcUse ||= []).push({ x: p[0], y: p[1], f: f.id, s, e }); put(id, { s, e, kind: 'wc', x: p[0], y: p[1], stand: !!stand, face: stand ? 'back' : undefined }); } }
        else if (k < 0.85 && free(id, s, s + 2.5)) { const h0 = W.seatOf(id), rm = h0.room, top = rm.row === 'top', out = !rm.narrow || rm.rect[0] + rm.rect[2] >= f.w - 16; // 창밖 얘기는 바깥벽이 있는 방에서만 하고, 그 벽 앞에 가서 한다 (세로 배치에서는 오른쪽 벽이 바깥벽)
          const kind = out && r() < 0.5 ? 'window' : 'stretch', L = SOLO[kind]; put(id, { s, e: s + 2.5, kind, me: 'A', ...(kind === 'window' ? (rm.narrow ? { x: rm.rect[0] + rm.rect[2] - 14, y: h0.seat.y, face: 'right' } : { x: h0.seat.x, y: top ? rm.rect[1] + 34 : rm.rect[1] + rm.rect[3] - 12, face: top ? 'back' : 'front' }) : {}), dlg: [['A', tint(W.staff.get(id), L[Math.floor(r() * L.length)])]] }); }
      }
    }
    const pick = (r, list, s, e, n) => { const c = list.filter(id => free(id, s, e)), out = []; while (c.length && out.length < n) out.push(c.splice(Math.floor(r() * c.length), 1)[0]); return out; };
    for (let slot = 0; slot < 144; slot++) { // 10분 칸마다 커피타임과 자리 잡담
      const r = rand('social', f.id, TL.day, slot), base = slot * 10, night = base < 340 || base > 1260, busy = base > 510 && base < 1150;
      if (pantry?.spots && !TL.soc && r() < (night ? 0.3 : busy ? 0.85 : 0.25)) { // 시뮬레이션 날에는 커피타임을 에이전트가 정한다
        const s = base + r() * 6, d = 6 + r() * 4, g = pick(r, ids, s, s + d, r() < 0.35 ? 3 : 2), T = night ? NIGHT : COFFEE, L = T[Math.floor(r() * T.length)], at = Math.floor(r() * 4);
        if (g.length > 1) g.forEach((id, i) => { const G = seatGroups(pantry, f.id), p = G[at % G.length][i]; put(id, { s, e: s + d, kind: 'coffee', me: String(i), dlg: L.map((t, k) => [String(k % 2), tint(W.staff.get(g[k % 2]), t)]), x: p.x, y: p.y, face: p.face, sit: p.sit }); });
      }
      for (const rm of f.rooms) {
        if (rm.type !== 'team' && rm.type !== 'board') continue;
        const v = rm.vibe || { chat: 0.2, lines: [] };
        for (let n = 0; n < Math.ceil(rm.seats.length / 10); n++) {
          if (r() > v.chat * (night ? 0.5 : busy ? 1 : 0.4)) continue;
          const s = base + r() * 6, d = 3 + r() * 2.5, a = Math.floor(r() * rm.seats.length), i = rm.seats[a], j = rm.seats[a + 1] || rm.seats[a - 1];
          if (!i || !j || !free(i.id, s, s + d) || !free(j.id, s, s + d)) continue;
          const own = v.lines.length && r() < 0.6;
          const L = own ? [v.lines[Math.floor(r() * v.lines.length)], REPLY[Math.floor(r() * REPLY.length)]] : (night ? NIGHT : SMALL)[Math.floor(r() * (night ? NIGHT : SMALL).length)];
          const dlg = L.map((t, k) => [String(k % 2), tint(W.staff.get((k % 2 ? j : i).id), t)]);
          put(i.id, { s, e: s + d, kind: 'chat', me: '0', dlg, x: j.x + (j.x > i.x ? -26 : 26), y: j.y + 9, face: j.x > i.x ? 'right' : 'left' });
          put(j.id, { s, e: s + d, kind: 'chatted', me: '1', dlg });
        }
      }
    }
  }
}

// 지금 이 사람이 말하는 줄. 대본을 구간 길이로 고르게 나눈다
export const PACE = { x: 1, w: 1 }; // 화면이 흐르는 빠르기(실시간 1). office.js 가 알려 준다
export const REPLAY = { at: null }; // 다시 보기 중인 날짜·시각·속도. 실시간을 누르기 전까지 건물과 층을 오가도 이어진다
export const TALK = new WeakMap(); // 대본 → 이야기를 꺼낸 시각. 다 모이기 전에는 Infinity 다. office.js 가 걸음을 보고 적는다
function lineOf(iv, dlg, T) {
  if (!dlg || !dlg.length) return null;
  const from = TALK.get(dlg) ?? iv.s; if (from > T) return null;
  // 한 마디는 실제 시간으로 4.5초쯤. 실시간에서 다음 말까지 몇 분씩 비지 않게 하고, 다 말하면 잠깐 쉬었다가 다시 나눈다
  const n = dlg.length, step = Math.min((iv.e - from) / n, 4.5 * PACE.x / 60), k = Math.floor(((T - from) % (step * n + 12 * PACE.x / 60)) / step);
  if (k >= n || k < 0) return null;
  const [who, text] = dlg[k];
  if (who === iv.me) return { text, k };
  if (who === '*' && iv.me !== 'A') return { text, k, all: true, quiet: +iv.me % 5 !== 0 };
  return null;
}

// 옥상에서 여는 행사의 무대는 잔디 마당의 위쪽 끝에 놓인다 (garden.js 의 무대 자리와 같다)
const roofY = r => { const q = r.spots?.parts?.yard; return q ? q[1] - r.rect[1] + Math.round(q[3] * (q[2] > q[3] * 1.5 ? .2 : .16)) - 46 : 0; };
// T 시각의 상태: {floor, x, y, sit, iv, fx, mood, filler, say, away, why}
export function stateAt(W, TL, id, T) {
  const s = W.staff.get(id), home = W.seatOf(id);
  if (!home) return null;
  const seat = home.seat;
  let iv = null, fx = null;
  for (const x of TL.by.get(id) || []) { if (x.s > T) break; if (T < x.e) { if (x.role === 'fx') fx = x; else iv = x; } }
  if (iv && iv.fx) fx = iv;
  if (seat.screen) return { floor: home.floor, x: seat.x, y: seat.y, screen: true, iv, on: !!iv || localHour(s, T) }; // 해외 사무소장: 화상 벽
  const pres = TL.pres.get(id), now = pres.find(([a, b]) => T >= a && T <= b);
  if (!now && !iv && s.tz_off != null) return { away: true, floor: home.floor, x: seat.x, y: seat.y, why: '현지 퇴근' };
  if (!now && !iv) {
    for (const [a, b] of pres) {
      const D = W.door(s);
      if (a > 0 && T >= a - walk() && T < a) return { floor: D.floor, x: D.lift[0], y: D.lift[1], from: D.gate, commute: 'in', f: (T - a + walk()) / walk(), seat: D.floor === home.floor ? [seat.x, seat.y] : null, why: '출근 중' };
      if (T > b && T <= b + walk()) return { floor: D.floor, x: D.gate[0], y: D.gate[1], from: D.floor === home.floor ? [seat.x, seat.y] : D.lift, commute: 'out', f: (T - b) / walk(), why: '퇴근' };
    }
    const N = s.nights || [], next = pres.find(([a]) => a > T);
    const off = (TL.att?.get(id) || []).find(e => e.kind === '연차' || (e.kind === '오전 반차') === !!next); // 왜 비었는지
    if (off && !(next && next[0] > 1200)) return { away: true, floor: home.floor, x: seat.x, y: seat.y, why: off.kind };
    return { away: true, floor: home.floor, x: seat.x, y: seat.y, why: next ? (next[0] > 1200 ? '야간조' : '출근 전') : N.includes(TL.wd - 2) ? '야간 근무 후 휴무' : '퇴근' };
  }
  if (s.guest && !iv) return { floor: home.floor, x: seat.x, y: seat.y, sit: false, why: '면접 대기' };
  const say = iv ? lineOf(iv, iv.ev.dlg, T) : fx ? lineOf(fx, fx.ev.dlg, T) : null;
  const at = (x, y, sit, floor, extra) => ({ floor: floor ?? home.floor, x, y, sit, iv, fx, say, mood: (iv && iv.mood) || (fx && fx.mood), ...extra });
  if (iv) {
    const r = iv.at && W.room.get(iv.at);
    switch (iv.role) {
      case 'work': return at(seat.x, seat.y, true, null, { type: true, tag: iv.ev.tag });
      case 'hold': return at(seat.x, seat.y, true, null, { hold: true });
      case 'listen': return at(seat.x, seat.y, true);
      case 'cheer': return at(seat.x, seat.y, false, null, { cheer: !!(say && say.all) });
      case 'stage': if (r) { const cx = r.rect[0] + r.rect[2] / 2, slot = r.rect[2] < 320 ? [-46, 46, 84, -84] : [-70, 70, 118, -118], ev = iv.ev, D = ev.dlg || [], n = ev.winners ?? 3;
        // 대본에서 '금상, 아무개' 하고 부르는 줄이 그 사람 차례다. 회장은 그 사람 앞으로 가서 상을 건넨다
        const calls = D.map((d, i) => /^(금상|은상|동상),/.test(d[1]) ? [i, ['금상', '은상', '동상'].indexOf(d[1].slice(0, 2))] : null).filter(Boolean), i0 = say ? D.findIndex(d => d[1] === say.text) : -1; if (i0 >= 0) ev._cur = i0;
        const cur = calls.filter(([i]) => i <= (ev._cur ?? -1)).at(-1), last = calls.at(-1), busy = cur && !((ev._cur ?? 0) > last[0] + 2) ? cur[1] : null;
        if (iv.k < 0) return at(busy != null && busy < n ? cx + slot[busy % 4] + (slot[busy % 4] < 0 ? 30 : -30) : cx, r.rect[1] + roofY(r) + (busy != null ? 84 : 78), false, W.roomFloor.get(r.id), { face: busy == null ? 'front' : slot[busy % 4] < 0 ? 'left' : 'right', award: busy != null && ev._cur === cur[0], talk: !!say && !say.all, why: '시상식', mood: 'smile' });
        return at(cx + slot[iv.k % 4], r.rect[1] + roofY(r) + 78, false, W.roomFloor.get(r.id), { face: 'front', award: calls.some(([i, w]) => w === iv.k && i < (ev._cur ?? -1)), talk: !!say && !say.all, cheer: !!(say && say.all) && iv.k !== busy, why: '시상식', mood: 'smile' }); } break;
      case 'crowd': if (r) { const cols = Math.max(4, Math.floor((r.rect[2] - 56) / 30)), row = Math.floor(iv.k / cols); return at(r.rect[0] + 34 + (iv.k % cols) * 30 + (row % 2) * 12, r.rect[1] + roofY(r) + 132 + row * Math.min(30, (r.rect[3] - roofY(r) - 150) / Math.max(1, Math.ceil((iv.of || 1) / cols) - 1 || 1)), false, W.roomFloor.get(r.id), { face: 'back', cheer: !!(say && say.all), why: '시상식', mood: 'smile' }); } break;
      case 'podium': if (r) return at(r.rect[0] + r.rect[2] / 2, r.rect[1] + r.rect[3] - 8, false, W.roomFloor.get(r.id), { talk: true, cheer: !say }); break;
      case 'tour': { const t = W.seatOf(iv.at); if (!t) break; return at(t.seat.x + [0, -24, 24, -48, 48][iv.k % 5], t.seat.y + 40, false, t.floor, { face: 'back', talk: !!say, mood: 'smile', why: '입사 인사 중' }); }
      case 'visit': {
        const t = W.seatOf(iv.at); if (!t) break;
        const side = (hash(id + iv.at) % 2) ? 1 : -1;
        return at(t.seat.x + side * 27, t.seat.y + 11, false, t.floor, { face: side > 0 ? 'left' : 'right', talk: !!say, hold: iv.ev.type === 'consult' && !say, why: '협의 중' });
      }
      case 'office': case 'queue': {
        const t = W.seatOf(iv.at); if (!t) break;
        const o = t.room;
        if (iv.role === 'office' && o.visit) return at(o.visit[0], o.visit[1], false, t.floor, { face: iv.fx ? 'front' : 'back', hold: !say, talk: !!say, why: '보고 중' });
        if (o.wait) { const p = o.wait[queueRank(TL, iv) % o.wait.length]; return at(p[0], p[1], true, t.floor, { chair: true, hold: true, why: '보고 대기' }); }
        return at(t.seat.x + 27, t.seat.y + 11, false, t.floor, { face: 'left', talk: !!say, why: '보고 중' });
      }
      case 'present': if (r?.spots?.presenter) return at(r.spots.presenter[0], r.spots.presenter[1], false, W.roomFloor.get(r.id), { face: 'right', point: true, why: '회의 중' }); break;
      case 'meet': if (r?.spots?.chairs) { const n = iv.chair - r.spots.chairs.length; // 의자가 모자라면 뒤쪽에 보조 의자를 한 줄 놓는다 (겹쳐 앉지 않는다)
        const extra = (iv.ev.with || []).length + (iv.ev.guests || []).length - r.spots.chairs.length, row = Math.min(6, extra - Math.floor(n / 6) * 6); // 보조 의자 줄은 방 가운데에 맞춘다
        if (n >= 0) return at(r.rect[0] + r.rect[2] / 2 + ((n % 6) - (row - 1) / 2) * 34, r.rect[1] + r.rect[3] - 44 - Math.floor(n / 6) * 30, true, W.roomFloor.get(r.id), { chair: true, face: 'back', why: '회의 중' });
        const c = r.spots.chairs[iv.chair]; return at(c[0], c[1], true, W.roomFloor.get(r.id), { chair: true, face: iv.chair % 2 && !say ? 'back' : 'front', why: '회의 중' }); } break;
      case 'gather': if (r) {
        const why = { lunch: '점심', dinner: '저녁 식사', coffee: '커피챗', rest: '휴게실' }[iv.ev.type], f = W.roomFloor.get(r.id);
        const G = seatGroups(r, f);
        if (G && iv.ev.type === 'rest') { const h = hash(iv.ev.actor), s = G[h % G.length][(h >>> 3) % 2]; return at(s.x, s.y, s.sit, f, { face: s.face, why, mood: 'smile' }); }
        if (iv.ev.type === 'rest' && r.spots?.view && hash(iv.ev.actor + iv.ev.t) % 2) { const p = r.spots.view[hash(iv.ev.t + iv.ev.actor) % r.spots.view.length]; return at(p[0], p[1], false, f, { face: 'back', why: '옥상정원' }); } // 난간 앞에서 도시를 본다
        if (iv.ev.type === 'rest') { const sp = r.spots?.stand || [], p = sp[hash(iv.ev.actor) % Math.max(1, sp.length)] || r.door; return at(p[0], p[1], true, f, { face: 'front', why: r.type === 'garden' ? '옥상정원' : why, mood: 'smile' }); }
        if (r.spots?.tables) { const tb = r.spots.tables[(iv.ev.table ?? hash(iv.ev.t + iv.ev.actor)) % r.spots.tables.length], ci = iv.k % tb.chairs.length, ch = tb.chairs[ci]; return at(ch[0], ch[1], true, f, { chair: true, cup: iv.ev.type === 'coffee', face: ci >= tb.chairs.length / 2 ? 'back' : 'front', talk: !!say, why }); }
        if (G) { const g = G[(iv.g ?? hash(iv.ev.t + iv.ev.actor)) % G.length], s = g[iv.k % g.length], more = Math.floor(iv.k / g.length); return at(s.x + more * 17, s.y + more * 9, more ? false : s.sit, f, { cup: true, talk: !!say, face: s.face, why }); } // 의자보다 사람이 많으면 옆에 선다 // 의자에 앉거나 탁자 옆에 선다
        const sp = r.spots?.stand || [], p = sp[hash(iv.ev.t + iv.ev.actor) % Math.max(1, sp.length)] || r.door;
        return at(p[0] + [-19, 19, 0, -19, 19][iv.k % 5], p[1] + (iv.k > 1 ? 34 : 0), false, f, { cup: true, talk: !!say, face: iv.k % 2 ? 'left' : 'right', why });
      } break;
      case 'lap': if (r?.spots?.chairs) { const c = r.spots.chairs[iv.chair % r.spots.chairs.length]; return at(c[0], c[1], true, W.roomFloor.get(r.id), { chair: true, lap: true, face: iv.chair % 2 ? 'back' : 'front', why: '빌린 방에서 근무' }); } break; // 공사하는 동안
      case 'room': if (r) { const sp = r.spots?.stand || r.seats || []; const p = sp[hash(id) % Math.max(1, sp.length)]; const px = p ? (p.x ?? p[0]) : r.door[0], py = p ? (p.y ?? p[1]) + 12 : r.door[1]; return at(px, py, false, W.roomFloor.get(r.id), { type: true, why: '자리 비움' }); } break;
    }
  }
  const b = !iv && (TL.fill.get(id) || []).find(x => T >= x.s && T < x.e);
  if (b) {
    const ln = lineOf(b, b.dlg, T), ex = { filler: b.kind, dlg: b.dlg, say: ln, face: b.face };
    if (b.kind === 'lunch' && b.floor) return at(b.x, b.y, true, b.floor, { chair: true, face: b.face, why: '점심' });
    if (b.kind === 'lunch') return { away: true, floor: home.floor, x: seat.x, y: seat.y, why: '점심 외출' };
    if (b.kind === 'chatted') return at(seat.x, seat.y, true, null, { ...ex, filler: 'chat' });
    if (b.kind === 'stretch') return at(seat.x, seat.y, false, null, { ...ex, cheer: true });
    if (b.kind === 'window') return at(b.x, b.y, false, null, { ...ex, cup: true, why: '자리 비움' });
    return at(b.x, b.y, !!b.sit, null, { ...ex, cup: b.kind === 'coffee', talk: b.kind === 'chat' && !!ln, inside: b.kind === 'wc' && !b.stand, ...(b.stand ? { face: 'back' } : {}), why: { coffee: '커피타임', wc: '자리 비움', chat: '옆자리' }[b.kind] });
  }
  return at(seat.x, seat.y, true, null, { type: hash(id + Math.floor(T / 7)) % 3 > 0 }); // 평소에는 자판을 두드리다 쉬다 한다
}

function queueRank(TL, iv) {
  let n = 0;
  for (const l of TL.by.values()) for (const x of l) if (x.role === 'queue' && x.at === iv.at && x.s < iv.s && x.e > iv.s) n++;
  return n;
}

function localHour(s, T) {
  const off = { '런던': -9, '파리': -8, '프랑크푸르트': -8, '뉴욕': -14, '싱가포르': -1, '하노이': -2, '베이징': -1, '도쿄': 0 };
  const k = Object.keys(off).find(c => s.title.startsWith(c)); if (!k) return false;
  const h = ((T / 60 + off[k]) % 24 + 24) % 24;
  return h >= 8 && h < 19;
}

// 빌딩 화면용: 층별 인원과 진행 업무
export function floorSummary(W, TL, T) {
  const out = new Map(W.floors.map(f => [f.id, { present: 0, tasks: [] }]));
  for (const id of W.staff.keys()) { if (W.staff.get(id).guest) continue;
    const st = stateAt(W, TL, id, T);
    if (!st || st.away) continue;
    if (st.screen) { if (st.on) out.get(st.floor).present++; } else out.get(st.floor).present++;
    if (st.iv && st.iv.bubble !== false && st.iv.ev.text) out.get(st.floor).tasks.push({ id, iv: st.iv });
  }
  return out;
}
