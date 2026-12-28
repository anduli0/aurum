// 이벤트 기록 → 직원별 시간 구간 → 임의의 시각 T에서 각 직원이 어디서 무엇을 하는지.
// 빌딩 화면(층별 인원·활동)과 층 내부(캐릭터 연출)가 같은 결과를 쓴다.
// 채움 행동(커피, 창밖, 잡담)은 직원 id와 시각으로 정해지는 고정 난수라 모든 방문자가 같은 장면을 본다.

export function hash(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
export function rand(...k) { let a = hash(k.join('|')); return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

export const mins = iso => { const m = iso.match(/T(\d\d):(\d\d)/); return +m[1] * 60 + +m[2]; };
export const hm = m => `${String(Math.floor(m / 60) % 24).padStart(2, '0')}:${String(Math.floor(m % 60)).padStart(2, '0')}`;

const DUR = { work_start: 15, work_done: 1, consult: 4, meeting: 20, report_queue: 3, report: 2, approve: 2, reject: 2,
  praise: 3, reprimand: 3, forecast_publish: 3, report_publish: 3, client_request: 5, alert: 3, promotion: 5, demotion: 5,
  coverage_add: 5, coverage_drop: 5 };

export function world(roster, floors) {
  const staff = new Map(roster.staff.map(s => [s.id, s]));
  const room = new Map(), roomFloor = new Map();
  for (const f of floors.floors) for (const r of f.rooms) { room.set(r.id, r); roomFloor.set(r.id, f.id); }
  const seatOf = id => { const s = staff.get(id); if (!s || !s.seat) return null; const r = room.get(s.seat[0]); return { room: r, seat: r.seats[s.seat[1]], floor: roomFloor.get(r.id) }; };
  return { staff, room, roomFloor, floors: floors.floors, seatOf };
}

// 이벤트 → 구간. who: 그 구간의 주인, role: 연출 종류
export function timeline(W, ev, day) {
  const by = new Map(), marks = [];
  const put = (id, iv) => { if (!W.staff.has(id)) return; if (!by.has(id)) by.set(id, []); by.get(id).push(iv); };
  for (const e of ev) {
    const s = mins(e.t), d = e.dur ?? DUR[e.type] ?? 3, base = { s, e: s + d, ev: e, demo: !!e.demo };
    const tgtRoom = W.room.has(e.target) ? e.target : null;
    switch (e.type) {
      case 'work_start': put(e.actor, { ...base, role: tgtRoom && tgtRoom !== W.staff.get(e.actor)?.room ? 'room' : 'work', at: tgtRoom }); break;
      case 'work_done': put(e.actor, { ...base, role: tgtRoom && tgtRoom !== W.staff.get(e.actor)?.room ? 'room' : 'hold', at: tgtRoom }); break;
      case 'consult': put(e.actor, { ...base, role: 'visit', at: e.target }); put(e.target, { ...base, role: 'listen', bubble: false }); break;
      case 'meeting': {
        put(e.actor, { ...base, role: 'present', at: e.target });
        (e.with || []).forEach((p, i) => put(p, { ...base, role: 'meet', at: e.target, chair: i, bubble: false }));
        break;
      }
      case 'report_queue': put(e.actor, { ...base, role: 'queue', at: e.target }); break;
      case 'report': put(e.actor, { ...base, role: 'office', at: e.target }); put(e.target, { ...base, role: 'listen', bubble: false }); break;
      case 'approve': case 'reject':
        put(e.actor, { ...base, role: 'listen', mood: e.type === 'reject' ? 'stern' : 'smile' });
        put(e.target, { ...base, role: 'fx', fx: e.type, bubble: false, mood: e.type === 'reject' ? 'sad' : 'smile' }); break;
      case 'praise': case 'reprimand':
        put(e.actor, { ...base, role: 'visit', at: e.target, mood: e.type === 'praise' ? 'smile' : 'stern' });
        put(e.target, { ...base, e: s + d + 2, role: 'fx', fx: e.type === 'praise' ? 'star' : 'sweat', bubble: false, mood: e.type === 'praise' ? 'smile' : 'sad' }); break;
      case 'forecast_publish': case 'report_publish': case 'client_request':
        marks.push({ ...base, kind: e.type, room: e.target });
        put(e.actor, { ...base, role: tgtRoom && tgtRoom !== W.staff.get(e.actor)?.room ? 'room' : 'work', at: tgtRoom }); break;
      case 'alert': put(e.actor, { ...base, role: 'fx', fx: 'sweat', mood: 'sad' }); break;
      case 'promotion': put(e.actor, { ...base, role: 'fx', fx: 'star', mood: 'smile' }); break;
      default: put(e.actor, { ...base, role: 'work' });
    }
  }
  for (const l of by.values()) l.sort((a, b) => a.s - b.s);
  const wd = new Date(day + 'T12:00:00+09:00').getUTCDay(); // 0=일
  return { by, marks, day, wd };
}

const WORK_FROM = 6 * 60, WORK_TO = 19 * 60;

export function presence(W, TL, id) {
  const s = W.staff.get(id), l = TL.by.get(id) || [], r = rand('pres', id, TL.day);
  if (TL.wd === 0) return null;
  if (TL.wd === 6) return l.length ? [l[0].s - 25, l[l.length - 1].e + 25] : null;
  const exec = ['회장', '부회장', 'C-Level'].includes(s.rank);
  const a = Math.min((exec ? 6 * 60 + 40 : WORK_FROM) + r() * 18, l.length ? l[0].s - 8 : 1e9);
  const b = Math.max(WORK_TO - 30 + r() * 80, l.length ? l[l.length - 1].e + 15 : 0);
  return [a, b];
}

// T 시각의 상태: {floor, x, y, sit, pose, iv, fx, mood, filler, away}
export function stateAt(W, TL, id, T) {
  const s = W.staff.get(id), home = W.seatOf(id);
  if (!home) return null;
  const l = TL.by.get(id) || [];
  let iv = null, fx = null;
  for (const x of l) {
    if (x.s > T) break;
    if (T < x.e) { if (x.role === 'fx') fx = x; else iv = x; }
  }
  const pres = presence(W, TL, id);
  const present = pres && T >= pres[0] && T <= pres[1];
  if (home.seat.screen) { // 해외 사무소장: 화상 벽
    return { floor: home.floor, x: home.seat.x, y: home.seat.y, screen: true, iv, on: !!iv || localHour(s, T) };
  }
  if (!present && !iv) return { away: true, floor: home.floor, x: home.seat.x, y: home.seat.y };
  const at = (x, y, sit, floor, extra) => ({ floor: floor ?? home.floor, x, y, sit, iv, fx, mood: (iv && iv.mood) || (fx && fx.mood), ...extra });
  const seat = home.seat;
  if (iv) {
    const r = iv.at && W.room.get(iv.at);
    switch (iv.role) {
      case 'work': return at(seat.x, seat.y, true, null, { type: true });
      case 'hold': return at(seat.x, seat.y, true, null, { hold: true });
      case 'listen': return at(seat.x, seat.y, true);
      case 'visit': {
        const t = W.seatOf(iv.at); if (!t) break;
        const side = (hash(id + iv.at) % 2) ? 1 : -1;
        return at(t.seat.x + side * 26, t.seat.y + 10, false, t.floor, { face: side > 0 ? 'left' : 'right' });
      }
      case 'office': case 'queue': {
        const t = W.seatOf(iv.at); if (!t) break;
        const o = t.room;
        if (iv.role === 'office' && o.visit) return at(o.visit[0], o.visit[1], false, t.floor, { face: 'back', hold: true });
        if (o.wait) {
          const q = (TL.by.get(id) ? queueRank(TL, iv) : 0) % o.wait.length;
          return at(o.wait[q][0], o.wait[q][1], true, t.floor, { chair: true, hold: true });
        }
        return at(t.seat.x + 26, t.seat.y + 10, false, t.floor);
      }
      case 'present': if (r?.spots?.presenter) return at(r.spots.presenter[0], r.spots.presenter[1], false, W.roomFloor.get(r.id), { face: 'right', talk: true }); break;
      case 'meet': if (r?.spots?.chairs) { const c = r.spots.chairs[iv.chair % r.spots.chairs.length]; return at(c[0], c[1], true, W.roomFloor.get(r.id), { chair: true, face: iv.chair % 2 ? 'back' : 'front' }); } break;
      case 'room': if (r) { const sp = r.spots?.stand || r.seats || []; const p = sp[hash(id) % Math.max(1, sp.length)]; const px = p ? (p.x ?? p[0]) : r.door[0], py = p ? (p.y ?? p[1]) + 12 : r.door[1]; return at(px, py, false, W.roomFloor.get(r.id), { type: true }); } break;
    }
  }
  const f = filler(W, TL, id, T, home);
  if (f) return at(f.x, f.y, false, f.floor, { filler: f.kind, face: f.face });
  return at(seat.x, seat.y, true);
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

function filler(W, TL, id, T, home) {
  const slot = Math.floor(T / 30), r = rand('fill', id, TL.day, slot);
  if (r() > 0.24) return null;
  const st = slot * 30 + r() * 18, d = 4 + r() * 5;
  if (T < st || T > st + d) return null;
  const l = TL.by.get(id) || [];
  if (l.some(x => x.s < st + d && x.e > st)) return null; // 업무가 우선
  const fl = W.floors.find(f => f.id === home.floor);
  const pantry = fl.rooms.find(x => x.type === 'pantry' || x.type === 'lounge');
  const k = r();
  if (home.room.type === 'office' || k < 0.35) { // 창밖 보기
    const rm = home.room, top = rm.row === 'top';
    return { kind: 'window', x: home.seat.x + (r() - 0.5) * 40, y: top ? rm.rect[1] + 30 : rm.rect[1] + rm.rect[3] - 14, floor: home.floor, face: top ? 'back' : 'front' };
  }
  if (k < 0.75 && pantry) {
    const sp = pantry.spots?.stand || [[pantry.door[0], pantry.door[1]]];
    const p = sp[Math.floor(r() * sp.length)];
    return { kind: 'coffee', x: p[0] + (r() - 0.5) * 12, y: p[1], floor: home.floor };
  }
  const seats = home.room.seats, i = seats.indexOf(home.seat), nb = seats[i + 1] || seats[i - 1];
  if (!nb) return null;
  return { kind: 'chat', x: nb.x + 24, y: nb.y + 10, floor: home.floor, face: 'left' };
}

// 빌딩 화면용: 층별 인원과 진행 업무
export function floorSummary(W, TL, T) {
  const out = new Map(W.floors.map(f => [f.id, { present: 0, tasks: [] }]));
  for (const id of W.staff.keys()) {
    const st = stateAt(W, TL, id, T);
    if (!st || st.away) continue;
    if (st.screen) { if (st.on) out.get(st.floor).present++; } else out.get(st.floor).present++;
    if (st.iv && st.iv.bubble !== false && st.iv.ev.text) out.get(st.floor).tasks.push({ id, iv: st.iv });
  }
  return out;
}
