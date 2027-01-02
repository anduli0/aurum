import { api, esc, h, md, onFresh, nowKst, todayKst, kstTime, tip, staff, staffAt, loadErr, openModal, openProfile, popover, face, nowLabel, temperOf, liveMood, fav, personCard, touch, dayPick , shortTitle, pager, monthGrid, months, skip5 } from './util.js';
import { TALK, REPLAY, world, timeline, stateAt, mins, hm, hash, PACE , guests } from './sim.js';
import { drawChar, drawEmote } from './chars.js';
import { decorate, cafe, props, banner, pottedPlant, teddy, bunny } from './decor.js';
import { loadWeather, wx, outfit } from './weather.js';
import { drawGarden, gardenLife, gardenStage } from './garden.js';
import { onSite, drawSite, withNew } from './works.js';
import { THEME, localize, FLOORPAT, floorPattern, ROOMLOOK, ROOMART, PANTRYLOOK, drawPantry } from './local.js';

let ORDER = ['RF', '13F', 'PH', '12F', '11F', '10F', '9F', '8F', '7F', '6F', '5F', 'F', '3F', '2F', '1F', 'B1', 'A4', 'A3', 'A2', 'A1'];
let CORR_MID = 370; // 복도 가운데 (층 자료에서 다시 읽는다)

// ---------- 정적 배경 ----------
const FLOOR_FILL = {
  team: ['#b78d5f', '#a87f53'], office: ['#7a5236', '#6e4a30'], meeting: ['#36424f', '#323d49'], board: ['#2b2f36', '#272b31'],
  pantry: ['#e7e0d2', '#cfc6b5'], lounge: ['#6e4f44', '#654840'], server: ['#23272d', '#1f2328'], library: ['#9b7550', '#8f6b48'],
  reception: ['#e9e3d8', '#dcd4c6'], hall: ['#2c3552', '#273049'], kitchen: ['#e9ecee', '#cfd6da'], video: ['#24282f', '#20242a'], wc: ['#dfe7ea', '#cddadf'], canteen: ['#d9c9a8', '#cbb991'], cafe: ['#c9a37a', '#b98f66'],
};
function rr(c, x, y, w, hh, r) { c.beginPath(); c.roundRect(x, y, w, hh, r); }

let GD = null; // 옥상정원을 그릴 조건: 공사 단계, 달, 시각, 날씨
let KEEPALL = false; // 한눈에 보기 상태로 층을 옮겼는가
window.addEventListener('hashchange', () => document.body.classList.remove('noscroll')); // 한눈에 보기에서 뒤로 가기로 나가면 스크롤 잠금이 남아 하단 메뉴가 떠올랐다
let BLOCK = []; // 말풍선과 이름표가 가리면 안 되는 자리 [x, y, w, h]: 방 명판, 팀 팻말, 현수막
let PK = 1; // 방 명판의 배율: 화면에서 13px쯤으로 읽히게 한다
let ZS = 1; // 방 안을 볼 때의 배율. 1보다 작으면 글씨를 그만큼 키워 그린다
let VIEW = null; // 지금 화면에 보이는 범위 [x0, y0, x1, y1]
let ROOMBOX = null; // 들어가 있는 방의 안쪽 [왼쪽, 위, 오른쪽, 아래]
let SIGNS = [], WAITS = []; // 방 명판과 팀 팻말: 바탕에 그린 뒤, 사람 위에 한 번 더 그려 머리나 가구에 가려지지 않게 한다
const drawSigns = c => { for (const g of SIGNS) { const [x, y, w, h] = g.box; c.fillStyle = '#17140f'; rr(c, x, y, w, h, g.r); c.fill(); c.strokeStyle = '#c9a24b'; c.lineWidth = g.lw; c.stroke(); for (const [f, col, s, tx, ty, al] of g.text) { c.font = f; c.fillStyle = col; c.textAlign = al; c.fillText(s, tx, ty); } } };
let SEE = null; // 지금 화면에 보이는 범위 (층 좌표)
let NOTEAM = null; // 들어가 있는 팀 구획: 팀 이름도 문 위에 적는다
let NOPLATE = null; // 들어가 있는 방: 방 이름은 문 위에 따로 적는다
let LOOK = null; // 지사 인테리어 (없으면 본사 기본)
// 지사의 드나드는 자리: 엘리베이터 대신 지구본을 걸어 둔다
function exitGlobe(c, x, y, r) {
  c.fillStyle = '#1f5f8f'; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); c.strokeStyle = '#e2c27a'; c.lineWidth = 2; c.stroke(); c.lineWidth = 1; c.strokeStyle = 'rgba(255,255,255,.55)';
  c.beginPath(); c.ellipse(x, y, r * .42, r, 0, 0, 7); c.stroke(); c.beginPath(); c.ellipse(x, y, r, r * .36, 0, 0, 7); c.stroke(); c.beginPath(); c.moveTo(x, y - r); c.lineTo(x, y + r); c.stroke();
}
// 세로 배치의 바탕: 왼쪽 세로 복도, 방 줄마다 가로 통로, 복도 위 끝에 엘리베이터, 아래 끝에 정문이나 건너가는 문
function spineBg(c, fl, sky) {
  const [sx, sw] = fl.spine, mx = sx + sw / 2, run = THEME[fl.id]?.runner || '#7a2a2f';
  c.fillStyle = '#ddd5c6'; c.fillRect(sx, 0, sw, fl.h); for (const y of fl.aisles) c.fillRect(sx, y - 23, fl.w - sx - 6, 46);
  c.strokeStyle = 'rgba(120,105,85,.18)'; c.lineWidth = 1; for (let y = 20; y < fl.h; y += 40) { c.beginPath(); c.moveTo(sx, y); c.lineTo(sx + sw, y); c.stroke(); }
  if (fl.hall) { // 로비 홀: 오른쪽 정문에서 왼쪽 엘리베이터까지 트인 대리석 바닥
    const [hy, hh] = fl.hall, gy = fl.gate[1], x1 = fl.w - 8;
    c.fillStyle = '#e8e0d0'; c.fillRect(sx, hy, x1 - sx, hh);
    c.strokeStyle = 'rgba(150,130,100,.28)'; c.lineWidth = .8; for (let k = -6; k < 20; k++) { c.save(); c.beginPath(); c.rect(sx, hy, x1 - sx, hh); c.clip(); c.beginPath(); c.moveTo(sx + k * 40, hy); c.lineTo(sx + k * 40 + hh, hy + hh); c.moveTo(sx + k * 40 + hh, hy); c.lineTo(sx + k * 40, hy + hh); c.stroke(); c.restore(); }
    c.fillStyle = run; c.fillRect(mx, gy - 18, x1 - mx, 36); c.strokeStyle = '#c9a24b'; c.lineWidth = 1.4; c.strokeRect(mx, gy - 17, x1 - mx, 34);
    const ax = (sx + x1) / 2 + 20; for (const [q, col] of [[44, '#c9a24b'], [41, '#14213d'], [34, '#c9a24b'], [32.5, '#14213d']]) { c.fillStyle = col; c.beginPath(); c.arc(ax, gy, q, 0, 7); c.fill(); } // 바닥 문장
    c.fillStyle = '#e2c27a'; c.font = '700 40px "Cormorant Garamond", serif'; c.textAlign = 'center'; c.fillText('A', ax, gy + 13);
    for (const px of [130, 220, x1 - 150, x1 - 60]) for (const py of [hy + 26, hy + hh - 30]) { c.fillStyle = 'rgba(60,45,25,.18)'; c.beginPath(); c.ellipse(px + 4, py + 5, 13, 11, 0, 0, 7); c.fill(); c.fillStyle = '#f6f1e6'; c.beginPath(); c.arc(px, py, 11, 0, 7); c.fill(); c.strokeStyle = '#c9a24b'; c.lineWidth = 1.6; c.stroke(); } // 기둥
    for (const py of [hy + 26, hy + hh - 30]) pottedPlant(c, x1 - 105, py + 6);
    c.fillStyle = '#17140f'; c.fillRect(x1 - 9, gy - 50, 13, 100); c.fillStyle = sky; c.fillRect(x1 - 6, gy - 46, 7, 45); c.fillRect(x1 - 6, gy + 1, 7, 45); // 오른쪽 벽의 유리문
    c.strokeStyle = '#c9a24b'; c.lineWidth = 1.4; c.strokeRect(x1 - 9, gy - 50, 13, 100);
    const gn = fl.id === 'A1' ? '연구소 정문' : '정문'; c.font = '700 12px "Pretendard Variable"'; const gw = c.measureText(gn).width + 16; c.fillStyle = '#17140f'; rr(c, x1 - gw - 14, gy - 48, gw, 19, 3); c.fill(); c.fillStyle = '#e2c27a'; c.fillText(gn, x1 - 14 - gw / 2, gy - 34);
  }
  for (const [col, d] of [['#c9a24b', 1], [run, 0]]) { c.fillStyle = col; c.fillRect(mx - 8 - d, 70, 16 + d * 2, fl.h - 70); for (const y of fl.aisles) c.fillRect(mx, y - 8 - d, fl.w - mx - 16 + d, 16 + d * 2); }
  c.fillStyle = '#3a3128'; c.fillRect(0, 0, fl.w, 70); // 엘리베이터 홀
  if (fl.branch) exitGlobe(c, mx, 36, 25); else {
  c.fillStyle = '#6e5527'; rr(c, mx - 31, 3, 62, 67, 4); c.fill(); c.fillStyle = '#d2ad5c'; rr(c, mx - 28, 25, 27, 45, 2); c.fill(); rr(c, mx + 1, 25, 27, 45, 2); c.fill(); c.fillStyle = '#8e6f33'; c.fillRect(mx - 1, 25, 2, 45);
  c.fillStyle = '#17140f'; rr(c, mx - 28, 5, 56, 18, 3); c.fill(); c.fillStyle = '#ffb35c'; c.font = '700 14px "Pretendard Variable"'; c.textAlign = 'center'; c.fillText(fl.id, mx, 19); }
  c.fillStyle = '#e2c27a'; c.font = '700 13px "Pretendard Variable"'; c.textAlign = 'left'; c.fillText(fl.name, sx + sw + 14, 30); c.font = '500 9.4px "Pretendard Variable"'; c.fillStyle = '#b9ad97'; c.fillText(fl.branch ? '◀ 지구본: 누르면 다른 지사로' : '◀ 엘리베이터: 누르면 다른 층으로', sx + sw + 14, 49);
  const p = fl.bridge; if (!p) return;
  c.fillStyle = '#17140f'; rr(c, sx - 2, p[1] - 22, sw + 4, 50, 4); c.fill(); c.strokeStyle = fl.id[0] === 'A' ? '#8fb3a0' : '#c9a24b'; c.lineWidth = 2; c.stroke();
  c.fillStyle = sky; c.fillRect(sx + 4, p[1] - 4, sw / 2 - 6, 26); c.fillRect(mx + 2, p[1] - 4, sw / 2 - 6, 26);
  c.font = '700 8.6px "Pretendard Variable"'; c.textAlign = 'center'; c.fillStyle = '#e2c27a'; c.fillText(fl.id === '3F' ? '연구소로' : '본사로', mx, p[1] - 10);
}
function paintBackground(fl, hour, books, w) {
  SIGNS = []; WAITS = []; LOOK = THEME[fl.id] || null; BLOCK = fl.spine ? [[0, 0, fl.w, 70]] : [];
  const cv = document.createElement('canvas'), dpr = 2;
  cv.width = fl.w * dpr; cv.height = fl.h * dpr;
  const c = cv.getContext('2d'); c.scale(dpr, dpr);
  const night = hour < 6 || hour >= 19;
  c.fillStyle = '#2a241d'; c.fillRect(0, 0, fl.w, fl.h);
  if (fl.open) { for (const r of fl.rooms) drawGarden(c, r, GD); return cv; } // 옥상: 벽도 복도도 없다
  if (fl.spine) spineBg(c, fl, night ? '#1d2840' : hour < 8 ? '#e7b48e' : hour < 17 ? '#a9cbe2' : '#e59a6e'); else {
  // 바깥 창 (위쪽 외벽)
  c.fillStyle = '#e9e1d2'; c.fillRect(0, 0, fl.w, 20);
  const skyc = night ? '#1d2840' : hour < 8 ? '#e7b48e' : hour < 17 ? '#a9cbe2' : '#e59a6e';
  for (let x = 96; x < fl.w - 20; x += 46) {
    c.fillStyle = skyc; c.fillRect(x, 4, 38, 11);
    if (w && (w.kind === 'cloudy' || w.wet || w.kind === 'fog')) { c.fillStyle = 'rgba(120,126,136,.45)'; c.fillRect(x, 4, 38, 11); } // 흐린 날 창
    if (w?.kind === 'rain') { c.strokeStyle = 'rgba(220,235,250,.8)'; c.lineWidth = .6; for (let k = 0; k < 4; k++) { c.beginPath(); c.moveTo(x + 5 + k * 9, 5); c.lineTo(x + 2 + k * 9, 14); c.stroke(); } }
    else if (w?.kind === 'snow') { c.fillStyle = '#fff'; for (let k = 0; k < 5; k++) { c.beginPath(); c.arc(x + 4 + k * 7.5, 6 + (k * 5) % 8, .9, 0, 7); c.fill(); } }
    else { c.fillStyle = 'rgba(255,255,255,.35)'; c.fillRect(x + 4, 6, 10, 2); }
  }
  // 복도: 대리석과 금색 러너
  const [cy, ch] = fl.corridor;
  c.fillStyle = '#ddd5c6'; c.fillRect(80, cy, fl.w - 80, ch);
  c.strokeStyle = 'rgba(120,105,85,.18)'; c.lineWidth = 1;
  for (let x = 80; x < fl.w; x += 40) { c.beginPath(); c.moveTo(x, cy); c.lineTo(x, cy + ch); c.stroke(); }
  c.fillStyle = THEME[fl.id]?.runner || '#7a2a2f'; c.fillRect(80, cy + ch / 2 - 9, fl.w - 80, 18);
  c.strokeStyle = '#c9a24b'; c.lineWidth = 1; c.strokeRect(80.5, cy + ch / 2 - 8.5, fl.w - 81, 17);
  // 엘리베이터
  c.fillStyle = '#3a3128'; c.fillRect(0, cy - 44, 80, ch + 84);
  if (fl.branch) { exitGlobe(c, 40, cy + ch / 2, 28); c.fillStyle = '#e2c27a'; c.textAlign = 'center'; c.font = '700 10.5px "Pretendard Variable"'; c.fillText('다른 지사', 40, cy + ch + 32); } else {
  c.fillStyle = '#6e5527'; rr(c, 3, cy - 18, 74, ch + 36, 3); c.fill(); c.fillStyle = '#d2ad5c'; rr(c, 6, cy - 15, 33, ch + 30, 2); c.fill(); rr(c, 41, cy - 15, 33, ch + 30, 2); c.fill();
  c.fillStyle = '#8e6f33'; c.fillRect(39, cy - 15, 2, ch + 30);
  c.fillStyle = '#17140f'; rr(c, 6, cy - 42, 68, 21, 3); c.fill();
  c.fillStyle = '#ffb35c'; c.font = '700 15px "Pretendard Variable"'; c.textAlign = 'center'; c.fillText(fl.id, 40, cy - 26.5);
  c.fillStyle = '#e2c27a'; c.font = '700 10.5px "Pretendard Variable"'; c.fillText('엘리베이터', 40, cy + ch + 32); }
  if (fl.id === '1F') { // 정문과 사훈
    c.fillStyle = '#17140f'; rr(c, fl.w - 74, cy - 44, 70, ch + 60, 4); c.fill(); c.strokeStyle = '#c9a24b'; c.lineWidth = 2; c.stroke();
    c.fillStyle = skyc; c.fillRect(fl.w - 66, cy - 8, 25, ch + 16); c.fillRect(fl.w - 38, cy - 8, 25, ch + 16); c.fillStyle = '#c9a24b'; c.fillRect(fl.w - 44, cy + 24, 2, 18); c.fillRect(fl.w - 37, cy + 24, 2, 18);
    c.font = '500 12.1px "Pretendard Variable"'; c.textAlign = 'center'; c.fillStyle = '#e2c27a'; c.fillText('A U R U M', fl.w - 39, cy - 28); c.font = '700 8.2px "Pretendard Variable"'; c.fillText('시험을 거친 금만', fl.w - 39, cy - 16);
  }  if (fl.id === '3F' || fl.id === 'A3') { // 구름다리 문: 본관 3F와 연구소 A3를 잇는다. 누르면 건너간다
    c.fillStyle = '#bcd6e6'; rr(c, fl.w - 34, cy - 4, 28, ch + 8, 3); c.fill(); c.strokeStyle = '#c9a24b'; c.lineWidth = 1.6; c.stroke();
    c.fillStyle = '#c9a24b'; c.fillRect(fl.w - 21, cy - 4, 2, ch + 8);
    c.font = '700 8.8px "Pretendard Variable"'; c.textAlign = 'center'; c.fillStyle = '#5a4a2a'; c.fillText(fl.id === '3F' ? '연구소 →' : '← 본사', fl.w - 20, cy - 8);
  }
  if (fl.id === 'A1') { // 연구소 정문: 본사 로비를 거치지 않고 드나든다
    c.fillStyle = '#17140f'; rr(c, fl.w - 74, cy - 44, 70, ch + 60, 4); c.fill(); c.strokeStyle = '#8fb3a0'; c.lineWidth = 2; c.stroke();
    c.fillStyle = skyc; c.fillRect(fl.w - 66, cy - 8, 25, ch + 16); c.fillRect(fl.w - 38, cy - 8, 25, ch + 16);
    c.font = '700 9.4px "Pretendard Variable"'; c.textAlign = 'center'; c.fillStyle = '#cfe3d6'; c.fillText('연구소 정문', fl.w - 39, cy - 24);
  }
  }

  for (const r of fl.rooms) paintRoom(c, r, fl, books);
  for (const r of fl.rooms) { props(c, r); const bn = banner(c, r, fl); if (bn) BLOCK.push(bn); }
  localize(c, fl);
  for (const [wx, wy] of WAITS) if (!SIGNS.some(({ box: [x, y, w2, h2] }) => wx + 11 > x && wx - 11 < x + w2 && wy + 6 > y && wy - 12 < y + h2)) { c.fillStyle = '#7a2a2f'; rr(c, wx - 8, wy - 9, 16, 12, 4); c.fill(); } // 보고를 기다리는 의자. 명판 자리는 비운다
  return cv;
}

function plank(c, x, y, w, hh, [a, b], vertical) {
  c.fillStyle = a; c.fillRect(x, y, w, hh);
  c.fillStyle = b;
  for (let i = 0, yy = y; yy < y + hh; yy += 14, i++) { c.fillRect(x, yy, w, 1); for (let xx = x + (i % 2) * 30; xx < x + w; xx += 60) c.fillRect(xx, yy, 1, 14); }
}

function paintRoom(c, r, fl, books) {
  const [x, y, w, hh] = r.rect, RL = ROOMLOOK[r.id], pal = RL?.pal || (r.type === 'pantry' && PANTRYLOOK[fl.id]) || THEME[fl.id]?.[r.type] || FLOOR_FILL[r.type] || FLOOR_FILL.team;
  const fp = RL?.pat || FLOORPAT[fl.id]?.[r.type];
  if (fp) floorPattern(c, fp, x, y, w, hh, pal); // 지사: 나라마다 다른 바닥재
  else if (r.type === 'pantry' || r.type === 'reception' || r.type === 'wc' || r.type === 'canteen' || r.type === 'cafe' || r.type === 'kitchen') {
    for (let i = 0; i * 20 < w; i++) for (let j = 0; j * 20 < hh; j++) { c.fillStyle = (i + j) % 2 ? pal[0] : pal[1]; c.fillRect(x + i * 20, y + j * 20, Math.min(20, w - i * 20), Math.min(20, hh - j * 20)); }
  } else if (r.type === 'meeting' || r.type === 'lounge') {
    c.fillStyle = pal[0]; c.fillRect(x, y, w, hh);
    c.fillStyle = pal[1]; for (let i = 0; i < w; i += 12) for (let j = 0; j < hh; j += 12) if ((i + j) % 24 === 0) c.fillRect(x + i + 5, y + j + 5, 2, 2);
  } else plank(c, x, y, w, hh, pal);
  decorate(c, r);
  // 벽
  c.strokeStyle = LOOK?.wall || '#efe8da'; c.lineWidth = 6; c.strokeRect(x, y, w, hh);
  c.strokeStyle = '#b9ad97'; c.lineWidth = 1; c.strokeRect(x - 3, y - 3, w + 6, hh + 6);
  // 문
  const [dx, dy] = r.door, top = r.row === 'top';
  if (r.side) { const k = Math.min(1.5, PK); c.fillStyle = pal[0]; c.fillRect(dx + (r.side < 0 ? -14 : -4), dy - 20 * k, 18, 40 * k); c.fillStyle = '#cdbb98'; c.fillRect(dx + (r.side < 0 ? -11 : 1), dy - 18 * k, 10, 36 * k); c.fillStyle = '#8b2c32'; c.fillRect(dx + (r.side < 0 ? -9.5 : 2.5), dy - 16 * k, 7, 32 * k); c.fillStyle = '#e2c27a'; c.beginPath(); c.arc(dx + (r.side < 0 ? -6 : 6), dy + 9 * k, 1.8 * k, 0, 7); c.fill(); } // 비서실과 통하는 옆문
  else { const k = Math.min(1.7, PK), dw = 22 * k, dh = 9 * k, y0 = top ? dy + 1 : dy - 1 - dh; // 문틀, 문짝, 손잡이
    c.fillStyle = pal[0]; c.fillRect(dx - dw - 3, dy - 5, dw * 2 + 6, 10);
    c.fillStyle = '#cdbb98'; rr(c, dx - dw - 2, y0 - 1.5, dw * 2 + 4, dh + 3, 2); c.fill(); c.fillStyle = '#8b2c32'; rr(c, dx - dw, y0, dw * 2, dh, 1.5); c.fill();
    c.strokeStyle = 'rgba(255,255,255,.3)'; c.lineWidth = .8; c.strokeRect(dx - dw + 3, y0 + 2, dw - 5, dh - 4); c.strokeRect(dx + 2, y0 + 2, dw - 5, dh - 4); c.fillStyle = '#e2c27a'; c.beginPath(); c.arc(dx + dw - 5, y0 + dh / 2, 1.6 * k, 0, 7); c.fill(); }
  // 명판
  c.font = `600 ${10.5 * PK}px "Pretendard Variable"`; c.textAlign = 'center';
  const nm = r.type === 'wc' && PK > 1.2 ? (r.gender === 'm' ? '남자' : '여자') : r.name, tw = c.measureText(nm).width + 14 * PK, ph = 14 * PK;
  if (r.id !== NOPLATE && r.type !== 'wc') { const px = Math.max(x + tw / 2 - 4, Math.min(x + w - tw / 2 + 4, r.side ? x + w / 2 : dx)), py = r.side ? (top ? y + hh + 10 : y - 10 - ph) : top ? dy + 10 : dy - 10 - ph; // 옆문 방은 명판을 방 안 위쪽에
    BLOCK.push([px - tw / 2, py, tw, ph]);
    c.fillStyle = '#17140f'; rr(c, px - tw / 2, py, tw, ph, 2 * PK); c.fill();
    c.strokeStyle = '#c9a24b'; c.lineWidth = 0.7 * PK; c.stroke();
    c.fillStyle = '#e2c27a'; c.fillText(nm, px, py + 10.5 * PK);
    SIGNS.push({ box: [px - tw / 2, py, tw, ph], r: 2 * PK, lw: .7 * PK, text: [[c.font, '#e2c27a', nm, px, py + 10.5 * PK, 'center']] });
  }
  const cx = x + w / 2, cyy = y + hh / 2;
  // 화분
  const plant = (px, py) => pottedPlant(c, px, py + 2, hash(r.id + px) % 3);
  switch (r.type) {
    case 'office': {
      if (r.id === 'chair_office' || r.id === 'vc_office' && r.narrow) { grandOffice(c, r, plant); break; }
      c.fillStyle = '#244a3c'; rr(c, cx - 80, cyy - 36, 160, Math.min(128, hh / 2 + 26), 4); c.fill(); c.strokeStyle = '#c9a24b'; c.lineWidth = 1; c.strokeRect(cx - 74, cyy - 30, 148, Math.min(116, hh / 2 + 14));
      c.fillStyle = '#4b3424'; c.fillRect(x + 12, y + 8, w - 24, 14); // 책장
      for (let i = x + 16; i < x + w - 16; i += 6) { c.fillStyle = ['#7a2a2f', '#244a3c', '#c9a24b', '#2c3a55', '#d8cdb5'][hash(r.id + i) % 5]; c.fillRect(i, y + 10, 4, 10); }
      plant(x + 18, y + hh - 14); plant(x + w - 18, y + hh - 14);
      break;
    }
    case 'meeting': case 'board': {
      const sp = r.spots; if (!sp) break;
      const [tx, ty, tw2, th] = sp.table;
      c.fillStyle = 'rgba(0,0,0,.25)'; rr(c, tx + 3, ty + 5, tw2, th, 18); c.fill();
      c.fillStyle = LOOK?.table[0] || '#5a3c27'; rr(c, tx, ty, tw2, th, 18); c.fill(); c.fillStyle = LOOK?.table[1] || '#6e4a30'; rr(c, tx + 4, ty + 3, tw2 - 8, th - 10, 14); c.fill();
      c.strokeStyle = '#c9a24b'; c.lineWidth = 0.6; rr(c, tx + 4, ty + 3, tw2 - 8, th - 10, 14); c.stroke();
      const [sx, sy, sw, sh] = sp.screen; c.fillStyle = '#111'; c.fillRect(sx, sy, sw, sh);
      plant(x + w - 16, y + 24);
      break;
    }
    case 'pantry': {
      if (PANTRYLOOK[fl.id]) { drawPantry(c, fl.id, r.rect); break; } // 지사는 나라마다 다른 탕비실
      c.fillStyle = LOOK?.table[0] || '#5a4636'; c.fillRect(x + 10, y + 10, w - 20, 22); // 조리대: 지사 목재색 c.fillStyle = '#efe8da'; c.fillRect(x + 10, y + 10, w - 20, 4);
      c.fillStyle = '#2b2b2b'; rr(c, x + 24, y + 2, 20, 24, 3); c.fill(); c.fillStyle = '#c9a24b'; c.fillRect(x + 30, y + 16, 8, 2); // 커피 머신
      c.fillStyle = '#d6d6d6'; rr(c, x + w - 40, y + 2, 24, 30, 2); c.fill();
      cafe(c, r.rect);
      plant(x + 18, y + hh - 12);
      break;
    }
    case 'lounge': {
      const sy0 = r.row === 'bot' ? y + hh - 80 : y + 40; // 문이 위에 있으면 소파는 안쪽에
      for (const [sx, sy] of r.id === 'rest_12' || w >= 320 ? [[x + 30, sy0], [x + w / 2 - 40, sy0], [x + w - 110, sy0]] : w < 240 ? [[x + w / 2 - 40, sy0]] : [[x + 30, sy0], [x + w - 110, sy0]]) { // 좁은 방은 소파를 줄인다
        c.fillStyle = RL?.sofa?.[0] || LOOK?.sofa[0] || '#7a2a2f'; rr(c, sx, sy, 80, 26, 8); c.fill(); c.fillStyle = RL?.sofa?.[1] || LOOK?.sofa[1] || '#93373d'; rr(c, sx + 4, sy + 4, 72, 12, 5); c.fill();
      }
      c.fillStyle = RL?.rug || LOOK?.rug || '#c9a24b'; { const ry = r.row === 'bot' ? Math.min(cyy + 30, sy0 - 34) : cyy + 30; c.beginPath(); c.ellipse(cx, ry, 40, 14, 0, 0, 7); c.fill(); c.fillStyle = '#efe8da'; c.beginPath(); c.ellipse(cx, ry - 2, 36, 11, 0, 0, 7); c.fill(); }
      plant(x + 16, y + hh - 12); plant(x + w - 16, y + hh - 12);
      break;
    }
    case 'hall': { // 행사장: 뒷벽의 현수막, 단상과 연단, 객석 쪽 조명
      c.fillStyle = '#17223d'; rr(c, x + 24, y + 8, w - 48, 30, 3); c.fill(); c.strokeStyle = '#c9a24b'; c.lineWidth = 1.2; c.stroke();
      c.fillStyle = '#e2c27a'; c.font = '700 15px "Cormorant Garamond", serif'; c.textAlign = 'center'; c.fillText('A U R U M   H A L L', cx, y + 28);
      c.fillStyle = 'rgba(0,0,0,.28)'; c.fillRect(x + 26, y + 92, w - 52, 5); c.fillStyle = '#7a2a2f'; rr(c, x + 26, y + 44, w - 52, 50, 3); c.fill(); c.fillStyle = '#93373d'; c.fillRect(x + 26, y + 44, w - 52, 5); // 단상
      c.fillStyle = '#c9a24b'; for (let i = x + 40; i < x + w - 40; i += 26) c.fillRect(i, y + 92, 12, 1.6);
      c.fillStyle = '#4b3424'; rr(c, cx - 11, y + 80, 22, 13, 2); c.fill(); c.fillStyle = '#c9a24b'; c.fillRect(cx - 8, y + 83, 16, 2); // 연단
      for (const k of [-1, 1]) { const g = c.createRadialGradient(cx + k * 110, y + 60, 4, cx + k * 110, y + 60, 90); g.addColorStop(0, 'rgba(255,236,170,.22)'); g.addColorStop(1, 'rgba(255,236,170,0)'); c.fillStyle = g; c.fillRect(x + 6, y + 6, w - 12, 150); }
      if (w > 800) for (let ry = y + 118; ry < y + hh - 14; ry += 22) for (let sx = x + 60; sx < x + w - 60; sx += 20) { if (Math.abs(sx - cx) < 22 || Math.abs(Math.abs(sx - cx) - w / 4) < 14) continue; c.fillStyle = '#5a1f24'; rr(c, sx, ry, 15, 12, 3); c.fill(); c.fillStyle = '#7a2a2f'; c.fillRect(sx + 2, ry + 2, 11, 5); } // 강당의 객석: 가운데와 양옆에 통로
      for (const k of [-1, 1]) { c.fillStyle = '#f4ecd6'; c.beginPath(); c.arc(cx + k * (w / 2 - 44), y + 62, 9, 0, 7); c.fill(); c.fillStyle = '#3d7448'; c.beginPath(); c.arc(cx + k * (w / 2 - 44), y + 56, 7, 0, 7); c.fill(); } // 꽃
      break;
    }
    case 'store': { // 자재실: 철제 선반에 상자, 바닥에 팔레트와 손수레
      for (let s = 0; s < 2; s++) { const sy = y + 16 + s * 62;
        c.fillStyle = '#5b6472'; c.fillRect(x + 12, sy, w - 24, 3); c.fillRect(x + 12, sy + 44, w - 24, 3); c.fillRect(x + 12, sy, 3, 50); c.fillRect(x + w - 15, sy, 3, 50); c.fillRect(x + w / 2 - 1, sy, 3, 50);
        for (let i = x + 18; i < x + w - 40; i += 30) { const bh = 22 + hash(i + 'b' + s) % 14, bw = 22 + hash(i + 'w' + s) % 5; c.fillStyle = ['#b98d5a', '#a67c4d', '#c79d68'][hash(i + 'c' + s) % 3]; c.fillRect(i, sy + 44 - bh, bw, bh); c.fillStyle = 'rgba(60,40,20,.35)'; c.fillRect(i + bw / 2 - 2, sy + 44 - bh, 4, bh); c.fillStyle = '#f1ead9'; c.fillRect(i + 3, sy + 44 - bh + 5, 8, 5); } }
      c.fillStyle = '#8a6a43'; c.fillRect(x + 16, y + hh - 34, 54, 6); c.fillStyle = '#b98d5a'; c.fillRect(x + 20, y + hh - 58, 22, 24); c.fillRect(x + 44, y + hh - 52, 22, 18); c.fillStyle = '#c79d68'; c.fillRect(x + 30, y + hh - 76, 22, 18); // 팔레트에 쌓은 상자
      c.strokeStyle = '#2f6fb3'; c.lineWidth = 2.4; c.beginPath(); c.moveTo(x + w - 44, y + hh - 70); c.lineTo(x + w - 44, y + hh - 22); c.lineTo(x + w - 20, y + hh - 22); c.stroke(); c.fillStyle = '#22262d'; c.beginPath(); c.arc(x + w - 40, y + hh - 18, 4.5, 0, 7); c.fill(); // 손수레
      break;
    }
    case 'server': {
      for (let i = 0; i < Math.floor((w - 40) / 46); i++) for (let j = 0; j < 2; j++) {
        const rx = x + 24 + i * 46, ry = y + 34 + j * 100;
        c.fillStyle = '#14181e'; rr(c, rx, ry, 34, 70, 2); c.fill(); c.strokeStyle = '#3a4250'; c.stroke();
        for (let k = 0; k < 7; k++) { c.fillStyle = '#262c35'; c.fillRect(rx + 4, ry + 6 + k * 9, 26, 6); }
      }
      break;
    }
    case 'library': {
      if (ROOMART[r.id]) { ROOMART[r.id](c, x, y, w, hh); break; }
      for (let s = 0; s < 3; s++) {
        const sy = y + 20 + s * 52; c.fillStyle = '#4b3424'; c.fillRect(x + 20, sy, w - 40, 36);
        for (let i = x + 24; i < x + w - 24; i += 7) { c.fillStyle = ['#7a2a2f', '#244a3c', '#2c3a55', '#d8cdb5', '#5a4636'][hash(i + 's' + s) % 5]; c.fillRect(i, sy + 6 + hash(i + 'h' + s) % 6, 5, 30 - hash(i + 'h' + s) % 6); }
      }
      c.fillStyle = '#5a3c27'; rr(c, cx - 60, y + hh - 60, 120, 30, 4); c.fill();
      break;
    }
    case 'reception': {
      if (ROOMART[r.id]) { ROOMART[r.id](c, x, y, w, hh); plant(x + 18, y + hh - 12); plant(x + w - 18, y + hh - 12); break; }
      c.fillStyle = '#17140f'; rr(c, cx - 80, cyy - 10, 160, 34, 16); c.fill(); c.strokeStyle = '#c9a24b'; c.lineWidth = 2; c.stroke();
      c.fillStyle = '#e2c27a'; c.font = '500 11px "Pretendard Variable"'; c.fillText('A U R U M', cx, cyy + 18);
      c.fillStyle = '#f3c3c8'; c.beginPath(); c.arc(cx + 60, cyy - 18, 7, 0, 7); c.fill();
      plant(x + 18, y + 30); plant(x + w - 18, y + 30);
      break;
    }
    case 'kitchen': { // 주방: 후드와 화구, 조리대, 냉장고, 배식구
      c.fillStyle = '#9aa3ab'; rr(c, x + 12, y + 8, w - 24, 16, 3); c.fill(); c.fillStyle = '#7d868e'; c.fillRect(x + 12, y + 20, w - 24, 4); // 후드
      c.fillStyle = '#2b2f33'; rr(c, x + 14, y + 34, w - 66, 26, 3); c.fill(); for (let i = 0; i * 30 < w - 96; i++) { c.strokeStyle = '#8b949c'; c.lineWidth = 1.4; c.beginPath(); c.arc(x + 30 + i * 30, y + 47, 8, 0, 7); c.stroke(); c.fillStyle = i % 2 ? '#ff8a3c' : '#3b6fd8'; c.beginPath(); c.arc(x + 30 + i * 30, y + 47, 2.6, 0, 7); c.fill(); } // 화구
      c.fillStyle = '#dfe4e8'; rr(c, x + w - 46, y + 30, 32, 52, 3); c.fill(); c.strokeStyle = '#aab2b9'; c.lineWidth = 1; c.strokeRect(x + w - 45.5, y + 30.5, 31, 51); c.beginPath(); c.moveTo(x + w - 46, y + 52); c.lineTo(x + w - 14, y + 52); c.stroke(); // 냉장고
      c.fillStyle = '#c7ced3'; rr(c, x + 14, y + hh - 92, w - 28, 20, 3); c.fill(); c.fillStyle = '#eef1f3'; c.fillRect(x + 14, y + hh - 92, w - 28, 5); // 조리대
      for (let i = 0; i < 4; i++) { c.fillStyle = ['#d9553a', '#7bb36a', '#e8c14e', '#f4f1ea'][i]; c.beginPath(); c.arc(x + 30 + i * 22, y + hh - 80, 5, 0, 7); c.fill(); }
{ const hy = y + hh / 2 - 44, hh2 = 88; // 배식구: 구내식당 쪽 벽을 뚫어 낸 창. 조리한 음식이 이리로 나간다
        c.fillStyle = '#f4efe4'; c.fillRect(x - 15, hy, 22, hh2); c.fillStyle = '#6e4a30'; rr(c, x - 20, hy - 4, 32, 6, 2); c.fill(); rr(c, x - 20, hy + hh2 - 2, 32, 6, 2); c.fill();
        c.fillStyle = '#b9c2c9'; rr(c, x - 22, hy + 4, 36, hh2 - 8, 3); c.fill(); c.fillStyle = '#e9edf0'; rr(c, x - 20, hy + 6, 32, hh2 - 12, 2); c.fill(); // 스테인리스 배식대
        for (let i = 0; i < 3; i++) { c.fillStyle = '#fff'; c.beginPath(); c.arc(x - 4, hy + 20 + i * 24, 8, 0, 7); c.fill(); c.strokeStyle = '#c9a24b'; c.lineWidth = .8; c.stroke(); c.fillStyle = ['#d9553a', '#7bb36a', '#e8c14e'][i]; c.beginPath(); c.arc(x - 4, hy + 20 + i * 24, 4.6, 0, 7); c.fill(); }
        c.fillStyle = '#17140f'; rr(c, x - 22, hy - 20, 44, 14, 2); c.fill(); c.fillStyle = '#e2c27a'; c.font = '700 9px "Pretendard Variable"'; c.textAlign = 'center'; c.fillText('배식구', x, hy - 9.6); }
      break;
    }
    case 'cafe': { // 카페: 원목 카운터, 에스프레소 머신, 메뉴판, 작은 원탁
      { const m0 = cx - 60; c.fillStyle = '#b8bcc2'; rr(c, m0, y + 48, 30, 16, 2); c.fill(); c.fillStyle = '#5a5f66'; c.fillRect(m0 + 6, y + 58, 4, 5); c.fillRect(m0 + 20, y + 58, 4, 5); } // 에스프레소 머신 (뒤쪽 선반)
      c.fillStyle = '#3a2a1c'; const cw = Math.min(w - 28, 130), k0 = cx - cw / 2; rr(c, k0, y + 80, cw, 16, 3); c.fill(); c.fillStyle = '#6e4a30'; c.fillRect(k0, y + 80, cw, 4); // 카운터: 바리스타가 그 뒤에 선다
      c.fillStyle = '#1e1b17'; rr(c, x + w - 110, y + 8, 90, 32, 2); c.fill(); c.fillStyle = '#e2c27a'; c.font = '600 7.7px "Pretendard Variable"'; c.textAlign = 'left';
      ['AMERICANO 4.5', 'LATTE 5.0', 'FLAT WHITE 5.5'].forEach((t2, i) => c.fillText(t2, x + w - 104, y + 17 + i * 9));
      for (const [tx, ty] of [[x + 60, y + hh - 46], [x + w / 2, y + hh - 30], [x + w - 60, y + hh - 46]]) { c.fillStyle = 'rgba(0,0,0,.15)'; c.beginPath(); c.ellipse(tx + 2, ty + 4, 15, 8, 0, 0, 7); c.fill(); c.fillStyle = '#f4efe4'; c.beginPath(); c.ellipse(tx, ty, 15, 8, 0, 0, 7); c.fill(); c.strokeStyle = '#c9a24b'; c.lineWidth = .6; c.stroke(); }
      plant(x + w - 16, y + hh - 12);
      break;
    }
    case 'canteen': { // 식탁과 의자. 식사 약속은 한 식탁에 둘러앉는다
      for (const tb of r.spots.tables) {
        const [tx, ty, tw2, th] = tb.rect;
        for (const [chx, chy] of tb.chairs) { c.fillStyle = '#6e4a30'; rr(c, chx - 7, chy - 10, 14, 10, 3); c.fill(); }
        c.fillStyle = 'rgba(0,0,0,.18)'; rr(c, tx + 2, ty + 3, tw2, th, 4); c.fill();
        c.fillStyle = '#f4efe4'; rr(c, tx, ty, tw2, th, 4); c.fill(); c.strokeStyle = '#c9a24b'; c.lineWidth = .6; c.stroke();
        c.fillStyle = '#c9a24b'; c.beginPath(); c.arc(tx + tw2 / 2, ty + th / 2, 3, 0, 7); c.fill();
      }
      if (r.id === 'canteen') { c.fillStyle = '#5a4636'; c.fillRect(x + w - 26, y + 14, 16, hh - 28); c.fillStyle = '#efe8da'; for (let k = 0; k < 5; k++) c.fillRect(x + w - 24, y + 22 + k * (hh - 44) / 4, 12, 6); }
      plant(x + 16, y + hh - 12);
      break;
    }
    case 'wc': { // 칸막이와 세면대. 사람은 문이 닫히면 보이지 않는다. 남녀 표지
      const male = r.gender === 'm', px = r.door[0], py = r.row === 'top' ? r.door[1] + 14 : r.door[1] - 40; BLOCK.push([px - 11, py - 4, 22, 28]); // 픽토그램: 화장실 밖, 문 옆 복도 쪽에 건다
      if (r.pad > 0) { c.fillStyle = '#ddd5c6'; c.fillRect(x - 6, y + hh + 3, w + 12, r.pad - 3); if (r.pad > 40) plant(px, y + hh + r.pad - 10); } // 줄에서 남는 자리는 복도
      c.fillStyle = male ? '#2f5f9a' : '#b54a5f'; rr(c, px - 11, py - 4, 22, 28, 3); c.fill();
      c.fillStyle = '#fff'; c.beginPath(); c.arc(px, py + 2, 3, 0, 7); c.fill();
      if (male) { rr(c, px - 4, py + 6, 8, 9, 1.5); c.fill(); c.fillRect(px - 3.5, py + 14, 2.6, 7); c.fillRect(px + .9, py + 14, 2.6, 7); }
      else { c.beginPath(); c.moveTo(px - 2.6, py + 6); c.lineTo(px + 2.6, py + 6); c.lineTo(px + 5.5, py + 16); c.lineTo(px - 5.5, py + 16); c.closePath(); c.fill(); c.fillRect(px - 2.8, py + 16, 2.2, 5); c.fillRect(px + .6, py + 16, 2.2, 5); }
      for (const [px, py] of r.spots.stand) { c.fillStyle = '#9fb3bb'; rr(c, px - 19, py - 56, 38, 58, 2); c.fill(); c.fillStyle = '#6f8791'; rr(c, px - 15, py - 52, 30, 52, 2); c.fill(); c.fillStyle = '#e9b85a'; c.beginPath(); c.arc(px + 11, py - 24, 1.8, 0, 7); c.fill(); }
      for (const [ux, uy] of r.spots.urinal || []) { c.fillStyle = '#b8c8cf'; c.fillRect(ux - 13, uy - 52, 26, 40); c.fillStyle = '#fff'; rr(c, ux - 8, uy - 44, 16, 26, 6); c.fill(); c.strokeStyle = '#8fa3ab'; c.lineWidth = 1; c.stroke(); c.fillStyle = '#dbe6ea'; c.beginPath(); c.ellipse(ux, uy - 25, 5, 5.5, 0, 0, 7); c.fill(); c.fillStyle = '#8fa3ab'; c.fillRect(ux - 1.5, uy - 49, 3, 5); } // 소변기
      c.fillStyle = '#fff'; rr(c, x + w / 2 - 13, y + hh - 18, 26, 12, 6); c.fill(); c.strokeStyle = '#9fb3bb'; c.stroke();
      break;
    }
    case 'video': {
      c.fillStyle = '#0e1014'; c.fillRect(x + 14, y + 8, w - 28, 18);
      break;
    }
    case 'team': {
      plant(x + w - 16, y + hh - 14);
      break;
    }
  }
  // 파티션: 한 방 안에서 팀(종목팀·연구실)이 나뉘면 낮은 칸막이와 팀 이름표로 구분한다
  const groups = new Map();
  for (const st of r.seats) if (st.grp) { if (!groups.has(st.grp)) groups.set(st.grp, { name: st.gname, xs: [], ys: [] }); const g = groups.get(st.grp); g.xs.push(st.x); g.ys.push(st.y); if (st.pod) g.tk = st.pod; if (st.box) g.box = true; if (/_sr$|_l$/.test(st.id || '') && !g.lead) g.lead = st; }
  const G = [...groups.values()].map(g => ({ ...g, x0: Math.min(...g.xs) - 26, x1: Math.max(...g.xs) + 26, y0: Math.min(...g.ys) - 31, y1: Math.max(...g.ys) + (r.narrow ? 27 : 14) }));
  // 낮은 칸막이 벽: 팀과 팀 사이에만 세운다 (위에서 본 얇은 패널)
  const wall = (ax, ay, bx, by) => { c.strokeStyle = 'rgba(60,44,30,.55)'; c.lineWidth = 4.2; c.beginPath(); c.moveTo(ax, ay); c.lineTo(bx, by); c.stroke(); c.strokeStyle = '#d9cdb3'; c.lineWidth = 2.4; c.stroke(); c.strokeStyle = 'rgba(255,255,255,.55)'; c.lineWidth = .7; c.stroke(); };
  for (const s of r.seats) if (s.lead) { const L = s.x - 37, R = s.x + 37, T = s.y - 36, B = s.y + 38; c.fillStyle = 'rgba(255,255,255,.1)'; c.fillRect(L, T, R - L, B - T); for (const [col, lw] of [['rgba(60,44,30,.5)', 3.4], ['#d9cdb3', 2], ['rgba(255,255,255,.6)', .6]]) { c.strokeStyle = col; c.lineWidth = lw; c.beginPath(); c.moveTo(s.x - 11, B); c.lineTo(L, B); c.lineTo(L, T); c.lineTo(R, T); c.lineTo(R, B); c.lineTo(s.x + 11, B); c.stroke(); } } // 낮은 칸막이로 두른 자리. 앞쪽 가운데가 출입구
  for (const a of G) for (const b of G) {
    if (a === b) continue; // 팀을 네모로 두르지 않고, 팀과 팀 사이에만 낮은 칸막이를 세운다
    const sameRow = a.y0 < b.y1 && b.y0 < a.y1;
    if (sameRow && a.x1 <= b.x0 + 4 && b.x0 - a.x1 < 60 && !G.some(g => g !== a && g !== b && g.x0 > a.x1 - 2 && g.x1 < b.x0 + 2 && g.y0 < a.y1 && a.y0 < g.y1)) {
      const mx = (a.x1 + b.x0) / 2, ya = Math.max(a.y0, b.y0) - 4, yb = Math.min(a.y1, b.y1) + 2, ym = (ya + yb) / 2; wall(mx, ya, mx, ym - 17); wall(mx, ym + 17, mx, yb); // 가운데는 터서 옆 팀과 오간다
    }
    if (!sameRow && a.y1 <= b.y0 + 6 && b.y0 - a.y1 < 72 && a.x0 < b.x1 && b.x0 < a.x1) {
      const my = (a.y1 + b.y0) / 2 + 4, xa = Math.min(a.x0, b.x0) + 6, xb = Math.max(a.x1, b.x1) - 6, xm = (xa + xb) / 2; wall(xa, my, xm - 20, my); wall(xm + 20, my, xb, my);
    }
  }
  for (const g of G) {
    if (NOTEAM) continue; // 팀 구획에 들어가 있으면 팀 이름은 문 위에만 적는다 (옆 팀 팻말이 잘려 보이지 않게)
    const { x0, y1 } = g;
    // 팻말: 칸막이 모서리에 세운 표지판 (종목팀은 티커와 종목명, 연구실은 연구실 이름)
    const tk = g.tk, nm = tk ? g.name.replace(' 팀', '') : g.name; // 한 줄 팻말: 티커 · 종목명 (연구실은 이름만)
    c.font = '700 11.4px "Pretendard Variable"'; const w1 = tk ? c.measureText(tk).width + 6 : 0; c.font = '600 10.4px "Pretendard Variable"'; const w2 = c.measureText(nm).width;
    const pw = w1 + w2 + 14, ph = 16, px = Math.max(x + 8, Math.min(x + w - pw - 8, g.lead ? g.lead.x - pw / 2 : x0 - 2)), py0 = (g.lead ? g.lead.y - 31 : g.y0) - ph, up = Math.max(0, ...r.seats.filter(s => s.y < py0 && s.x + 32 > px && s.x - 32 < px + pw).map(s => s.y + 29)), py = Math.max(y + 6, Math.min(py0 - 5, Math.max(py0 - 12, up))); // 수석 자리 앞에 세운다 // 팀 바로 위 왼쪽 모서리에 건다 (아래에 달면 아랫줄 팀 것으로 보인다)
    BLOCK.push([px, py, pw, ph]);
    c.fillStyle = '#3a2a1c'; c.fillRect(px + 4, py + ph, 2, 9); c.fillRect(px + pw - 6, py + ph, 2, 9);
    c.fillStyle = '#17140f'; rr(c, px, py, pw, ph, 2.5); c.fill(); c.strokeStyle = '#c9a24b'; c.lineWidth = .9; c.stroke();
    c.textAlign = 'left';
    if (tk) { c.fillStyle = '#e2c27a'; c.font = '700 11.4px "Pretendard Variable"'; c.fillText(tk, px + 7, py + 12); }
    c.fillStyle = '#f4eee2'; c.font = '600 10.4px "Pretendard Variable"'; c.fillText(nm, px + 7 + w1, py + 11.8);
    SIGNS.push({ box: [px, py, pw, ph], r: 2.5, lw: .9, text: [...(tk ? [['700 11.4px "Pretendard Variable"', '#e2c27a', tk, px + 7, py + 12, 'left']] : []), ['600 10.4px "Pretendard Variable"', '#f4eee2', nm, px + 7 + w1, py + 11.8, 'left']] });
  }
  // 책상과 의자 (자리 뒤쪽 의자, 앞쪽 책상은 캐릭터 위에 그린다)
  for (const s of r.seats) if (!s.screen && r.type !== 'cafe' && r.type !== 'kitchen') { c.fillStyle = '#2a211b'; rr(c, s.x - 9, s.y - 26, 18, 18, 6); c.fill(); }
  if (r.wait) WAITS.push(...r.wait);
  if (r.spots?.chairs) for (const [chx, chy] of r.spots.chairs) { c.fillStyle = '#20262d'; c.beginPath(); c.arc(chx, chy - 4, 7, 0, 7); c.fill(); }
}

const RANK = { '수석 애널리스트': '수석', '애널리스트': '분석', '리서치 어시스턴트': 'RA', '선임연구원': '선임', '연구실장': '실장', '연구원': '연구원', '현지 애널리스트': '현지', '매니저': '매니저', '팀장': '팀장', '비서': '비서', '과장': '과장', 'C-Level': '', '부회장': '부회장', '회장': '회장', '연구소장': '소장', '부소장': '부소장', '감사본부장': '본부장', '지사장': '지사장' };
const DOLLS = ['#e8c39e', '#f2b8c6', '#b9d7f0', '#f6e08a', '#cfe8c2'];
// 회장과 부회장의 집무실: 창은 바깥으로 난 벽에만 낸다. 가로 배치는 위쪽 벽, 세로 배치는 (위가 비서실이므로) 오른쪽 벽이 건물 바깥이다
function grandOffice(c, r, plant) {
  const [x, y, w, h] = r.rect, cx = x + w / 2, chair = r.id === 'chair_office', sy = r.seats[0]?.y || y + 142, gold = '#c9a24b', side = !!r.narrow;
  const drape = chair ? ['#6d1f2a', '#8a2c38'] : ['#1f3a5a', '#2f5279'], rug = chair ? '#5b1a24' : '#1d3b33';
  c.fillStyle = '#3a2418'; c.fillRect(x, y, w, 62); c.fillStyle = '#4b3020'; for (let i = x + 6; i < x + w - 20; i += 34) { rr(c, i, y + 6, 28, 50, 2); c.fill(); c.strokeStyle = 'rgba(201,162,75,.35)'; c.lineWidth = .8; c.stroke(); } // 벽판
  c.fillStyle = gold; c.fillRect(x, y + 61, w, 1.6);
  const shelf = (bx, by, bw, rows, rh) => { c.fillStyle = '#3e2a1c'; c.fillRect(bx, by, bw, rows * rh + 6); for (let k = 0; k < rows; k++) { c.fillStyle = '#2a1b11'; c.fillRect(bx + 3, by + 3 + k * rh, bw - 6, rh - 3); for (let i = 0; i < (bw - 8) / 4.4; i++) { const q = hash(r.id + k + i + bx); c.fillStyle = ['#7a2a2f', '#244a3c', gold, '#2c3a55', '#d8cdb5'][q % 5]; c.fillRect(bx + 4 + i * 4.4, by + 5 + k * rh + q % 4, 3.4, rh - 7 - q % 4); } } };
  if (!side) { const ww = Math.min(150, w / 2 - 30); // 위쪽 벽의 통유리
    for (const sd of [-1, 1]) { const wx = sd < 0 ? cx - ww - 4 : cx + 4; c.fillStyle = gold; c.fillRect(wx - 3, y + 7, ww + 6, 46); c.fillStyle = '#9cc3df'; c.fillRect(wx, y + 10, ww, 40); c.fillStyle = '#d7e8f3'; c.fillRect(wx, y + 10, ww, 13);
      for (let i = 0; i < ww - 8; i += 11) { const bh = 7 + hash('sky' + sd + i) % 17; c.fillStyle = ['#6f8aa3', '#829cb3', '#5d7891'][hash('b' + i + sd) % 3]; c.fillRect(wx + i + 1, y + 50 - bh, 9, bh); }
      c.fillStyle = gold; c.fillRect(wx + ww / 2 - 1, y + 10, 2, 40); const dx = sd < 0 ? wx - 8 : wx + ww - 6; c.fillStyle = drape[0]; c.fillRect(dx, y + 5, 14, 52); c.fillStyle = drape[1]; c.fillRect(dx + 3, y + 5, 3, 52); c.fillRect(dx + 9, y + 5, 2, 52); c.fillStyle = gold; c.fillRect(dx, y + 36, 14, 2); }
  } else { // 위쪽 벽: 가운데 문 양옆으로 붙박이 서가와 그림
    shelf(x + 14, y + 5, 104, 2, 25);
    for (const [k, px] of [[0, x + w - 126], [1, x + w - 66]]) { c.fillStyle = gold; c.fillRect(px, y + 11, 50, 38); c.fillStyle = k ? '#dfe7ea' : '#22304d'; c.fillRect(px + 3, y + 14, 44, 32); c.fillStyle = k ? '#7f9b86' : '#8b6b3a'; c.beginPath(); c.moveTo(px + 3, y + 46); c.lineTo(px + 16, y + 28); c.lineTo(px + 27, y + 39); c.lineTo(px + 37, y + 25); c.lineTo(px + 47, y + 46); c.fill(); c.fillStyle = k ? '#e8b65a' : '#f0e4bd'; c.beginPath(); c.arc(px + 38, y + 20, 3, 0, 7); c.fill(); }
  }
  // 카펫
  const rw = Math.min(w - 120, 400), rt = sy - 62, rb = y + h - 26; c.fillStyle = rug; rr(c, cx - rw / 2, rt, rw, rb - rt, 6); c.fill(); c.strokeStyle = gold; c.lineWidth = 2; rr(c, cx - rw / 2 + 7, rt + 7, rw - 14, rb - rt - 14, 4); c.stroke(); c.lineWidth = .8; rr(c, cx - rw / 2 + 12, rt + 12, rw - 24, rb - rt - 24, 3); c.stroke();
  for (const [ax, ay] of [[-1, 0], [1, 0], [-1, 1], [1, 1]]) { c.save(); c.translate(cx + ax * (rw / 2 - 24), ay ? rb - 24 : rt + 24); c.rotate(Math.PI / 4); c.strokeRect(-6, -6, 12, 12); c.restore(); }
  if (side) { const n = h > 400 ? 3 : 2, gap = 16, y0 = y + 76, wh = (h - 76 - 30 - gap * (n - 1)) / n, wx = x + w - 13; // 오른쪽 벽의 세로 창과 바닥에 드는 빛
    for (let k = 0; k < n; k++) { const wy = y0 + k * (wh + gap); const g = c.createLinearGradient(wx, 0, wx - 120, 0); g.addColorStop(0, 'rgba(255,240,200,.30)'); g.addColorStop(1, 'rgba(255,240,200,0)'); c.fillStyle = g; c.beginPath(); c.moveTo(wx, wy + 8); c.lineTo(wx - 120, wy + 30); c.lineTo(wx - 120, wy + wh + 16); c.lineTo(wx, wy + wh - 8); c.fill();
      c.fillStyle = gold; c.fillRect(wx - 1.5, wy - 1.5, 13, wh + 3); c.fillStyle = '#a9cde6'; c.fillRect(wx + .5, wy + .5, 9, wh - 1); c.fillStyle = '#dcebf5'; c.fillRect(wx + .5, wy + .5, 3, wh - 1); c.fillStyle = gold; for (let q = 1; q < 3; q++) c.fillRect(wx, wy + wh * q / 3 - 1, 10, 2);
      for (const e of [0, 1]) { const dy = e ? wy + wh - 11 : wy - 3; c.fillStyle = drape[0]; rr(c, wx - 6, dy, 17, 14, 2); c.fill(); c.fillStyle = drape[1]; c.fillRect(wx - 6, dy + 4, 17, 2); c.fillRect(wx - 6, dy + 9, 17, 2); } } }
  shelf(x + 8, y + 124, 26, side ? Math.floor((h - 190) / 32) : 4, 30); if (!side) shelf(x + w - 34, y + 78, 26, 4, 30); // 옆벽 서가
  // 책상 뒤 장과 깃발
  const cw = chair ? 140 : 100; c.fillStyle = '#3e2a1c'; rr(c, cx - cw / 2, sy - 44, cw, 13, 2); c.fill(); c.fillStyle = gold; c.fillRect(cx - cw / 2, sy - 44, cw, 1.4);
  for (const [fx, col] of chair ? [[-88, '#14213d'], [88, '#6d1f2a']] : [[-66, '#14213d']]) { c.fillStyle = gold; c.fillRect(cx + fx - 1, sy - 60, 2, 62); c.beginPath(); c.arc(cx + fx, sy - 61, 3, 0, 7); c.fill(); c.fillStyle = col; c.beginPath(); c.moveTo(cx + fx + 1, sy - 57); c.lineTo(cx + fx + 15, sy - 50); c.lineTo(cx + fx + 11, sy - 14); c.lineTo(cx + fx + 1, sy - 10); c.fill(); }
  // 접견석: 낮은 탁자를 사이에 두고 마주 앉는 소파
  const ty = Math.min(sy + (h > 460 ? 210 : 166), y + h - 84);
  if (ty > sy + 104) { const sofa = (px, py, sw, sh) => { c.fillStyle = 'rgba(0,0,0,.25)'; rr(c, px + 2, py + 4, sw, sh, 7); c.fill(); c.fillStyle = '#2b2320'; rr(c, px, py, sw, sh, 7); c.fill(); c.fillStyle = '#43362f'; rr(c, px + 4, py + 4, sw - 8, sh - 8, 5); c.fill(); };
    sofa(cx - 112, ty - 30, 34, 84); sofa(cx + 78, ty - 30, 34, 84); c.fillStyle = 'rgba(0,0,0,.25)'; rr(c, cx - 54, ty - 8, 112, 46, 6); c.fill(); c.fillStyle = '#4b3020'; rr(c, cx - 56, ty - 12, 112, 46, 6); c.fill(); c.strokeStyle = gold; c.lineWidth = 1.2; rr(c, cx - 52, ty - 8, 104, 38, 4); c.stroke();
    c.fillStyle = '#efe8da'; for (const dx of [-32, 32]) { c.beginPath(); c.arc(cx + dx, ty + 11, 5, 0, 7); c.fill(); } c.fillStyle = '#3f7a4d'; c.beginPath(); c.arc(cx, ty + 9, 8, 0, 7); c.fill(); c.fillStyle = '#e8d9ef'; for (const [a, b] of [[-3, 6], [3, 5], [0, 12]]) { c.beginPath(); c.arc(cx + a, ty + b, 2.6, 0, 7); c.fill(); } }
  plant(x + 22, y + h - 16); plant(x + w - 34, y + h - 16);
}
function drawDesk(c, s, on, t, big, why, plate, doll, where, two) { // two: 이름표를 직급과 이름 두 줄로 (세로 배치)
  const w = s.grand ? 118 : big ? 76 : s.lead ? 54 : 40, x = s.x - w / 2, y = s.y - 8;
  c.fillStyle = 'rgba(0,0,0,.2)'; c.fillRect(x + 2, y + 18, w, 4);
  c.fillStyle = big ? '#3e2a1c' : LOOK?.desk || '#6b4a32'; rr(c, x, y, w, 14, 2); c.fill();
  c.fillStyle = big ? '#2e1f15' : '#553a27'; c.fillRect(x, y + 12, w, 8);
  c.fillStyle = big ? '#c9a24b' : 'rgba(255,255,255,.08)'; c.fillRect(x, y, w, big ? 1.2 : 1);
  // 모니터 (뒷면): 켜져 있으면 테두리가 빛난다
  const mx = s.x + (s.grand ? 36 : big ? 18 : 10), my = y - 10;
  if (on) { c.fillStyle = 'rgba(140,200,255,.35)'; rr(c, mx - 2, my - 2, 18, 14, 3); c.fill(); }
  c.fillStyle = '#1a1c20'; rr(c, mx, my, 14, 10, 1.5); c.fill(); c.fillRect(mx + 6, my + 10, 2, 3);
  if (on) { c.fillStyle = '#9fd0ff'; c.fillRect(mx + 1, my + 9, 12, 1); }
  if (big) { c.fillStyle = '#efe8da'; c.fillRect(s.x - 28, y + 2, 14, 9); c.fillStyle = '#c9a24b'; c.fillRect(s.x - 6, y + 4, 12, 3); }
  else { c.fillStyle = '#e9e2d3'; c.fillRect(s.x - 14, y + 3, 9, 6); }
  if (why) { // 자리 비움 팻말: 왜 비웠는지, 그리고 지금 어디 있는지
    const rest = !where && why.startsWith('야간 근무 후') ? '휴무' : ''; if (rest) { why = '야간 근무 후'; }
    const k = ZS < .85 ? Math.min(2.2, .85 / ZS) : 1, F1 = `700 ${9.4 * k}px "Pretendard Variable"`, F2 = `700 ${8 * k}px "Pretendard Variable"`;
    c.font = F1; const w1 = c.measureText(why).width; c.font = F2; const w2 = where ? c.measureText('▸ ' + where).width : 0, two2 = where || rest;
    const tw = Math.min(Math.max(w1, w2) + 10, 64 * k), th = (two2 ? 24 : 13.5) * k, ty = y - 13 - (two2 ? 10.5 : 0) * k - (k - 1) * 13;
    c.fillStyle = 'rgba(0,0,0,.22)'; rr(c, s.x - tw / 2 + 1, ty + 1.5, tw, th, 2.5); c.fill();
    c.fillStyle = /퇴근|출근 전|연차|반차|^야간/.test(why) ? '#cfc4ae' : '#fff6dc'; rr(c, s.x - tw / 2, ty, tw, th, 2.5); c.fill();
    c.strokeStyle = where ? '#1b4f9c' : '#8a7440'; c.lineWidth = where ? 1.1 : 0.7; c.stroke(); c.textAlign = 'center';
    c.font = F1; c.fillStyle = '#4a3420'; c.fillText(why, s.x, ty + 10 * k);
    if (rest) c.fillText(rest, s.x, ty + 20.5 * k);
    if (where) { c.font = F2; c.fillStyle = '#1b4f9c'; c.fillText('▸ ' + where, s.x, ty + 20.5 * k, tw - 6); }
  }
  if (plate && two) {
    const i = plate.lastIndexOf(' '), a = i > 0 ? plate.slice(0, i) : '', n = plate.slice(i + 1); c.textAlign = 'center';
    c.font = '700 10px "Pretendard Variable"'; const m = big ? 92 : two === 2 ? (s.lead ? 56 : 52) : s.lead ? 68 : 59, nw = c.measureText(n).width, fs = Math.max(7.4, Math.min(10, 10 * (m - 7) / nw)), tw = Math.min(m, Math.max(w, nw * fs / 10 + 7)), th = a ? 21.5 : 13;
    c.fillStyle = '#17140f'; rr(c, s.x - tw / 2, y + 12.2, tw, th, 1.5); c.fill(); c.strokeStyle = 'rgba(201,162,75,.7)'; c.lineWidth = .6; c.stroke();
    c.font = `700 ${fs}px "Pretendard Variable"`; c.fillStyle = '#f6e7bd'; c.fillText(n, s.x, y + 12.2 + th - 3.4); if (a) { c.font = '600 7.8px "Pretendard Variable"'; c.fillStyle = '#c9a24b'; const aw = c.measureText(a).width; if (aw > tw - 4) c.font = `600 ${Math.max(5.6, 7.8 * (tw - 4) / aw)}px "Pretendard Variable"`; c.fillText(a, s.x, y + 20.2); }
  } else if (plate) { // 책상 앞 명패: 직급과 이름. 방이 작게 보이면 이름만 크게 적는다
    const k = Math.max(1.22, ZS < .85 ? Math.min(2.1, .85 / ZS) : 1), txt = k > 1.15 ? plate.split(' ').pop() : plate, fp = 7.4 * k;
    c.font = `600 ${fp}px "Pretendard Variable"`; const tw = Math.min(k > 1.15 ? 54 : w + 18, c.measureText(txt).width + 6), th = fp + 2.2;
    c.fillStyle = '#17140f'; rr(c, s.x - tw / 2, y + 12.2, tw, th, 1); c.fill(); c.strokeStyle = 'rgba(201,162,75,.6)'; c.lineWidth = .5; c.stroke();
    c.fillStyle = '#e2c27a'; c.textAlign = 'center'; c.fillText(txt, s.x, y + 12.2 + fp * .93, tw - 2);
  }
  if (s.id === 'hr_5') { teddy(c, s.x - 18, y + 0.5, '#d9a877'); bunny(c, s.x - 8.5, y + 0.5); } // Miru 자리: 곰돌이와 토끼
  else if (doll) teddy(c, s.x - (big ? 34 : 17), y + 0.5, doll); // 책상 위 곰 인형

}

// 강당 꾸미기: 행사 이름을 현수막에 걸고, 행사에 맞는 장식을 단다 (시상식은 금색 깃발과 상패, 시무식은 화환)
function hallDress(c, r, title) {
  const [x, y, w] = r.rect, cx = x + w / 2, award = /시상/.test(title);
  c.fillStyle = award ? '#7a2a2f' : '#17223d'; rr(c, x + 24, y + 8, w - 48, 30, 3); c.fill(); c.strokeStyle = '#e2c27a'; c.lineWidth = 1.6; c.stroke();
  c.fillStyle = '#f4e3b0'; c.textAlign = 'center'; c.font = '700 15px "Pretendard Variable"'; c.fillText(title, cx, y + 28, w - 70);
  for (let i = x + 30, k = 0; i < x + w - 36; i += 18, k++) { c.fillStyle = award ? ['#e2c27a', '#f4ecd6'][k % 2] : ['#e2c27a', '#9fb4d8', '#f4ecd6'][k % 3]; c.beginPath(); c.moveTo(i, y + 39); c.lineTo(i + 12, y + 39); c.lineTo(i + 6, y + 49); c.fill(); } // 깃발 줄
  if (award) for (const k of [-1, 0, 1]) { const tx = cx + k * 16 + 30, ty = y + 70; c.fillStyle = '#e2c27a'; c.fillRect(tx - 3, ty - 9, 6, 6); c.fillRect(tx - 1, ty - 3, 2, 4); c.fillStyle = '#4b3424'; c.fillRect(tx - 4, ty + 1, 8, 2.5); } // 단상 위의 상패
  else for (const k of [-1, 1]) { const fx = cx + k * (w / 2 - 70), fy = y + 64; c.strokeStyle = '#6b4a2b'; c.lineWidth = 1.4; c.beginPath(); c.moveTo(fx - 6, fy + 24); c.lineTo(fx, fy); c.lineTo(fx + 6, fy + 24); c.stroke(); for (let j = 0; j < 7; j++) { c.fillStyle = ['#d9534f', '#f4ecd6', '#e2c27a'][j % 3]; c.beginPath(); c.arc(fx + Math.cos(j * .9) * 8, fy + Math.sin(j * .9) * 8, 4.2, 0, 7); c.fill(); } } // 화환
}
let SCROLLED = -1e9; // 마지막으로 화면을 민 때
for (const k of ['scroll', 'touchmove']) addEventListener(k, () => { SCROLLED = performance.now(); }, { passive: true, capture: true });
const SPOT = new Map(); // 말풍선이 놓인 자리: 말하는 사람과 말마다, 머리에서 떨어진 만큼
// 몸통과 꼬리를 한 줄로 이어 그린다 (따로 그려 붙이면 이음새가 보인다). side: 꼬리가 나오는 변, p: 그 변에서의 자리
function balloon(c, x, y, w, h, side, p, tx, ty) {
  const flat = side === 'left' || side === 'right', far = Math.hypot(tx - Math.max(x, Math.min(x + w, tx)), ty - Math.max(y, Math.min(y + h, ty))), q = Math.min(5.5 + Math.min(4, Math.max(0, far - 10) / 12), flat ? h / 2 - 4.5 : 9.5); // 꼬리가 길수록 뿌리를 두껍게: 멀어도 눈에 띈다
  const r = flat ? Math.min(8, h / 2 - q) : Math.min(8, h / 2), lo = (flat ? y : x) + r + q, hi = (flat ? y + h : x + w) - r - q;
  p = lo > hi ? (lo + hi) / 2 : Math.max(lo, Math.min(hi, p));
  const tail = (ax, ay, bx, by) => { const mx = (ax + bx) / 2, my = (ay + by) / 2, k = .2; c.lineTo(ax, ay); c.quadraticCurveTo(mx + (ax - mx) * .25 + (tx - mx) * k, my + (ay - my) * .25 + (ty - my) * k, tx, ty); c.quadraticCurveTo(mx + (bx - mx) * .25 + (tx - mx) * k, my + (by - my) * .25 + (ty - my) * k, bx, by); };
  c.beginPath(); c.moveTo(x + r, y); if (side === 'top') tail(p - q, y, p + q, y); c.arcTo(x + w, y, x + w, y + r, r); if (side === 'right') tail(x + w, p - q, x + w, p + q); c.arcTo(x + w, y + h, x + w - r, y + h, r);
  if (side === 'bottom') tail(p + q, y + h, p - q, y + h); c.arcTo(x, y + h, x, y + h - r, r); if (side === 'left') tail(x, p + q, x, p - q); c.arcTo(x, y, x + r, y, r); c.closePath();
}
function bubble(c, x, y, text, tone, fw, taken, soft = [], who = '', head = y, chip = false) { // head: 말하는 사람의 머리 높이. 이름표가 위로 밀려도 꼬리는 머리를 가리킨다
  const V0 = ROOMBOX || VIEW || [0, 0, fw, 1e4], V = SEE && x > SEE[0] && x < SEE[2] && y > SEE[1] && y < SEE[3] ? [Math.max(V0[0], SEE[0]), Math.max(V0[1], SEE[1]), Math.min(V0[2], SEE[2]), Math.min(V0[3], SEE[3])] : V0;
  c.font = '500 11.6px "Pretendard Variable"';
  const lines = []; let cur = '';
  for (const wd of text.split(' ')) { const nx = cur ? cur + ' ' + wd : wd; if (cur && c.measureText(nx).width > Math.min(V[2] - V[0] - 30, text.length > 70 ? 250 : text.length > 36 ? 200 : 150)) { lines.push(cur); cur = wd; } else cur = nx; }
  lines.push(cur);
  const w = Math.max(...lines.map(l => c.measureText(l).width)) + 16, hh = lines.length * 14 + 9;
  // 말하는 사람 바로 위부터 위아래·좌우로 비켜 가며 빈 자리를 찾는다. 멀어지면 꼬리가 길어져 화자를 가리킨다
  const hitAt = (L, bx, by) => L.some(([a, b, p, q]) => bx < a + p + 3 && bx + w + 3 > a && by < b + q + 2 && by + hh + 2 > b);
  let bx, by, found = false;
  const cands = [];
  for (const dy of [0, -17, -34, -51, -68, -85, -102, -119, 30, 48, 66]) for (const dx of [0, -0.3, 0.3, -0.55, 0.55, -1.05, 1.05]) cands.push([dx, dy]);
  cands.sort((p, q) => (Math.abs(p[0]) * 40 + Math.abs(p[1])) - (Math.abs(q[0]) * 40 + Math.abs(q[1])));
  // 빈 자리를 찾는 순서: 머리 둘레(얼굴·이름표까지 피해서) → 방 전체(얼굴까지 피해서) → 머리 둘레(글자만 피해서) → 방 전체(글자만 피해서)
  const near = L => { for (const [dx, dy] of cands) {
    bx = Math.max(V[0] + 4, Math.min(V[2] - 4 - w, x - w / 2 + dx * w)); if (w > V[2] - V[0] - 8) bx = V[0] + 4; by = Math.max(V[1] + 3, y - hh - 8 + dy);
    if (dy > 0) by = y + dy; // 머리 위가 다 찼으면 발밑 쪽
    by = Math.min(by, V[3] - hh - 3);
    if (!hitAt(L, bx, by)) return true; } return false; };
  const wide = L => { let best = 1e9, X, Y; for (let yy = V[1] + 4; yy < V[3] - hh - 4; yy += 9) for (let xx = V[0] + 4; xx <= V[2] - w - 4; xx += 14) { const d = Math.hypot(xx + w / 2 - x, yy + hh / 2 - y); if (d < best && !hitAt(L, xx, yy)) { best = d; X = xx; Y = yy; } } if (X == null) return false; bx = X; by = Y; return true; };
  const all = [...taken, ...soft], key = who + '|' + text, was = SPOT.get(key), now = performance.now(), held = was && now - was.t < 1500;
  const keep = held && (now - SCROLLED < 400 || !hitAt(taken, x + was.dx, head + was.dy)); // 화면을 미는 동안, 그리고 자리가 비어 있는 한 옮기지 않는다
  if (keep) { bx = x + was.dx; by = head + was.dy; } else {
    found = near(all) || (!!ROOMBOX && wide(all) && Math.hypot(bx + w / 2 - x, by + hh / 2 - y) <= 84) || near(taken) || (!!ROOMBOX && wide(taken));
    if (!found) return; }
  const s = held ? was : { px: bx - x, py: by - head }; s.dx = bx - x; s.dy = by - head; s.t = now; SPOT.set(key, s); if (SPOT.size > 300) for (const [k, v] of SPOT) if (now - v.t > 5000) SPOT.delete(k);
  taken.push([bx, by, w, hh]);
  s.px += (s.dx - s.px) * .18; s.py += (s.dy - s.py) * .18; if (Math.abs(s.dx - s.px) + Math.abs(s.dy - s.py) < .6) { s.px = s.dx; s.py = s.dy; } bx = x + s.px; by = head + s.py; // 옮길 때는 미끄러지듯
  const [bg, line] = { stern: ['#fff0ec', '#c9524a'], sad: ['#eef4fb', '#7f9fc4'], cheer: ['#fff3cf', '#c9a24b'] }[tone] || ['#fffdf8', '#b59a62'];
  const below = by > head, outX = Math.max(bx - x, x - bx - w, 0), outY = Math.max(by - head, head - by - hh, 0), over = outX === 0 || outY > outX, // 사람이 말풍선 위아래에 있으면 윗변·아랫변에서, 옆에 있으면 옆변에서 꼬리를 낸다
    side = over ? below ? 'top' : 'bottom' : x < bx ? 'left' : 'right', gap = over ? below ? by - head : head - by - hh : 99, far = !over || gap > 30;
  const tipX = x + (over ? 0 : x < bx ? 5 : -5), tipY = over ? below ? Math.min(by - 6, head + 36) : Math.max(by + hh + 5, head + 2) : head + 6, path = () => balloon(c, bx, by, w, hh, side, over ? x : head + 6, tipX, tipY);
  return { far: Math.hypot(tipX - Math.max(bx, Math.min(bx + w, tipX)), tipY - Math.max(by, Math.min(by + hh, tipY))), draw: () => { c.font = '500 11.6px "Pretendard Variable"';
  c.save(); c.translate(1.5, 2); c.fillStyle = 'rgba(20,12,6,.18)'; path(); c.fill(); c.restore();
  c.fillStyle = bg; c.strokeStyle = line; c.lineWidth = 1.1; c.lineJoin = 'round'; path(); c.fill(); c.stroke();
  if ((far || chip) && who) { c.font = '700 9.6px "Pretendard Variable"'; const nw = c.measureText(who).width + 10, ny = side === 'top' ? by + hh - 5 : by - 8; c.fillStyle = line; rr(c, bx + 8, ny, nw, 13, 4); c.fill(); c.fillStyle = '#fff'; c.textAlign = 'left'; c.fillText(who, bx + 13, ny + 9.6); c.font = '500 11.6px "Pretendard Variable"'; } // 멀리 띄운 말풍선에는 누구 말인지 이름도 단다
  c.fillStyle = '#2a201a'; c.textAlign = 'left'; lines.forEach((l, i) => c.fillText(l, bx + 8, by + 15 + i * 14)); } };
}

function label(c, x, y, s, full, used = [], skip = 0) { // skip: 화면에 붙은 창(미니맵 등)의 수. 이름표는 이것을 피해 올라가지 않는다 (화면을 밀면 이름표가 따라 움직이던 문제)
  const t = shortTitle(s.title).replace(' 애널리스트', '').replace(' 담당', '');
  c.font = '600 10.8px "Pretendard Variable"';
  const w = Math.max(c.measureText(t).width, full ? c.measureText(s.name).width * 0.9 : 0) + 10, hh = full ? 26 : 15;
  for (let n = 0; n < 14 && used.slice(skip).some(([a, b, p, q]) => x - w / 2 < a + p + 2 && x + w / 2 + 2 > a && y - hh < b + q + 1 && y + 1 > b); n++) y -= hh + 2; // 겹치면 위로 올린다
  used.push([x - w / 2, y - hh, w, hh]);
  c.fillStyle = 'rgba(15,14,12,.78)'; rr(c, x - w / 2, y - hh, w, hh, 3); c.fill();
  c.fillStyle = '#e2c27a'; c.textAlign = 'center'; c.fillText(t, x, y - hh + 11.2);
  if (full) { c.font = '400 9.4px "Pretendard Variable"'; c.fillStyle = '#d8cdb5'; c.fillText(s.name, x, y - 4); }
  return y - hh;
}

// ---------- 경로 ----------
// 한 방에 팀이 여럿이면 팀 구획도 방처럼 들어갈 수 있다. 출입구는 아래 가운데
function teamsOf(r) {
  const g = new Map(); for (const s of r.seats || []) if (s.grp) (g.get(s.grp) || g.set(s.grp, []).get(s.grp)).push(s);
  if (g.size < 2) return [];
  return [...g.values()].map(ss => { const x0 = Math.min(...ss.map(s => s.x)) - 30, x1 = Math.max(...ss.map(s => s.x)) + 30, y0 = Math.min(...ss.map(s => s.y)) - 40, y1 = Math.max(...ss.map(s => s.y)) + 44;
    return { id: r.id, name: ss[0].gname, type: r.type, row: 'top', rect: [x0, y0, x1 - x0, y1 - y0], door: [(x0 + x1) / 2, y1], seats: ss, parent: r }; });
}
// 방에 들어가 있을 때의 방문: 층에서 문이 있던 바로 그 자리에 그린다
function drawExit(c, r) {
  if (r.parent && VIEW) { const y0 = r.door[1] - 22; c.fillStyle = 'rgba(244,239,228,.96)'; c.fillRect(VIEW[0], y0, VIEW[2] - VIEW[0], VIEW[3] - y0); c.fillStyle = '#b9ad97'; c.fillRect(VIEW[0], y0, VIEW[2] - VIEW[0], 2); } // 팀 구획: 문 뒤를 비워 문이 잘 보이게
  const top = r.row === 'top', dx = r.side ? r.door[0] - r.side * 32 : r.door[0], dy = r.door[1], h = 50, y = r.side ? dy - h / 2 + 4 : top ? dy - 4 : dy - h + 4; // 옆문 방은 비서실 쪽 벽 앞에
  c.fillStyle = '#cdbb98'; rr(c, dx - 29, y - 3, 58, h + 5, 3); c.fill();
  c.fillStyle = '#6e4a30'; rr(c, dx - 25, y, 50, h, 2); c.fill(); c.strokeStyle = '#4a2f1d'; c.lineWidth = 1; c.stroke();
  c.fillStyle = 'rgba(190,220,235,.75)'; rr(c, dx - 17, y + 5, 34, 15, 2); c.fill();
  c.strokeStyle = 'rgba(255,255,255,.22)'; c.strokeRect(dx - 17, y + 25, 34, 19);
  c.fillStyle = '#e2c27a'; c.beginPath(); c.arc(dx + 20, y + h / 2 + 1, 2.3, 0, 7); c.fill();
  c.font = '700 10px "Pretendard Variable"'; c.textAlign = 'center'; c.fillStyle = '#fff'; c.fillText('나가기', dx, y + 38);
  c.font = '700 8.5px "Pretendard Variable"'; const tw = c.measureText(r.name).width + 12; // 문 위 명판: 방 이름
  c.fillStyle = '#17140f'; rr(c, dx - tw / 2, y - 14, tw, 12, 2); c.fill(); c.strokeStyle = '#c9a24b'; c.lineWidth = .7; c.stroke(); c.fillStyle = '#e2c27a'; c.fillText(r.name, dx, y - 5.2);
}
function roomAt(fl, x, y) { return fl.rooms.find(r => x >= r.rect[0] - 2 && x <= r.rect[0] + r.rect[2] + 2 && y >= r.rect[1] - 2 && y <= r.rect[1] + r.rect[3] + 2); }
function route(fl, a, b) {
  const ra = roomAt(fl, a[0], a[1]), rb = roomAt(fl, b[0], b[1]);
  if (fl.open || ra && ra === rb) return [b];
  // 비서실을 지나야 하는 방: 비서실 안의 문 앞(P)과 방 안의 문 앞(Q)을 거친다
  const gate = r => !r?.via ? null : r.side ? [[r.door[0] + r.side * 24, r.door[1]], [r.door[0] - r.side * 18, r.door[1]]] : [[r.door[0], r.door[1] - 28], [r.door[0], r.door[1] + 20]], // 위아래로 맞댄 방도 있다 (회장 집무실)
     ga = gate(ra), gb = gate(rb);
  if (gb) return [...(ra?.id === rb.via ? [] : route(fl, a, gb[0])), gb[0], gb[1], b];
  if (ga) return [ga[1], ga[0], ...(rb?.id === ra.via ? [b] : route(fl, ga[0], b))];
  const pts = [], inside = r => r.row === 'top' ? r.door[1] - 16 : r.door[1] + 16;
  const lane = (r, p) => r ? (r.cy ?? CORR_MID) : fl.spine ? p[1] : CORR_MID, ya = lane(ra, a), yb = lane(rb, b); // 방 앞 통로의 높이
  if (ra) pts.push([a[0], inside(ra)], [ra.door[0], inside(ra)], [ra.door[0], ya]); else if (!fl.spine) pts.push([a[0], CORR_MID]);
  if (fl.spine && Math.abs(ya - yb) > 2) { const sx = fl.spine[0] + fl.spine[1] / 2; pts.push([sx, ya], [sx, yb]); } // 세로 배치: 세로 복도를 타고 다른 줄로
  if (rb) pts.push([rb.door[0], yb], [rb.door[0], inside(rb)], [b[0], inside(rb)]); else if (!fl.spine) pts.push([b[0], CORR_MID]);
  pts.push(b);
  return pts;
}

// ---------- 화면 ----------
export async function viewFloor(main, fid, q) {
  if (fid === '4F') fid = 'F'; // 예전 주소
  let floors, roster, days;
  try { [floors, roster, days] = await Promise.all([api(window.innerWidth <= 760 ? 'org/floors_m.json' : 'org/floors.json').catch(() => api('org/floors.json')), api('org/roster.json'), api('events/index.json')]); } // 좁은 화면은 세로 배치
  catch (e) { return loadErr(main, e.message); }
  ORDER = withNew(ORDER, floors.floors); const SITES = await api('org/works.json').catch(() => []);
  const fl = floors.floors.find(f => f.id === fid);
  if (!fl) { main.innerHTML = `<div class="err">없는 층입니다: ${esc(fid)}</div>`; return; }
  CORR_MID = fl.corridor[0] + fl.corridor[1] / 2;
  const W = world(roster, floors), S = await staff();
  let summary = null; try { summary = await api('summary.json'); } catch { }
  await loadWeather(); api('org/floors.json'); api('track/summary.json').catch(() => null);
  const soc = await api('society/people.json').catch(() => null);
  // 평소 표정: 성과로 바뀐 기분·스트레스가 얼굴에 드러나는 정도는 성격마다 다르다 (예민하고 외향적이면 드러나고, 차분하고 성실하면 참는다)
  const temper = id => temperOf(soc?.people?.[id]);
  liveMood.clear();
  // 보이는 표정: 상황이 정한 표정을 성격이 걸러 낸다. 드러내는 사람은 기분·스트레스가 얼굴에 나오고, 참는 사람은 무표정에 가깝다
  const shown = (id, m) => { const p = soc?.people?.[id]; if (!p) return m; const t = p.traits || {}, show = ((t.N ?? .5) + (t.E ?? .5)) / 2 + .15 - (t.C ?? .5) * .3, low = p.stress > .58 || p.mood < .4;
    if (m === 'smile') return low ? (show >= .38 ? 'sad' : null) : (p.mood > .7 || (t.E ?? .5) > .6 || hash(id + 'sm') % 3 === 0) ? 'smile' : null;
    if (m === 'sad' || m === 'stern') return show >= .38 ? m : null;
    return m || temper(id); };
  const idx = ORDER.indexOf(fid), br = fl.branch;
  const near = k => idx >= 0 && ORDER[k] && (ORDER[k][0] === 'A') === (fid[0] === 'A') && floors.floors.some(f => f.id === ORDER[k]) ? ORDER[k] : null; // 위아래 층은 같은 건물 안에서만
  const local = T => br ? ((T + br.off * 60) % 1440 + 1440) % 1440 : T; // 해외 지사는 창밖과 시계를 현지 시각으로
  const today = todayKst(), garden = fid === 'RF' ? await api('org/garden.json').catch(() => ({ steps: [] })) : null;
  const keep = !q.get('t') && REPLAY.at && days.includes(REPLAY.at.day) ? REPLAY.at : null; // 다시 보던 시각이 있으면 다른 층에서도 그 시각을 이어 본다
  const st = { day: today, // 오늘 자료가 아직 없어도(자정 직후) 오늘이다: 지난날을 실시간이라고 보이지 않는다
    mode: 'live', speed: 60, T: 0, labels: false, hl: q.get('hl'), hover: null };
  main.innerHTML = h`
    <div class="floor-head">
      ${br ? `<a class="back-tl" href="#/world?c=${fid}" aria-label="${esc(br.country)} 지도로 돌아가기">BACK</a>` : ''}${br ? '' : `<span class="fid">${fid}</span>`}<div><div class="fname">${esc(fl.name)}</div><div class="fdesc">${esc(fl.desc)}${br ? ` · 현지 시각 <b class="num" id="lclk"></b>` : ''}</div></div>
      <div class="nav">${br ? '' : '<a class="btn ghost" href="#/">빌딩으로</a>'}
        ${near(idx - 1) ? `<a class="btn ghost" href="#/floor/${near(idx - 1)}" aria-label="위층">▲ ${near(idx - 1)}</a>` : ''}
        ${idx >= 0 && near(idx + 1) ? `<a class="btn ghost" href="#/floor/${near(idx + 1)}" aria-label="아래층">▼ ${near(idx + 1)}</a>` : ''}</div>
    </div>
    <div class="office-wrap">
      <div>
        <button class="skip" id="unfocus" hidden></button><div class="stage-top"><button class="btn" id="allv">한눈에 보기</button>${garden && gardenStage(garden, `${todayKst()}T${hm(nowKst().getHours() * 60 + nowKst().getMinutes())}`) < 5 ? '<button class="btn" id="plan">완성 조감도</button>' : ''}<div class="stage-date" id="sdate"></div></div><div class="floor-wrap" id="fwrap"><button class="allf" id="allf" hidden>한눈에 보기</button><button class="livef" id="livef" hidden>실시간</button><button class="allx" id="allx" aria-label="한눈에 보기 닫기">×</button><div class="office-stage" id="stage"><canvas id="cv" aria-label="${fid} 오피스 평면. 같은 내용이 오른쪽 패널에 글로 제공됩니다."></canvas></div><div class="minimap" id="mbox"><b>${br ? esc(fl.name.replace(' 지사', '')) : fid}</b><canvas id="mini" aria-label="${fid} 층 지도"></canvas></div></div>

        <div class="timebar">
          <span class="clockbox"><span class="clock num" id="clk">--:--</span><small class="mhint" id="mhint"></small></span>
          <span class="pk"><button class="btn" id="back5" aria-label="5초 되감기" hidden>${skip5()}</button><button class="btn" id="play" hidden></button><button class="btn" id="fwd5" aria-label="5초 앞으로" hidden>${skip5(1)}</button></span><button class="btn on" data-m="live">실시간</button><button class="btn ghost small" data-m="replay">이날 처음부터</button>
          <div class="chips" id="spd" hidden>${[5, 15, 30, 60, 120].map(s => `<button data-s="${s}" class="${s === 60 ? 'on' : ''}">${s}×</button>`).join('')}</div>
          <input type="range" min="0" max="1439" step="0.25" id="rng" aria-label="시각 선택">
          <select id="day" aria-label="날짜">${[...new Set([...days, today])].reverse().map(d => `<option ${d === st.day ? 'selected' : ''}>${d}</option>`).join('')}</select>
          <label><input type="checkbox" id="lab"> 이름표 모두</label>
          <span class="replay-badge" id="badge" style="display:flex;gap:6px;margin-left:auto"></span>
        </div>
        <div id="cats" class="cats"></div>
      </div>
      <aside class="panel info-panel" id="info"></aside>
    </div>`;
  const cv = main.querySelector('#cv'), c = cv.getContext('2d'), stage = main.querySelector('#stage');
  let focus = !fl.open && fl.rooms.find(r => r.id === q?.get?.('room')) || null, ox = 0, oy = 0; // 방 확대: 누른 방 하나만 크게 (ox, oy는 그 방의 왼쪽 위)
  NOPLATE = NOTEAM = VIEW = ROOMBOX = null;
  let WK = { products: [] }; // 그날의 업무 산출물
  let scale = 1, bg = null, bgHour = -1, TL = null, evs = [], actors = new Map(), lastT = null, lastFrame = performance.now();
  const books = 0;

  let setTab = () => {};
  const tight = new Map();
  // 미니맵: 층 전체에서 지금 보는 곳 (휴대폰). 누르면 그곳으로 간다
  const mini = main.querySelector('#mini'), mc = mini.getContext('2d');
  const mbox = main.querySelector('#mbox'); let miniBox = null, miniOf = null, aim = null; const miniBg = document.createElement('canvas');
  const allf = main.querySelector('#allf'), allv = main.querySelector('#allv');
  const drawMini = () => {
    if (innerWidth > 760 || !bg) return;
    { const hb = document.querySelector('.top').getBoundingClientRect().bottom, s1 = stage.getBoundingClientRect(), hide = st.all || allv.getBoundingClientRect().bottom > hb + 4 || s1.bottom < hb + 80 || s1.top > innerHeight - 120; if (allf.hidden !== hide) allf.hidden = hide; if (!hide) allf.style.top = hb + 8 + 'px'; } // 위 단추가 화면 밖으로 밀리면 그림 위에 비치는 단추로 따라온다
    { const s0 = stage.getBoundingClientRect(), b0 = mbox.getBoundingClientRect(), on = s0.bottom > b0.top + 40 && s0.top < b0.bottom - 40; mbox.style.opacity = on ? '' : 0; mbox.style.pointerEvents = on ? '' : 'none';
      const c0 = cv.getBoundingClientRect(); miniBox = on ? [ox + (b0.left - c0.left) / scale - 4, oy + (b0.top - c0.top) / scale - 4, b0.width / scale + 8, b0.height / scale + 8] : null; }
    const r = cv.getBoundingClientRect(), sr = stage.getBoundingClientRect();
    const m = Math.min(50 / fl.w, innerHeight * .24 / fl.h), d = devicePixelRatio || 1, W2 = Math.round(fl.w * m), H2 = Math.round(fl.h * m), on = focus?.parent || focus;
    if (mini.width !== Math.round(W2 * d)) { mini.width = Math.round(W2 * d); mini.height = Math.round(H2 * d); miniOf = null; mini.style.width = W2 + 'px'; mini.style.height = H2 + 'px'; }
    if (miniOf !== bg) { miniOf = bg; miniBg.width = mini.width; miniBg.height = mini.height; miniBg.getContext('2d').drawImage(bg, 0, 0, mini.width, mini.height); } // 큰 그림을 줄이는 일은 바뀔 때 한 번만
    mc.setTransform(1, 0, 0, 1, 0, 0); mc.drawImage(miniBg, 0, 0); mc.setTransform(m * d, 0, 0, m * d, 0, 0);
    if (on) { mc.fillStyle = 'rgba(226,194,122,.55)'; mc.fillRect(...on.rect); }
for (const a of actors.values()) if (a.vis && !roomAt(fl, a.x, a.y)) { mc.fillStyle = '#ffd21f'; mc.strokeStyle = '#7a5a00'; mc.lineWidth = 3; mc.beginPath(); mc.arc(a.x, a.y, 17, 0, 7); mc.fill(); mc.stroke(); } // 복도를 다니는 사람. 방에 들어가면 사라진다
    const x0 = ox + Math.max(0, sr.left - r.left) / scale, x1 = ox + Math.min(r.width, sr.right - r.left) / scale, y0 = oy + Math.max(0, 110 - r.top) / scale, y1 = oy + Math.min(r.height, innerHeight - 64 - r.top) / scale;
    { const k = .6, w0 = (x1 - x0) * k, h0 = (y1 - y0) * k, X = (x0 + x1 - w0) / 2, Y = (y0 + y1 - h0) / 2; mc.fillStyle = 'rgba(27,79,156,.22)'; mc.fillRect(X, Y, w0, h0); mc.strokeStyle = '#1b4f9c'; mc.lineWidth = 2 / m; mc.strokeRect(X, Y, w0, h0); } // 보는 곳의 가운데를 작은 네모로: 끌어서 옮기는 손잡이
  };
  const goMini = e => { const b = mini.getBoundingClientRect(), wx = (e.clientX - b.left) / b.width * fl.w, wy = (e.clientY - b.top) / b.height * fl.h;
    if (focus) { focus = null; fit(); }
    const r = cv.getBoundingClientRect(), hb = document.querySelector('.top').getBoundingClientRect().bottom, y0 = pager().scrollTop + r.top - hb, y1 = pager().scrollTop + r.bottom - innerHeight + 64; // 그림 밖으로는 나가지 않는다
    const go = !aim; aim = [Math.max(0, Math.min(stage.scrollWidth - stage.clientWidth, wx * scale - stage.clientWidth / 2)), Math.max(y0, Math.min(Math.max(y0, y1), pager().scrollTop + r.top + wy * scale - (innerHeight + 46) / 2))]; if (go) requestAnimationFrame(glide); };
  // 손가락이 가리킨 곳까지 미끄러지듯 간다. 한 번에 건너뛰면 휴대폰이 그 자리를 미처 못 그려 하얗게 깜빡인다
  const glide = () => { if (!aim || !cv.isConnected) { aim = null; return; } const dx = aim[0] - stage.scrollLeft, dy = aim[1] - pager().scrollTop, lim = innerHeight * .16, st1 = v => Math.abs(v) < 1.5 ? v : Math.sign(v) * Math.max(1, Math.min(lim, Math.abs(v) * .22));
    if (Math.abs(dx) < 1 && Math.abs(dy) < 1) { aim = null; return; } const x0 = stage.scrollLeft, yy = pager().scrollTop; stage.scrollLeft += st1(dx); pager().scrollTop += st1(dy);
    if (stage.scrollLeft === x0 && pager().scrollTop === yy) { aim = null; return; } requestAnimationFrame(glide); };
  stage.addEventListener('touchstart', () => { aim = null; }, { passive: true });
  mini.onpointerdown = e => { mini.setPointerCapture(e.pointerId); goMini(e); }; mini.onpointermove = e => { if (mini.hasPointerCapture(e.pointerId)) goMini(e); };
  let panes = null, drawn = null, drawnAt = 0, drawnT = 0; const GAP = 8; // panes: 두 줄로 나눠 그릴 때 각 줄이 보여 주는 가로 범위
  const fit = () => {
    const w = stage.clientWidth; let [rx, ry, rw, rh] = focus ? [focus.rect[0] - 4, focus.rect[1] - (focus.row === 'top' ? 4 : 47), focus.rect[2] + 8, focus.rect[3] + (focus.row === 'top' ? 42 : 51)] : [0, 0, fl.w, fl.h];
    if (focus && !focus.parent && w < 760 && focus.seats.length > 1 && focus.seats.length <= 8) { const X = focus.seats.map(s => s.x), a = Math.max(rx, Math.min(...X, focus.door[0]) - 62), b = Math.min(rx + rw, Math.max(...X, focus.door[0]) + 62); rx = a; rw = b - a; } // 사람이 적은 방은 자리 둘레만
    { const np = focus ? (focus.parent || focus).id : null, nt = focus?.parent ? focus.name : null; if (np !== NOPLATE || nt !== NOTEAM) { NOPLATE = np; NOTEAM = nt; bg = null; } }
    VIEW = [rx, ry, rx + rw, ry + rh];
    ROOMBOX = focus ? [Math.max(rx, focus.rect[0]), focus.rect[1], Math.min(rx + rw, focus.rect[0] + focus.rect[2]), focus.rect[1] + focus.rect[3]] : null;
    ox = rx; oy = ry; scale = focus ? Math.min(focus.parent ? 6 : 4.6, w < 760 && w / rw < 1.05 ? 1.5 : w / rw, Math.max(340, window.innerHeight * (w < 760 ? .62 : .76)) / rh * (w < 760 && w / rw < 1.05 ? 1.4 : 1)) : Math.min(1.9, w / fl.w * (fl.spine && w < 760 ? 1.45 : 1)); // 휴대폰은 1.3배 (옆으로 조금 밀어 본다) // 기본은 화면 폭에 맞춘다. 모바일에서 '크게 보기'를 고르면 옆으로 밀어 본다
    if (st.all) scale = Math.min((innerWidth - 12) / fl.w, (innerHeight - 24 - (parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--sat')) || 0)) / fl.h) * (st.z || 1); // 한눈에 보기: 층 전체가 화면에 들어오게
    const dpr = Math.min(window.devicePixelRatio || 1, Math.sqrt((innerWidth < 760 ? 9e6 : 14e6) / Math.max(1, rw * rh * scale * scale))); // 휴대폰 캔버스 넓이 한도
    panes = null;
    const stack = (src, cap) => { scale = Math.min(cap, w / Math.max(...src.map(s => s[2]))); let y = 0; panes = src.map(([sx, sy, sw, sh, cover]) => { const p = [sx, sy, sw, sh, (w - sw * scale) / 2, y, cover || []]; y += sh * scale + GAP; return p; });
      cv.width = w * dpr; cv.height = (y - GAP) * dpr; cv.style.width = w + 'px'; cv.style.height = y - GAP + 'px'; cv.style.margin = '0'; };
    if (false) {}
    else if (!focus && w < 760 && w / fl.w < .5) { // 휴대폰: 층을 두 줄로 나눈다. 위쪽 방들과 아래쪽 방들을 각각 방 사이에서 끊고, 어긋나는 자리는 복도로 채워 방이 잘리거나 두 번 나오지 않게 한다
      const [cy, ch] = fl.corridor, cuts = L => { const a = [...new Set(L.map(r => r.rect[0] + r.rect[2] + 5))].filter(x => x < fl.w - 60); return a.length ? a : [fl.w / 2]; }; // 한 줄을 다 쓰는 방뿐이면 가운데서 나눈다
      let best = null; for (const xt of cuts(fl.rooms.filter(r => r.row === 'top'))) for (const xb of cuts(fl.rooms.filter(r => r.row !== 'top'))) { const m = Math.max(xt, xb, fl.w - Math.min(xt, xb)); if (!best || m < best[0]) best = [m, xt, xb]; }
      const [, xt, xb] = best, X1 = Math.max(xt, xb), X0 = Math.min(xt, xb), T = [0, cy], B = [cy + ch, fl.h - cy - ch];
      stack([[0, 0, X1, fl.h, [xt < X1 && [xt, T[0], X1 - xt, T[1]], xb < X1 && [xb, B[0], X1 - xb, B[1]]].filter(Boolean)], [X0, 0, fl.w - X0, fl.h, [xt > X0 && [X0, T[0], xt - X0, T[1]], xb > X0 && [X0, B[0], xb - X0, B[1]]].filter(Boolean)]], 1.9);
    }
    if (panes) {}
    else { cv.width = rw * scale * dpr; cv.height = rh * scale * dpr; cv.style.width = rw * scale + 'px'; cv.style.height = rh * scale + 'px'; cv.style.margin = '0 auto'; }
    c.setTransform(scale * dpr, 0, 0, scale * dpr, -ox * scale * dpr, -oy * scale * dpr);
    ZS = focus ? scale : 1;
    stage.scrollLeft = focus && !panes ? Math.max(0, (rw * scale - w) / 2) : 0; // 넓은 방은 가운데부터
    { const pk = focus ? 1 : Math.max(1, Math.min(2.9, 13 / (10.5 * scale))); if (Math.abs(pk - PK) > .02) { PK = pk; bg = null; } }
    const fb = main.querySelector('#unfocus'); if (fb) { fb.hidden = !focus; fb.textContent = focus ? `층 전체 (${focus.name})` : ''; }
  };
  fit(); window.addEventListener('resize', fit);
  let sw = 0; new ResizeObserver(() => { if (stage.clientWidth !== sw) { sw = stage.clientWidth; fit(); } }).observe(stage); // 스크롤바가 생기거나 없어져도 다시 맞춘다
  { let d0 = 0, z0 = 1; const dist = e => Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
    stage.addEventListener('touchstart', e => { if (st.all && e.touches.length === 2) { d0 = dist(e); z0 = st.z || 1; } }, { passive: true });
    stage.addEventListener('touchmove', e => { if (!st.all || e.touches.length !== 2 || !d0) return; e.preventDefault();
      const z = Math.max(1, Math.min(4, z0 * dist(e) / d0)), b = stage.getBoundingClientRect(), mx = (e.touches[0].clientX + e.touches[1].clientX) / 2 - b.left, my = (e.touches[0].clientY + e.touches[1].clientY) / 2 - b.top, q = z / (st.z || 1), sx = (stage.scrollLeft + mx) * q - mx, sy = (stage.scrollTop + my) * q - my;
      st.z = z; fit(); stage.scrollLeft = sx; stage.scrollTop = sy; }, { passive: false });
    stage.addEventListener('touchend', () => { d0 = 0; }); }
  const showAll = on => { st.all = on; st.z = 1; if (on) focus = null; main.querySelector('#fwrap').classList.toggle('all', on); document.body.classList.toggle('noscroll', on); fit(); };
  // 한눈에 보기에서 사람을 찾아갈 때: 그 사람이 가운데 오도록 당겨서 본다
  const toward = id => { const S0 = stateAt(W, TL, id, st.mode === 'live' ? realT() : st.T); st.hl = id; if (!S0 || S0.away || S0.floor !== fid) return; st.z = Math.max(st.z || 1, 2.4); fit(); stage.scrollLeft = S0.x * scale - stage.clientWidth / 2; stage.scrollTop = S0.y * scale - stage.clientHeight / 2; };
  // 한눈에 보기에서도 엘리베이터를 누르지 않고 한 층씩 오르내린다
  for (const [cls, k, lab] of [['up', idx - 1, '위층'], ['dn', idx + 1, '아래층']]) { if (!near(k)) continue; const b = document.createElement('button'); b.className = `allnav ${cls}`; b.textContent = cls === 'up' ? '▲' : '▼'; b.setAttribute('aria-label', `${lab} ${near(k)}`);
    b.onclick = () => { KEEPALL = true; location.hash = `#/floor/${near(k)}`; }; // 보던 시각과 속도는 REPLAY 가 이어 준다
    main.querySelector('#fwrap').appendChild(b); }
  main.querySelector('#allv').onclick = main.querySelector('#allf').onclick = () => showAll(true); main.querySelector('#allx').onclick = () => showAll(false); document.body.classList.remove('noscroll'); if (KEEPALL) { KEEPALL = false; showAll(true); }
  main.querySelector('#unfocus').onclick = () => { focus = null; fit(); };

  async function loadDay() {
    { const P = await staffAt(st.day); for (const [i, s] of P) { const w = W.staff.get(i); if (w && w.pid !== s.pid) W.staff.set(i, { ...w, name: s.name, look: s.look, pid: s.pid, personality: s.personality }); } } // 지난날을 볼 때는 그때 그 자리에 있던 사람이 앉아 있다
    const f = await api(`events/${st.day}.json`).catch(() => ({ real: [], demo: [] }));
    evs = [...f.real, ...f.demo].sort((a, b) => a.t.localeCompare(b.t));
    WK = await api(`work/${st.day}.json`).catch(() => ({ products: [] }));
    guests(W, evs);
    TL = timeline(W, evs, st.day);
    actors = new Map(); lastT = null;
    const onFloor = evs.filter(e => [e.actor, e.target, ...(e.with || [])].some(id => W.seatOf(id)?.floor === fid || W.roomFloor.get(id) === fid));
    // 이 층에서 있었던 일을 분류별로. 누르면 그 시각, 그 일이 벌어지는 자리로 간다
    const CAT = [['하루 흐름', []], ['보고·회의', ['report', 'approve', 'reject', 'report_queue', 'meeting', 'consult', 'tour', 'praise', 'reprimand', 'rally']], ['이벤트', ['ceremony']], ['커피챗·식사', ['coffee', 'lunch', 'dinner', 'rest']],
      ['업무·발행', ['work_start', 'work_done', 'forecast_publish', 'report_publish', 'client_request']]];
    const KIND = { report: '보고', approve: '결재', reject: '반려', report_queue: '보고 대기', meeting: '회의', consult: '협의', praise: '칭찬', reprimand: '질책', rally: '아침 구호', ceremony: '행사', coffee: '커피챗', lunch: '점심', dinner: '저녁', rest: '휴게', work_start: '업무', work_done: '업무 완료', forecast_publish: '예측 발행', report_publish: '리포트 발행', client_request: '접수' };
    const nm = id => S.get(id)?.title || '', where = e => fl.rooms.find(r => r.id === e.target)?.name || (S.get(e.target) ? nm(e.target) : '');
    const rl = evs.find(e => e.type === 'rally'), rm = rl ? +rl.t.slice(11, 13) * 60 + +rl.t.slice(14, 16) : 420;
    const flow = [['출근', rm - 24], ['아침 구호', rm - .4], ['아침 보고', rm + 17], ['오후 점검', 840], ['퇴근', 1172], ['야간조', 1345]];
    const isEvent = e => e.type === 'ceremony' || /시상|선정 회의|사내 교육|행사/.test(e.title || ''), EVT = evs.filter(isEvent); // 수상·행사·교육은 어느 층에서 열려도 이벤트 탭에 모은다
    for (const e of EVT) if (!onFloor.includes(e)) onFloor.push(e);
    onFloor.forEach((e, i) => e._i = i);
    const rowsOf = types => types.length ? (types[0] === 'ceremony' ? EVT : onFloor.filter(e => types.includes(e.type))).map(e => `<li><button data-ev="${e._i}"><span class="num">${kstTime(e.t).slice(-5)}</span><b>${esc(nm(e.actor).slice(0, 18))}${(e.with || []).length ? ` 외 ${e.with.length}` : ''}</b><span><i class="tag">${KIND[e.type]}</i> ${esc([where(e), e.title || e.text].filter(Boolean).join(' · ').slice(0, 60))}</span></button>${e.dlg?.length && ['ceremony', 'meeting'].includes(e.type) && (e.kind !== '면접' || e.rec) ? `<button class="ev-v" data-vid="${e._i}" aria-label="영상으로 보기">▶ 영상</button>` : ''}</li>`).join('') || '<li class="small muted" style="padding:10px">이 층에서는 아직 없습니다.</li>'
      : flow.map(([l, m]) => `<li><button data-flow="${m}"><span class="num">${hm(m)}</span><b>${l}</b><span></span></button></li>`).join('');
    const TABS = [...CAT.map(([name, types], i) => ['c' + i, name, types[0] === 'ceremony' ? EVT.length : types.length ? onFloor.filter(e => types.includes(e.type)).length : null]), ['rooms', '부서와 방', fl.rooms.length], ['now', '진행 중 업무', null], ['done', '산출물·결재', null]];
    main.querySelector('#cats').innerHTML = `<div class="ctabs" role="tablist">${TABS.map(([k, name, n]) => `<button role="tab" data-ct="${k}">${name}${n != null ? `<small>${n}</small>` : ''}</button>`).join('')}</div><ul class="cat-l cpanel" id="cpanel" hidden></ul>`;
    const panel = main.querySelector('#cpanel');
    setTab = k => { st.ct = st.ct === k ? null : k; // 같은 탭을 다시 누르거나 다른 곳을 누르면 닫힌다
      main.querySelectorAll('#cats [data-ct]').forEach(b => b.classList.toggle('on', b.dataset.ct === st.ct));
      const ev = st.ct && st.ct[0] === 'c' && st.ct.length === 2; panel.hidden = !ev; if (ev) { panel.innerHTML = rowsOf(CAT[+st.ct[1]][1]); bindRows(); }
      info.hidden = !['rooms', 'now', 'done'].includes(st.ct); info.querySelectorAll('[data-k]').forEach(d => d.hidden = d.dataset.k !== st.ct); };
    main.querySelectorAll('#cats [data-ct]').forEach(b => b.onclick = () => setTab(b.dataset.ct));
    const bindRows = () => {
    main.querySelectorAll('#cats [data-vid]').forEach(b => b.onclick = async () => { const e = onFloor[+b.dataset.vid], M = await import('./meeting.js'), r = W.room.get(e.target); M.playEvent(e, S, { room: r ? `${W.roomFloor.get(r.id)} ${r.name}` : '', minutes: e.minutes }); });
    main.querySelectorAll('#cats [data-flow]').forEach(b => b.onclick = async () => { const T = await goPast(+b.dataset.flow); setMode('replay'); st.T = T; lastT = null; stage.scrollIntoView({ block: 'nearest' }); });
    main.querySelectorAll('#cats [data-ev]').forEach(b => b.onclick = () => { const e = onFloor[+b.dataset.ev], T = mins(e.t);
      setMode('scrub'); st.T = T + .2; lastT = null; st.mode = 'replay'; playLabel(); st.speed = 15; main.querySelector('#spd').hidden = false; main.querySelectorAll('#spd button').forEach(x => x.classList.toggle('on', x.dataset.s === '15')); // 그 장면은 천천히 본다
      const S0 = stateAt(W, TL, e.actor, T + 1); st.hl = e.actor;
      if (S0 && !S0.away && S0.floor && S0.floor !== fid) { const f2 = floors.floors.find(f => f.id === S0.floor), r2 = f2 && roomAt(f2, S0.x, S0.y); location.hash = `#/floor/${S0.floor}?hl=${e.actor}&t=${T}&d=${st.day}${r2 ? `&room=${r2.id}` : ''}`; return; }
      const r2 = S0 && roomAt(fl, S0.x, S0.y) || fl.rooms.find(r => r.id === e.target); focus = r2 || null; fit(); stage.scrollIntoView({ block: 'center' }); setTab(st.ct); });
    };
    { const k = st.ct; st.ct = null; if (k) setTab(k); }
    main.querySelector('#badge').innerHTML = `<span class="tag gold">재연</span>${f.demo.length ? '<span class="tag demo">시뮬레이션 포함</span>' : ''}${f.real.length ? `<span class="tag green">실제 기록 ${f.real.length}건</span>` : ''}`;
  }
  if (days.includes(q.get('d'))) st.day = q.get('d'); else if (keep) st.day = keep.day; main.querySelector('#day').value = st.day; // 날짜 단추도 보고 있는 날에 맞춘다
  await loadDay(); if (st.all && st.hl) setTimeout(() => toward(st.hl)); // 다른 층에서 찾아온 사람
  if (q.get('t') || keep) { st.mode = 'replay'; st.T = keep ? keep.T : +q.get('t') + .2; st.speed = keep ? keep.speed : 15; st.paused = !!keep?.paused; const sp0 = String(st.speed); setTimeout(() => playLabel()); main.querySelector('#spd').hidden = false; main.querySelectorAll('#spd button').forEach(x => x.classList.toggle('on', x.dataset.s === sp0)); main.querySelectorAll('[data-m]').forEach(b => { b.classList.remove('on'); b.classList.add('ghost'); }); }
  onFresh(cv, async () => { if (st.day !== today) return; const a = actors, t = lastT; await loadDay(); actors = a; lastT = t; }); // 보던 자리 그대로 새 일정만 잇는다

  const realT = () => { const n = nowKst(); return n.getHours() * 60 + n.getMinutes() + (n.getSeconds() + n.getMilliseconds() / 1000) / 60; };
  const prevDay = () => days.filter(d => d < today).pop();
  let scrubbed = false;
  const playLabel = () => { const p = main.querySelector('#play'); p.hidden = main.querySelector('#back5').hidden = main.querySelector('#fwd5').hidden = st.mode === 'live'; p.textContent = scrubbed ? '▶ 여기서부터 재생' : st.paused ? '▶ 이어서 재생' : '❚❚ 일시정지'; p.classList.toggle('on', !scrubbed && !st.paused); };
  main.querySelector('#fwd5').onclick = () => { st.T = Math.min(1439, st.T + 5 * st.speed / 60); lastT = null; };
  main.querySelector('#back5').onclick = () => { st.T = Math.max(0, st.T - 5 * st.speed / 60); lastT = null; }; // 지금 속도로 5초 동안 본 만큼
  main.querySelector('#play').onclick = () => { if (scrubbed) setMode('replay'); else { st.paused = !st.paused; playLabel(); } };
  const setMode = m => {
    st.mode = m; main.querySelectorAll('[data-m]').forEach(b => { const on = m === 'live' && b.dataset.m === m; b.classList.toggle('on', on); b.classList.toggle('ghost', !on); });
    if (m === 'replay' && !scrubbed) { st.T = st.day === today && realT() < 6 * 60 + 20 ? 0 : 5 * 60 + 50; lastT = null; } // 새벽에는 자정부터 (05:50부터 돌리면 아직 오지 않은 시각이라 곧바로 실시간으로 돌아간다) // 게이지를 옮겨 둔 자리에서는 거기서부터 이어 본다
    scrubbed = m === 'scrub'; st.paused = false; playLabel();
    main.querySelector('#spd').hidden = m === 'live'; // 실시간에는 재생 속도가 없다
  };
  // 지나간 시각만 보여 준다. 오늘 아직 오지 않은 시각을 고르면 어제의 같은 시각으로 간다
  const goPast = async T => {
    if (st.day === today && T > realT() && prevDay()) { st.day = prevDay(); main.querySelector('#day').value = st.day; main.querySelector('#day').dispatchEvent(new Event('sync')); await loadDay(); }
    return st.day === today ? Math.min(T, realT()) : T;
  };
  // 실시간: 지난날을 보던 중이면 오늘로 돌아와 지금을 보인다
  const goLive = async () => { if (st.day !== today) { st.day = today; const s = main.querySelector('#day'); s.value = today; s.dispatchEvent(new Event('sync')); await loadDay(); } lastT = null; setMode('live'); };
  main.querySelector('#livef').onclick = goLive;
  if (main.querySelector('#plan')) main.querySelector('#plan').onclick = e => { st.preview = !st.preview; bg = null; e.target.textContent = st.preview ? '지금 모습' : '완성 조감도'; e.target.classList.toggle('on', st.preview); };
  main.querySelectorAll('[data-m]').forEach(b => b.onclick = () => { if (b.dataset.m === 'live') return goLive(); if (b.dataset.m === 'replay') scrubbed = false; setMode(b.dataset.m); });
  main.querySelectorAll('#spd button').forEach(b => b.onclick = () => { st.speed = +b.dataset.s; main.querySelectorAll('#spd button').forEach(x => x.classList.toggle('on', x === b)); });
  const rng = main.querySelector('#rng');
  rng.oninput = () => { setMode('scrub'); st.T = st.day === today ? Math.min(+rng.value, realT()) : +rng.value; lastT = null; };
  dayPick(main.querySelector('#day'));
  main.querySelector('#day').onchange = async e => { st.day = e.target.value; await loadDay(); if (st.day !== today) setMode('replay'); };
  main.querySelector('#lab').onchange = e => st.labels = e.target.checked;

  // 이 층에 나타날 수 있는 직원

  const a0 = (id, T) => W.seatOf(id).floor === '1F' && TL.pres.get(id).some(([a]) => T - a < 3 && T >= a); // 1층 직원은 정문으로 들어온다
  function update(T, dt) {
    const jump = lastT == null || Math.abs(T - lastT) > 8;
    const sp = 52 * Math.min(8, Math.max(1, st.speed / 4)); // 걷는 속도 (조금 느리게)
    for (const id of W.staff.keys()) {
      const s = W.staff.get(id), home = W.seatOf(id); if (!home) continue;
      const S0 = stateAt(W, TL, id, T); if (!S0) continue;
      const here = !S0.away && S0.floor === fid && !S0.screen;
      const homeHere = home.floor === fid;
      let a = actors.get(id);
      if (!here && !homeHere && (!a || jump || (a.leave && !a.path.length))) { actors.delete(id); continue; }
      const elev = fl.open ? [fl.elevator[0] + (hash(id) % 14) - 7, fl.elevator[1] + (hash(id + 'e') % 10)] : fl.spine ? [fl.elevator[0] + (hash(id) % 14) - 7, fl.elevator[1] + 30 + (hash(id + 'e') % 10)] : [40 + (hash(id) % 20) - 10, CORR_MID + (hash(id + 'e') % 16) - 8];
      if (!a) {
        if (!here) continue;
        const src = S0.from || (fid === '1F' && a0(id, T) ? W.gate : elev);
        a = { id, x: src[0], y: src[1] + (hash(id) % 22) - 11, path: [], vis: true, phase: hash(id) % 100 / 10, key: '' };
        if (jump) { a.x = S0.x; a.y = S0.y; }
        actors.set(id, a);
      }
      if (here && S0.commute) { // 로비를 지나는 사람의 자리는 시각이 정한다. 화면을 나갔다 와도 같은 길을 다시 걷지 않는다
        const P = [S0.from, ...route(fl, S0.from, S0.commute === 'in' && S0.seat ? S0.seat : [S0.x, S0.y])], L = P.slice(1).map((p, i) => Math.hypot(p[0] - P[i][0], p[1] - P[i][1]));
        let left = S0.f * L.reduce((x, y) => x + y, 0), i = 0; while (i < L.length - 1 && left > L[i]) left -= L[i++];
        const [A, B] = [P[i], P[i + 1]], k = L[i] ? Math.min(1, left / L[i]) : 1, dx = B[0] - A[0], dy = B[1] - A[1];
        Object.assign(a, { x: A[0] + dx * k, y: A[1] + dy * k + hash(id) % 22 - 11, path: [], key: '', vis: true, moving: true, leave: false, dir: Math.abs(dx) > Math.abs(dy) ? 'side' : dy < 0 ? 'back' : 'front', flip: dx < 0, state: S0, here: true }); a.phase += dt * 7.5;
        continue;
      }
      const tgt = here ? [S0.x, S0.y] : (fid === '1F' || fid === 'A1') && /퇴근|오후 반차/.test(S0.why) && W.door(W.staff.get(id)).floor === fid ? W.door(W.staff.get(id)).gate : elev;
      a.leave = !here;
      const key = tgt.map(Math.round).join(',');
      if (jump) { a.x = tgt[0]; a.y = tgt[1]; a.path = []; a.vis = here; a.key = key; }
      else if (key !== a.key) { a.key = key; a.path = route(fl, [a.x, a.y], tgt); if (here) a.vis = true; }
      a.moving = false;
      if (a.path.length) {
        const p = a.path[0], dx = p[0] - a.x, dy = p[1] - a.y, d = Math.hypot(dx, dy), hurry = a.leave ? 2.3 : 1, step = sp * dt * hurry; // 출퇴근길에는 걸음이 빠르다
        if (d <= step) { a.x = p[0]; a.y = p[1]; a.path.shift(); a.moving = a.path.length > 0; } /* 모퉁이를 돌 때도 걷는 중이다 */
        else { a.x += dx / d * step; a.y += dy / d * step; a.moving = true; a.dir = Math.abs(dx) > Math.abs(dy) ? 'side' : dy < 0 ? 'back' : 'front'; a.flip = dx < 0; }
        a.phase += dt * 4.4 * (a.leave ? 1.7 : 1);
      }
      if (!a.path.length && !here) a.vis = false; // 정문에 닿으면 나가고 엘리베이터에 닿으면 탄다. 시간이 남았다고 그 앞에 서 있지 않는다
      a.state = S0; a.here = here;
    }
    const party = new Map(); // 같은 대본을 나누는 사람들. 모두 자리에 닿아야 첫마디가 나온다
    for (const a of actors.values()) { const S0 = a.state, d = a.here && S0.iv?.role !== 'crowd' && (S0.iv ? S0.iv.ev.dlg : S0.dlg); if (d?.length) (party.get(d) || party.set(d, []).get(d)).push(a); }
    for (const [d, L] of party) {
      if (jump) TALK.delete(d);
      const iv = L[0].state.iv, s0 = iv ? mins(iv.ev.t) : null; // 안내를 받아 먼저 온 손님은 시작 시각까지 기다린다
      if (T < s0 || L.some(a => a.path.length) && !(TALK.get(d) <= T)) { TALK.set(d, Infinity); for (const a of L) { a.state.say = null; a.state.talk = false; } }
      else if (TALK.get(d) === Infinity) TALK.set(d, T);
      else if (iv && !TALK.has(d)) TALK.set(d, s0);
    }
  }

  function render(T, now) {
    const hour = Math.floor(local(T) / 60);
    const w = wx(br ? fid : 'SEL', st.day, T), wk = (garden ? Math.floor(local(T) / 10) : hour) + (w?.kind || ''); /* 옥상은 해가 기우는 것이 보이게 10분마다 다시 그린다 */
    if (garden) { const stage = st.preview ? 5 : gardenStage(garden, `${st.day}T${hm(T)}`), month = +st.day.slice(5, 7); const fair = evs.find(e => e.type === 'ceremony' && e.target === 'roof_garden' && T >= mins(e.t) - 38 && T <= mins(e.t) + (e.dur || 20) + 15)?.title || null; if (GD?.stage !== stage || GD?.month !== month || GD?.props !== fair) bg = null; // 행사 앞뒤로만 무대와 소품이 놓인다
      const show = [...TL.by.values()].some(l => l.some(iv => iv.at === 'roof_garden' && iv.role === 'crowd' && T >= iv.s && T < iv.e));
      const cutter = evs.find(e => e.type === 'ceremony' && e.target === 'roof_garden' && /개소식/.test(e.title || '') && T >= mins(e.t) - 6 && T < mins(e.t) + (e.dur || 15));
      GD = { day: st.day, at: Math.floor(local(T) / 10) / 6, props: fair, cut: cutter ? (T - mins(cutter.t) - .6) * 5 < 0 ? 0 : (T - mins(cutter.t) - .6) * 5 : null, stage, month, hour, w, style: garden.style || '숲', name: garden.name || (st.preview ? '옥상정원' : ''), fire: show || hour >= 17, grill: show && evs.some(e => e.target === 'roof_garden' && /바비큐/.test(e.title || '') && T >= mins(e.t) && T < mins(e.t) + (e.dur || 30)) }; }
    if (!bg || bgHour !== wk) { bg = paintBackground(fl, hour, books, w); bgHour = wk; }
    c.clearRect(0, 0, fl.w, fl.h);
    c.drawImage(bg, 0, 0, fl.w, fl.h);
    const t = now / 1000;
    if (onSite(SITES, fid, st.day).length) drawSite(c, fl, SITES, st.day, T, t); // 외부 업체의 공사 현장
    // 특수 방: 전광판, 서버 LED, 화상 벽, 라이브러리
    for (const r of fl.rooms) {
      const [x, y, w] = r.rect;
      if (r.type === 'garden') gardenLife(c, r, t, GD);
      if (r.type === 'board' && summary) {
        c.fillStyle = '#0b0d10'; c.fillRect(x + 20, y + 6, w - 40, 20);
        const flash = TL.marks.some(m => m.kind === 'forecast_publish' && T >= m.s && T < m.s + 4);
        c.save(); c.beginPath(); c.rect(x + 22, y + 7, w - 44, 18); c.clip();
        c.font = '500 9.9px "Pretendard Variable"'; c.textAlign = 'left';
        const items = summary.cards.map(k => `${k.ticker} ${k.m12?.p_up ?? '-'}%`), span = items.length * 62, off = (t * 30) % span;
        items.forEach((s, i) => { c.fillStyle = flash ? '#ffe7a8' : '#f3b75b'; c.fillText(s, x + 24 + i * 62 - off, y + 19); c.fillText(s, x + 24 + i * 62 - off + span, y + 19); });
        c.restore();
        c.fillStyle = '#e2c27a'; c.font = '600 7.7px "Pretendard Variable"'; c.fillText('12M P(UP) · QUANT BASELINE', x + 24, y + 33);
      }
      if (r.type === 'server') for (let i = 0; i < Math.floor((w - 40) / 46); i++) for (let j = 0; j < 2; j++) for (let k = 0; k < 7; k++) {
        const on = Math.sin(t * 3 + i * 1.7 + j * 2.3 + k) > 0.2;
        c.fillStyle = on ? ((i + k) % 5 ? '#5fd39a' : '#e9b85a') : '#2b3a33'; c.fillRect(x + 50 + i * 46, y + 37 + j * 100 + k * 9, 2, 2);
      }
      if (r.id === 'library') { // 발행된 리포트의 금색 책등은 1F 리포트 라이브러리에만 꽂힌다
        const pub = TL.marks.filter(m => m.kind === 'report_publish' && m.s <= T);
        const cap = Math.max(1, Math.floor((w - 56) / 8)); // 책장 폭만큼만 꽂고 넘치면 아래 칸으로, 세 칸이 차면 최근 것만
        pub.slice(-cap * 3).forEach((m, i) => { c.fillStyle = T - m.s < 10 ? `rgba(255,220,140,${0.6 + Math.sin(t * 5) * 0.3})` : '#c9a24b'; c.fillRect(x + 28 + (i % cap) * 8, y + 22 + Math.floor(i / cap) * 52, 6, 32); });
      }
      if (r.type === 'video') {
        r.seats.forEach(s => {
          const S0 = stateAt(W, TL, s.id, T), on = S0?.on, sw = 96, sh = 64;
          c.fillStyle = on ? '#27384a' : '#14171c'; rr(c, s.x - sw / 2, s.y - 8, sw, sh, 3); c.fill(); c.strokeStyle = '#c9a24b'; c.lineWidth = 0.8; c.stroke();
          const p = W.staff.get(s.id);
          if (on) { c.save(); c.beginPath(); c.rect(s.x - sw / 2 + 2, s.y - 6, sw - 4, sh - 4); c.clip(); c.translate(s.x, s.y + 62); c.scale(1.3, 1.3); drawChar(c, p.look, { mood: S0.iv ? 'smile' : null }); c.restore(); }
          c.fillStyle = 'rgba(0,0,0,.6)'; c.fillRect(s.x - sw / 2 + 2, s.y + sh - 20, sw - 4, 12);
          c.fillStyle = on ? '#e2c27a' : '#6f675a'; c.font = '600 8.8px "Pretendard Variable"'; c.textAlign = 'center';
          c.fillText(p.title.replace(' 사무소장', '') + (on ? '' : ' · 오프라인'), s.x, s.y + sh - 11);
        });
      }
      if (r.type === 'meeting' && r.spots) { // 회의 중이면 문에 안건 표시
        const mt = TL.marks; const live = [...TL.by.values()].flat().find(iv => iv.role === 'present' && iv.at === r.id && T >= iv.s && T < iv.e);
        if (live) {
          const [dx, dy] = r.door, top = r.row === 'top';
          c.fillStyle = '#3ba272'; c.beginPath(); c.arc(dx + 26, top ? dy - 8 : dy + 8, 3, 0, 7); c.fill();
          c.fillStyle = '#fffdf8'; c.font = '600 8.8px "Pretendard Variable"'; c.textAlign = 'center';
          const [sx, sy, sw, sh] = r.spots.screen; c.fillStyle = '#3b6fa0'; c.fillRect(sx + 1, sy + 1, sw - 2, sh - 2);
          c.fillStyle = 'rgba(15,14,12,.8)'; const tt = (live.ev.title || '회의') + ' 중'; const tw = c.measureText(tt).width + 12;
          rr(c, dx - tw / 2, top ? dy - 44 : dy + 28, tw, 13, 3); c.fill(); c.fillStyle = '#e2c27a'; c.fillText(tt, dx, top ? dy - 34.5 : dy + 37.5);
        }
      }
      if (r.id === 'window_desk') {
        const req = TL.marks.find(m => m.kind === 'client_request' && T >= m.s && T < m.e);
        if (req) { c.fillStyle = '#fffdf8'; c.save(); c.translate(r.door[0], r.door[1] - 26); c.rotate(Math.sin(t * 2) * 0.1); c.fillRect(-7, -9, 14, 18); c.fillStyle = '#7a2a2f'; c.fillRect(-4, -5, 8, 2); c.restore(); }
      }
    }
    // 캐릭터와 책상: y 순서로
    const draws = [];
    if (!tight.size) for (const r of fl.rooms) { const ys = [...new Set(r.seats.filter(s => !s.screen).map(s => s.y))].sort((a, b) => a - b); tight.set(r.id, ys.some((y, i) => i && y - ys[i - 1] < 62)); } // 줄 사이가 좁은 방은 이름표를 한 줄로
    for (const r of fl.rooms) if (r.type === 'cafe' || r.type === 'kitchen') for (const s of r.seats) {
      const a = actors.get(s.id); if (a?.vis && Math.hypot(a.x - s.x, a.y - s.y) < 30) continue;
      const st0 = stateAt(W, TL, s.id, T), t2 = st0?.why || '자리 비움'; c.font = '700 9.4px "Pretendard Variable"'; c.textAlign = 'center'; const tw = c.measureText(t2).width + 12;
      draws.push({ y: s.y + 20, f: () => { c.font = '700 9.4px "Pretendard Variable"'; c.textAlign = 'center'; c.fillStyle = '#cfc4ae'; rr(c, s.x - tw / 2, s.y - 8, tw, 14, 2.5); c.fill(); c.strokeStyle = '#8a7440'; c.lineWidth = .8; c.stroke(); c.fillStyle = '#4a3420'; c.fillText(t2, s.x, s.y + 2.4); } });
    }
    for (const r of fl.rooms) for (const s of r.seats) if (!s.screen && r.type !== 'cafe' && r.type !== 'kitchen') {
      const a = actors.get(s.id), on = a?.vis && a.state?.type && !a.moving && Math.hypot(a.x - s.x, a.y - s.y) < 2;
      const atSeat = a?.vis && Math.hypot(a.x - s.x, a.y - s.y) < 12, st0 = stateAt(W, TL, s.id, T);
      const why = atSeat || !st0 ? null : st0.why || '자리 비움';
      let where = null; // 자리를 비운 사람이 지금 있는 곳
      if (why && !st0.away && st0.floor) { const f2 = st0.floor === fid ? fl : floors.floors.find(f => f.id === st0.floor), r2 = f2 && roomAt(f2, st0.x, st0.y); if (st0.floor !== fid || (r2 && r2.id !== r.id)) where = `${st0.floor !== fid ? st0.floor + ' ' : ''}${r2 ? r2.name : '복도'}`; }
      const p = W.staff.get(s.id), plate = p && (p.dept === 'HR' ? `${p.id === 'hr_5' ? 'Miru' : p.name.split(' ')[0]}님` : `${p.role || RANK[p.rank] || ''}${p.role || RANK[p.rank] ? ' ' : ''}${p.rank === 'C-Level' ? p.title + ' ' : ''}${p.name.split(' ').pop()}`); // HR은 직급 없이 이름에 '님'
      const doll = (r.vibe?.chat ?? 0) >= 0.3 && hash(s.id + 'doll') % 4 === 0 ? DOLLS[hash(s.id) % DOLLS.length] : null; // 분위기가 밝은 방일수록 책상에 인형이 있다
      draws.push({ y: s.y + 0.5, f: () => drawDesk(c, s, on, t, s.big, why, plate, doll, where, fl.spine ? 1 : tight.get(r.id) ? 0 : 2) });
    }
    for (const a of actors.values()) {
      if (!a.vis || (a.state?.inside && !a.path.length)) continue;
      liveMood.set(a.id, shown(a.id, a.state?.mood || (a.state?.filler || a.state?.cheer ? 'smile' : null))); // 프로필과 같은 표정을 쓴다
      const s = W.staff.get(a.id), S0 = a.state || {};
      const seated = !a.moving && S0.sit && Math.hypot(a.x - S0.x, a.y - S0.y) < 2;
      draws.push({
        y: a.y, a, f: () => {
          c.save(); c.translate(a.x, a.y);
          if (st.hl === a.id) { c.strokeStyle = `rgba(27,79,156,${0.65 + Math.sin(t * 5) * 0.35})`; c.lineWidth = 2.6; c.beginPath(); c.ellipse(0, 0, 18, 6, 0, 0, 7); c.stroke(); const by = -58 + Math.sin(t * 4) * 3; c.fillStyle = '#1b4f9c'; c.beginPath(); c.moveTo(-7, by - 9); c.lineTo(7, by - 9); c.lineTo(0, by); c.closePath(); c.fill(); } // 찾아온 사람: 머리 위 화살표
          const dir = a.moving ? a.dir : seated && S0.face === 'back' ? 'back' : S0.face === 'back' ? 'back' : S0.face === 'left' || S0.face === 'right' ? 'side' : 'front';
          const still = !a.moving;
          const lap = seated && S0.lap, pc = (y, lit) => { rr(c, -9, y, 18, 11, 1.6); c.fillStyle = '#3c4550'; c.fill(); rr(c, -7.6, y + 1.3, 15.2, 8.2, 1); c.fillStyle = lit ? '#9fd0ee' : '#59636f'; c.fill(); c.fillStyle = lit ? '#3c6e93' : '#cfd7df'; if (lit) for (let j = 0; j < 3; j++) c.fillRect(-5.6, y + 3 + j * 1.9, 8 + (j * 3) % 4, .9); else { c.beginPath(); c.arc(0, y + 5.4, 1.2, 0, 7); c.fill(); } }; // 빌린 방에 들고 온 노트북
          if (lap && dir === 'back') pc(-49, true);
          drawChar(c, s.look, { dir, flip: a.moving ? a.flip : S0.face === 'left', walk: a.moving ? a.phase : null, bag: !!S0.commute, ...(S0.commute ? outfit(wx(br ? fid : 'SEL', st.day, T)) : garden ? { ...outfit(wx('SEL', st.day, T)), umbrella: null } : {}), t: t + (hash(a.id) % 50) / 7, sit: seated,
            type: seated && S0.type, lap: seated && S0.lap, hold: still ? S0.hold : S0.iv?.role === 'office' || S0.iv?.role === 'queue', cup: still && S0.cup, cheer: still && S0.cheer, talk: still && S0.talk, point: still && S0.point && !S0.say,
            mood: still && S0.say && !S0.cheer && S0.mood !== 'sad' && S0.mood !== 'stern' ? 'talk' : liveMood.get(a.id) });
          if (lap && dir === 'front') pc(4, false);
          if (still && !S0.fx && temper(a.id) === 'sad' && soc.people[a.id].stress > .62 && Math.sin(t * 0.7 + hash(a.id)) > 0.6) drawEmote(c, 'sweat', t); // 많이 지친 사람은 가끔 진땀
          if (still && S0.fx) drawEmote(c, S0.fx.fx, t);
          if (S0.award && !a.moving) { const X = S0.face === 'left' ? -13 : S0.face === 'right' ? 13 : 0; c.fillStyle = '#e8b84a'; c.beginPath(); c.moveTo(X - 6, -24); c.lineTo(X + 6, -24); c.quadraticCurveTo(X + 5, -15, X + 1.5, -14); c.lineTo(X + 1.5, -11); c.lineTo(X + 4.5, -9); c.lineTo(X - 4.5, -9); c.lineTo(X - 1.5, -11); c.lineTo(X - 1.5, -14); c.quadraticCurveTo(X - 5, -15, X - 6, -24); c.fill(); c.strokeStyle = '#8a6413'; c.lineWidth = .9; c.stroke(); c.fillStyle = 'rgba(255,255,255,.65)'; c.fillRect(X - 3.6, -22, 1.6, 5); } // 상패
          else if (still && S0.iv?.role === 'listen' && S0.iv.ev.type === 'consult' && !S0.say) drawEmote(c, 'dots', t);
          else if (still && S0.filler === 'stretch') drawEmote(c, 'note', t);
          c.restore();
        }
      });
    }
    draws.sort((p, q) => p.y - q.y).forEach(d => d.f());
    // 화장실 사용 중 표시
    for (const r of fl.rooms) if (r.type === 'wc') for (const [px, py] of r.spots.stand) {
      const use = [...actors.values()].some(a => a.state?.inside && !a.path.length && Math.abs(a.x - px) < 4 && Math.abs(a.y - py) < 4);
      c.fillStyle = use ? '#d05555' : '#5fd39a'; c.beginPath(); c.arc(px, py - 45, 2.6, 0, 7); c.fill();
    }
    drawSigns(c);
    // 이름표와 말풍선은 맨 위에. 업무 대화가 잡담보다 먼저 자리를 잡는다
    { const hr = fl.rooms.find(r => r.type === 'hall'), hm2 = e => +e.t.slice(11, 13) * 60 + +e.t.slice(14, 16), he = hr && evs.find(e => e.target === hr.id && e.title && T >= hm2(e) - 40 && T <= hm2(e) + (e.dur || 20) + 15); if (he) hallDress(c, hr, he.title); } // 행사 앞뒤로 강당을 그 행사에 맞게 꾸민다
    const win = Math.max(1.6, st.speed * 5 / 60), tags = [...(miniBox ? [miniBox] : []), ...BLOCK], nOver = miniBox ? 1 : 0, talks = [], soft = []; // soft: 사람 얼굴과 팻말. 자리가 있으면 피한다
    for (const r of fl.rooms) { if (r.id === 'quant_room' || r.id === 'macro_desk') soft.push([r.rect[0], r.rect[1], r.rect[2], 46]); if (fl.spine) for (const s of r.seats) if (!s.screen) soft.push([s.x - 28, s.y + 3, 56, 23]); } // 벽 화면과 책상 이름표
    if (focus) { const [ex, ey] = focus.door; tags.push([ex - 32, ey - 54, 64, 108]); }
    for (const r of fl.rooms) if (r.seats.length && !focus) tags.push([r.rect[0] + 28, r.rect[1] + r.rect[3] - 26, 110, 24]);
    for (const a of actors.values()) {
      if (!a.vis || (a.state?.inside && !a.path.length)) continue;
      const s = W.staff.get(a.id), S0 = a.state || {}, k = s.look.h || 1;
      const lift = S0.sit && !a.moving ? 5 : 0, active = S0.iv && S0.iv.bubble !== false;
      const head = ['회장', '부회장', 'C-Level', '과장', '연구소장', '부소장', '감사본부장', '지사장'].includes(s.rank);
      const hov = st.hover === a.id || st.hl === a.id, busy = S0.iv && ['meet', 'cheer'].includes(S0.iv.role);
      const topY = a.y - 47 * k + lift - (S0.fx && !a.moving ? 20 : 0), named = st.labels || hov || (head && !busy) || (active && !S0.commute && !['work', 'gather'].includes(S0.iv.role)); // 둘러앉은 자리에서는 이름을 말풍선에 단다 (머리마다 달면 이름표가 쌓여 말풍선이 멀리 밀린다)
      const out = ROOMBOX && (a.x < ROOMBOX[0] - 4 || a.x > ROOMBOX[2] + 4 || a.y < ROOMBOX[1] - 4 || a.y > ROOMBOX[3] + 24); // 방에 들어가 있으면 방 밖 사람의 이름표와 말은 띄우지 않는다
      const speaks = !a.moving && !hov && !st.labels && ((S0.say && !S0.say.quiet) || (active && !S0.iv.ev.dlg && T - S0.iv.s < win && S0.iv.ev.text)); // 말하는 사람의 이름은 말풍선에 단다. 꼬리는 누구든 머리를 가리킨다
      const ly = named && !speaks && !out ? label(c, a.x, topY - 2, s, hov, tags, nOver) : null;
      if (fav.has(a.id)) { c.font = '700 13px "Pretendard Variable"'; c.textAlign = 'center'; c.lineWidth = 2.5; c.strokeStyle = '#fff'; c.strokeText('★', a.x + 13, topY + 8); c.fillStyle = '#e8a317'; c.fillText('★', a.x + 13, topY + 8); } // 관심 직원
      let tagY = topY - 8;
      if (S0.tag && !a.moving) { c.font = '700 9.4px "Pretendard Variable"'; const tw = c.measureText(S0.tag).width + 10; if (S0.sit) for (const r of fl.rooms) for (const q of r.seats) if (q.y < a.y - 20 && Math.abs(q.x - a.x) < 34 + tw / 2) tagY = Math.max(tagY, Math.min(topY + 2, q.y + 29)); // 머리 위에 붙인다. 윗줄 명패가 닿으면 그만큼만 내린다
        c.fillStyle = '#c9524a'; rr(c, a.x - tw / 2, tagY, tw, 13, 6); c.fill(); c.fillStyle = '#fff'; c.textAlign = 'center'; c.fillText(S0.tag, a.x, tagY + 9.6); tags.push([a.x - tw / 2, tagY, tw, 13]); }
      soft.push([a.x - 12, topY + 3, 24, 26]);
      if (a.moving) continue;
      const y = (ly ?? topY) - 2 - (S0.tag ? Math.max(0, topY - tagY) : 0);
      if (out) continue;
      if (tags.slice(0, nOver).some(([bx, by, bw, bh]) => a.x > bx && a.x < bx + bw && a.y - 20 > by && a.y - 20 < by + bh)) continue; // 미니맵 같은 창에 가려진 사람의 말은 띄우지 않는다
      if (S0.say && !S0.say.quiet) talks.push([S0.iv ? 0 : 2, a.x, y, S0.say.text, S0.say.all ? 'cheer' : S0.mood, shortTitle(s.title), topY, speaks]);
      else if (active && !S0.iv.ev.dlg && T - S0.iv.s < win && S0.iv.ev.text) talks.push([1, a.x, y, S0.iv.ev.text, S0.mood, shortTitle(s.title), topY, speaks]);
    }
    const say = talks.sort((p, q) => p[0] - q[0]).map(([, x, y, tx, tone, who, head, chip]) => bubble(c, x, y, tx, tone, fl.w, tags, soft, who, head, chip)).filter(Boolean);
    say.sort((p, q) => q.far - p.far).forEach(b => b.draw()); // 꼬리가 긴 것부터 그려, 긴 꼬리가 남의 말을 가리지 않고 뒤로 지나가게 한다
    // 밤
    const present = [...actors.values()].filter(a => a.vis).length;
    if (!garden && (hour < 6 || hour >= 20)) { // 옥상은 제 밤하늘과 불빛이 있다
      c.fillStyle = 'rgba(8,10,22,.26)'; c.fillRect(0, 0, fl.w, fl.h);
      for (const a of actors.values()) if (a.vis && !a.path.length) { const g = c.createRadialGradient(a.x, a.y - 20, 2, a.x, a.y - 20, 50); g.addColorStop(0, 'rgba(255,214,140,.2)'); g.addColorStop(1, 'rgba(255,214,140,0)'); c.fillStyle = g; c.fillRect(a.x - 50, a.y - 70, 100, 100); }
    }
    if (!present && garden) { c.fillStyle = hour < 6 || hour >= 18 ? '#f3e7cf' : '#4a3826'; c.textAlign = 'left'; c.font = '600 11px "Pretendard Variable"'; c.fillText(['건물관리본부가 설계를 앞두고 있습니다', '설계안을 바닥에 옮기는 중입니다', '방수와 데크 공사 중입니다', '나무와 꽃을 심는 중입니다', '불을 달고 마무리하는 중입니다', '지금은 올라온 사람이 없습니다'][GD.stage], 84, fl.h - 30); }
    else if (!present && fl.spine) { // 세로 배치: 엘리베이터 홀 벽에 적는다 (자리와 이름표를 가리지 않게)
      c.fillStyle = '#ffb35c'; c.textAlign = 'left'; c.font = '600 11px "Pretendard Variable"'; c.fillText(TL.wd === 0 ? '일요일, 사무실이 비어 있습니다' : fl.branch ? '지금은 모두 퇴근했습니다' : '지금은 이 층에 아무도 없습니다', fl.spine[0] + fl.spine[1] + 14, 64);
    } else if (!present && fid !== 'A2') {
      c.fillStyle = 'rgba(15,14,12,.72)'; rr(c, fl.w / 2 - 170, fl.h / 2 - 28, 340, 56, 4); c.fill();
      c.strokeStyle = '#8a7440'; c.stroke(); c.fillStyle = '#e8e2d5'; c.textAlign = 'center'; c.font = '500 15.4px "Pretendard Variable"';
      c.fillText(TL.wd === 0 ? '일요일, 사무실이 비어 있습니다' : '지금은 이 층에 아무도 없습니다', fl.w / 2, fl.h / 2 - 4);
      c.font = '13.2px "Pretendard Variable"'; c.fillStyle = '#a39a86'; c.fillText('아래 "이날 처음부터"로 하루를 다시 볼 수 있습니다', fl.w / 2, fl.h / 2 + 16);
    }
  }

  const info = main.querySelector('#info'); info.hidden = true;
  const away = e => { if (!cv.isConnected) return document.removeEventListener('click', away); if (st.ct && !e.target.closest('#cats, #info')) setTab(st.ct); }; document.addEventListener('click', away);
  let infoKey = '';
  function renderInfo(T) {
    const act = [];
    for (const a of actors.values()) if (a.vis && a.state?.iv && a.state.iv.bubble !== false && a.state.iv.ev.text) act.push(a);
    act.sort((p, q) => p.state.iv.s - q.state.iv.s);
    const done = evs.filter(e => mins(e.t) <= T && ['approve', 'reject', 'forecast_publish', 'report_publish', 'work_done'].includes(e.type) && (W.seatOf(e.actor)?.floor === fid || W.roomFloor.get(e.target) === fid)).slice(-8).reverse();
    const key = act.map(a => a.id + a.state.iv.s).join() + '|' + done.length + '|' + Math.floor(T / 5);
    if (key === infoKey) return; infoKey = key;
    const members = r => r.seats.length;
    // 따로 잡힌 일정이 없어도 자리에 있는 사람은 늘 맡은 일을 하고 있다: 담당 업무(키워드)로 보여 준다
    const desk = () => { const at = [...actors.values()].filter(a => a.vis && !a.path.length && !a.state?.iv).slice(0, 8);
      return at.length ? at.map(a => { const s = W.staff.get(a.id), k = (s.duties || [])[0] || '담당 업무';
        return `<div class="task" data-id="${a.id}"><span class="tm">상시</span><span><span class="who">${esc(s.title)}</span> · ${esc(k)} 중 <span class="tag demo">시뮬레이션</span></span></div>`; }).join('')
        : '<p class="small muted">지금은 이 층에 사람이 없습니다. 업무는 다른 층과 해외 지사에서 이어집니다.</p>'; };
    const sec = (k, t, n, html) => `<div class="info-b" data-k="${k}" ${st.ct === k ? '' : 'hidden'}>${html}</div>`;
    info.innerHTML = sec('rooms', '부서와 방', fl.rooms.length + '곳', `<ul class="dept-list">${fl.rooms.map(r => `<li><span>${esc(r.name)}</span><span class="num faint">${members(r) ? members(r) + '명' : ''}</span></li>`).join('')}</ul>`)
      + sec('now', '진행 중 업무', `${md(st.day)} ${hm(T)}`, act.length ? act.slice(0, 12).map(a => { const iv = a.state.iv, s = W.staff.get(a.id); return `<div class="task" data-id="${a.id}"><span class="tm">${hm(iv.s)}</span><span><span class="who">${esc(s.title)}</span> · ${esc(iv.ev.text)} ${iv.demo ? '<span class="tag demo">시뮬레이션</span>' : '<span class="tag green">실제</span>'}${iv.ev.ref ? ` <a class="small" style="color:var(--acc)" href="${esc(iv.ev.ref)}">산출물 →</a>` : ''}</span></div>`; }).join('') : desk())
      + sec('done', '오늘 산출물·결재', done.length + '건', done.length ? done.map(e => `<div class="task" data-id="${e.actor}"><span class="tm">${kstTime(e.t)}</span><span>${esc(S.get(e.actor)?.title)} · ${esc(e.text)} ${e.demo ? '<span class="tag demo">시뮬레이션</span>' : '<span class="tag green">실제</span>'}${e.ref ? ` <a class="small" style="color:var(--acc)" href="${esc(e.ref)}">보기 →</a>` : ''}</span></div>`).join('') : '<p class="small muted">아직 없습니다.</p>');
    info.querySelectorAll('.task').forEach(el => el.onclick = e => {
      if (e.target.closest('a')) return;
      st.hl = el.dataset.id; const a = actors.get(st.hl);
      if (a) stage.scrollTo({ left: a.x * scale - stage.clientWidth / 2, behavior: 'smooth' });
    });
  }

  // 클릭 · 호버
  const atLift = (x, y) => { const k = st.all ? 2.2 : 1; return fl.open ? Math.abs(x - fl.elevator[0]) < 38 * k && y > fl.elevator[1] - 84 * k : fl.spine ? Math.abs(x - fl.elevator[0]) < 40 * k && y < 72 * (st.all ? 1.5 : 1) : x < 80 * (st.all ? 1.5 : 1) && Math.abs(y - CORR_MID) < 80 * (st.all ? 1.5 : 1); }; // 한눈에 보기에서는 그림이 작아 손가락이 닿는 넓이를 키운다
  const atBridge = (x, y) => (fid === '3F' || fid === 'A3') && (fl.bridge ? Math.abs(x - fl.bridge[0]) < 34 && Math.abs(y - fl.bridge[1]) < 34 : x > fl.w - 40 && Math.abs(y - CORR_MID) < 50);
  const atDoor = (x, y) => focus && (focus.side ? Math.abs(x - (focus.door[0] - focus.side * 26)) < 26 && Math.abs(y - focus.door[1]) < 30 : Math.abs(x - focus.door[0]) < 30 && (focus.row === 'top' ? y > focus.door[1] - 14 : y < focus.door[1] + 14));
  const pick = e => {
    const r = cv.getBoundingClientRect(), k = parseFloat(cv.style.width) / r.width || 1, cx = (e.clientX - r.left) * k, cy = (e.clientY - r.top) * k, pi = panes ? panes.findIndex(p => cy >= p[5] && cy <= p[5] + p[3] * scale && cx >= p[4] && cx <= p[4] + p[2] * scale) : 0, P = panes && panes[pi], x = panes ? (P ? (cx - P[4]) / scale + P[0] : -1e4) : cx / scale + ox, y = panes ? (P ? (cy - P[5]) / scale + P[1] : -1e4) : cy / scale + oy; // k: 화면에 실제로 그려진 크기와의 비. 두 줄로 나눠 그릴 때는 어느 줄인지 본다
    let best = null;
    for (const a of actors.values()) { const m = a.path.length ? 10 : 0; if (a.vis && x > a.x - 13 - m && x < a.x + 13 + m && y > a.y - 48 - m && y < a.y + 4 + m) if (!best || a.y > best.y) best = a; } // 걷는 사람(출퇴근)은 움직이니 누르는 범위를 넓힌다
    return { a: best, x, y, pi };
  };
  cv.onmousemove = e => {
    if (matchMedia('(hover: none)').matches) return;
    const { a, x, y } = pick(e); st.hover = a?.id || null; cv.style.cursor = a ? 'pointer' : 'default';
    if (a) {
      const s = W.staff.get(a.id), S0 = a.state || {}, p = soc?.people?.[a.id], r = cv.getBoundingClientRect();
      const now = S0.iv?.ev?.text || S0.why || ({ coffee: '커피 마시는 중', window: '창밖 보는 중', chat: '잠깐 잡담', wc: '화장실 가는 길', stretch: '기지개' })[S0.filler] || ''; // 자리에 앉아 있으면 일하는 중이라 따로 적지 않는다
      tip(personCard(s, now, p), r.left + (a.x - ox) * scale, r.top + (a.y - 50 - oy) * scale, true);
    }
    else {
      if (atDoor(x, y)) { cv.style.cursor = 'pointer'; tip('<b>방문</b><br><span class="small muted">누르면 밖으로 나갑니다</span>', e.clientX, e.clientY); return; }
      const r = roomAt(fl, x, y);
      if ((r && r.type === 'meeting') || r?.seats.some(s => !s.screen && Math.abs(s.x - x) < 26 && y > s.y - 38 && y < s.y + 28) || atLift(x, y) || (atBridge(x, y))) cv.style.cursor = 'pointer';
      tip(null);
    }
  };
  cv.onmouseleave = () => { st.hover = null; tip(null); };
  const doing = S0 => S0.iv?.ev?.text || S0.why || ({ coffee: '커피 마시는 중', window: '창밖 보는 중', chat: '잠깐 잡담', wc: '화장실 가는 길', stretch: '기지개' })[S0.filler] || '';
  const showPerson = (a, e) => { tip(null); if (!touch()) return openProfile(a.id); const r = cv.getBoundingClientRect(); popover(personCard(W.staff.get(a.id), doing(a.state || {}), soc?.people?.[a.id], true), e.clientX, e.clientY, { x: r.left + (a.x - ox) * scale, top: r.top + (a.y - 52 - oy) * scale, bottom: r.top + (a.y + 22 - oy) * scale }); };
  cv.onclick = e => {
    const { a, x, y, pi } = pick(e);
    if (st.all && !atLift(x, y)) { // 한눈에 보기에서는 엘리베이터와 사람, 빈자리만 눌린다 (방에는 들어가지 않는다)
      if (a) return showPerson(a, e);
      const far = s => Math.hypot(s.x - x, s.y - 6 - y), seat = roomAt(fl, x, y)?.seats.filter(s => !s.screen && Math.abs(s.x - x) < 34 && y > s.y - 46 && y < s.y + 36).sort((p, q) => far(p) - far(q))[0], S0 = seat && stateAt(W, TL, seat.id, st.T);
      if (seat && (!S0 || S0.away || !S0.floor)) openProfile(seat.id); // 퇴근했거나 출근 전
      else if (seat) { if (S0.floor === fid) toward(seat.id); else { KEEPALL = true; location.hash = `#/floor/${S0.floor}?hl=${seat.id}`; } } // 빈자리: 그 사람이 지금 있는 층으로
      return; }
    if (a && !focus && (fl.open || a.path.length || a.state?.commute || !roomAt(fl, a.x, a.y))) return showPerson(a, e); // 복도와 로비를 지나는 사람은 바로 누른다
    if (!a && atBridge(x, y)) { location.hash = `#/floor/${fid === '3F' ? 'A3' : '3F'}`; return; } // 구름다리 문
    if ((!a || st.all) && atLift(x, y)) { // 엘리베이터: 층 버튼 창
      KEEPALL = !!st.all;
      const fl2 = br ? floors.floors.filter(f => f.branch) : floors.floors.filter(f => ORDER.includes(f.id) && (f.id[0] === 'A') === (fid[0] === 'A')).sort((p, q) => ORDER.indexOf(p.id) - ORDER.indexOf(q.id));
      popover(`<div class="eyebrow">${br ? '해외 지사 이동' : fid[0] === 'A' ? '연구소 엘리베이터' : '엘리베이터 · 층 이동'}</div><div class="lift">${fl2.map(f => `<a href="#/floor/${f.id}" class="${f.id === fid ? 'on' : ''}">${br ? '' : `<b>${f.id}</b>`}<span>${esc(f.name)}</span></a>`).join('')}</div>
        ${br ? '<a class="small" style="color:var(--acc)" href="#/world">지구본으로 →</a>' : fid[0] === 'A' ? '<p class="small muted" style="margin:8px 0 0">본사는 A3 복도 끝 문으로 건너갑니다.</p>' : '<a class="small" style="color:var(--acc)" href="#/world">해외 지사 →</a>'}`, e.clientX, e.clientY);
      return;
    }
    if (focus && atDoor(x, y)) { focus = focus.parent || null; fit(); tip(null); return; } // 방문을 누르면 층 전체로 나간다
    const r = roomAt(fl, x, y);
    const enter = f => { focus = f; fit(); stage.scrollIntoView({ block: 'nearest' }); };
    if (!focus && panes && panes[pi] && panes[pi][6].some(([cx, cy2, cw, ch2]) => x >= cx && x <= cx + cw && y >= cy2 && y <= cy2 + ch2)) return; // 복도로 채운 자리
    if (fl.open) return; // 옥상은 들어갈 방이 없다. 사람과 엘리베이터만 눌린다
    if (!focus && r) { tip(null); if (st.all) showAll(false); if (r.id === 'window_desk') import('./views.js').then(m => m.openDesk()); return enter(r); } // 층 전체를 볼 때는 무엇을 눌러도 먼저 그 방으로 들어간다 (사람은 방 안에서 누른다)
    if (a) return showPerson(a, e);
    if (!r) return;
    const seat = r.seats.find(s => !s.screen && Math.abs(s.x - x) < 22 && y > s.y - 36 && y < s.y + 16), sa = seat && actors.get(seat.id);
    if (seat && !(sa?.vis && Math.hypot(sa.x - seat.x, sa.y - seat.y) < 12)) { // 빈자리: 그 사람이 지금 있는 곳으로 간다
      const S0 = stateAt(W, TL, seat.id, st.T);
      if (!S0 || S0.away || !S0.floor) { openProfile(seat.id); return; } // 퇴근했거나 출근 전
      const f2 = floors.floors.find(f => f.id === S0.floor), r2 = f2 && roomAt(f2, S0.x, S0.y);
      st.hl = seat.id;
      if (S0.floor !== fid) location.hash = `#/floor/${S0.floor}?hl=${seat.id}${r2 ? `&room=${r2.id}` : ''}`;
      else if (r2) enter(r2); else { focus = null; fit(); }
      return;
    }
    if (!focus.parent) { const tm = teamsOf(focus).find(k => x >= k.rect[0] && x <= k.rect[0] + k.rect[2] && y >= k.rect[1] && y <= k.rect[1] + k.rect[3]); if (tm) return enter(tm); } // 팀이 여럿인 방에서는 팀 구획으로 한 번 더
    if (r.id === 'window_desk') { import('./views.js').then(m => m.openDesk()); return; } // 1F 민원 데스크: 질의와 종목 분석 지시
    if (r.type === 'canteen' || r.type === 'cafe' || r.type === 'kitchen') { // 메뉴판
      api(`society/${st.day}.json`).catch(() => ({ notices: [] })).then(D0 => {
        const n = (D0.notices || []).filter(x => x.cat === '식당').pop(), lunch = n ? n.body.split(' / ').slice(0, 3) : [];
        const CAFE = [['아메리카노', '4.5'], ['카페 라떼', '5.0'], ['플랫 화이트', '5.5'], ['콜드브루', '5.0'], ['밀크티', '5.5'], ['오늘의 디저트', '4.0']];
        openModal(`<div class="sheet-body menu-board"><div class="eyebrow">${fid} · ${esc(r.name)}</div><h2 class="title" style="font-size:22px">${r.type === 'cafe' ? '카페 메뉴' : '오늘의 메뉴'}</h2>
          ${r.type === 'cafe' ? `<ul>${CAFE.map(([a, b]) => `<li><span>${a}</span><b class="num">${b}</b></li>`).join('')}</ul><p class="small muted">사내 카페는 직원 복지라 값은 표시만 하고 받지 않습니다.</p>`
            : lunch.length ? `<p class="small muted">${md(st.day)} 점심 · 11:30~13:30</p><ul>${lunch.map(x => `<li><span>${esc(x)}</span></li>`).join('')}</ul><p class="small muted">${esc(n.body.split(' / ').slice(3).join(' / '))}</p>` : '<p class="muted">이날 식단 공지가 없습니다.</p>'}</div>`);
      });
      return;
    }
    if (r.id === 'archive') { // 기록보관소: 보관 중인 기록의 목록. 누르면 그 기록을 연다
      Promise.all([api('reports/index.json'), api('society/index.json'), api('universe.json'), api('records.json').catch(() => null)]).then(([reps, ds, uni, rec]) => {
        const days = ds.slice().reverse(), sec = (t, n, body, open) => `<details class="acc" ${open ? 'open' : ''}><summary><span><b>${t}</b></span><span class="tag">${n}</span></summary><div style="padding:10px 16px">${body}</div></details>`;
        const byDay = tab => months(days).map((m, k) => `<details class="mon" ${k ? '' : 'open'}><summary>${m.slice(0, 4)}년 ${+m.slice(5)}월</summary>${monthGrid(m, days, (d, n) => `<a data-close href="#/company?tab=${tab}&d=${d}">${n}</a>`)}</details>`).join('');
        openModal(`<div class="sheet-body"><div class="eyebrow">B1 · 기록보관소</div><h2 class="title" style="font-size:22px">보관 기록</h2>
          ${rec ? `<p class="small muted">보관 파일 ${rec.files_after.toLocaleString()}개 · ${(rec.bytes_after / 1048576).toFixed(1)}MB · 마지막 정리 ${esc(rec.date)}. 예측 원장, 리포트, 이벤트 기록은 지우지 않습니다.</p>` : ''}
          ${sec('리포트', reps.length + '건', `<ul class="nl">${reps.slice(0, 20).map(x => `<li><a data-close href="#/report/${x.id}"><span class="num faint">${esc(x.date)}</span> ${esc(x.title)}</a></li>`).join('')}</ul>${reps.length > 20 ? '<p><a data-close href="#/reports" style="color:var(--acc)">모든 리포트 보기 →</a></p>' : ''}`, true)}
          ${sec('회의록', days.length + '일', byDay('minutes'))}${sec('결재 기록', days.length + '일', byDay('sign'))}${sec('업무 산출물', days.length + '일', byDay('work'))}
          ${sec('활동 일지', days.length + '일', byDay('log'))}${sec('공지·브리핑', days.length + '일', byDay('notice'))}
          ${sec('예측 원장', uni.stocks.length + '종목', uni.stocks.map(s => `<a class="tag" data-close href="#/stock/${s.ticker}">${esc(s.name)} 원장</a>`).join(' '))}
          ${sec('성적과 자체 개선 기록', '1', '<a class="tag" data-close href="#/track">성적표와 바꾼 기록</a>')}</div>`, sh => sh.classList.add('wide'));
      });
      return;
    }
    if (r.type === 'meeting' || r.type === 'board') {
      const T = st.T; const live = [...TL.by.values()].flat().find(iv => iv.role === 'present' && iv.at === r.id && T >= iv.s && T < iv.e);
      openModal(`<div class="sheet-body"><div class="eyebrow">${fid} · ${esc(r.name)}</div>
        ${live ? `<h2 class="title" style="font-size:22px">${esc(live.ev.title || '회의')}</h2><p>${md(st.day)} ${hm(live.s)}~${hm(live.e)} · 주재 ${esc(W.staff.get(live.ev.actor).title)} ${live.demo ? '<span class="tag demo">시뮬레이션</span>' : ''}</p>
        <p class="muted">${esc(live.ev.text)}</p><div class="eyebrow">참석자</div><p>${[live.ev.actor, ...(live.ev.with || [])].map(id => `<button class="facebtn" data-staff="${id}">${esc(W.staff.get(id)?.title)}</button>`).join(' · ')}</p>`
          : '<p class="muted" style="margin-top:12px">지금은 진행 중인 회의가 없습니다.</p>'}</div>`);
      return;
    }
    // 자리의 모니터: 그 직원이 가장 최근에 보고한 산출물
    if (seat) {
      const p = WK.products.filter(p => p.by === seat.id && p.t <= hm(st.T)).pop(), last = evs.filter(e => e.actor === seat.id && e.ref && mins(e.t) <= st.T).pop();
      if (p) popover(`<div class="eyebrow">${esc(W.staff.get(seat.id).title)} · ${md(st.day)} ${p.t} 보고</div><p style="margin:6px 0"><b>${esc(p.claim)}</b></p><p class="small">${esc(p.why)}</p><p class="small muted">생각을 바꿀 조건: ${esc(p.flip)}</p>
        <p class="small"><span class="tag ${p.ok ? 'green' : 'red'}">${p.ok ? '통과' : '보완'}</span> ${esc(W.staff.get(p.to)?.title || '')}: ${esc(p.word)}</p>${last ? `<a class="small" style="color:var(--acc)" href="${last.ref}">관련 화면 →</a>` : ''}`, e.clientX, e.clientY);
      else if (last) location.hash = last.ref;
    }
  };

  function frame(now) {
    if (!document.body.contains(cv)) { window.removeEventListener('resize', fit); return; }
    const dt = Math.min(0.1, (now - lastFrame) / 1000); lastFrame = now;
    PACE.w = st.mode === 'live' ? 1 : st.speed;
    PACE.x = st.mode === 'live' ? 1 : st.mode === 'replay' && !st.paused ? st.speed : 1e6; // 멈춰 놓고 볼 때는 그 시각의 말이 그대로 보인다
    REPLAY.at = st.mode === 'live' ? null : { day: st.day, T: st.T, speed: st.speed, paused: !!st.paused || st.mode === 'scrub' };
    { const h = main.querySelector('#mhint'), live = st.mode === 'live' && st.day === today, tx = live ? '● 실시간' : st.paused || st.mode === 'scrub' ? '❚❚ 다시 보기 · 멈춤' : `▶ 다시 보기 · ${st.speed}배`; if (h.textContent !== tx) { h.textContent = tx; h.className = 'mhint ' + (live ? 'live' : 'rep'); } const f = main.querySelector('#livef'); if (f.hidden !== live) f.hidden = live; if (!live) f.style.top = st.all ? '' : Math.max(document.querySelector('.top').getBoundingClientRect().bottom, document.querySelector('.tape')?.getBoundingClientRect().bottom || 0) + 8 + 'px'; }
    if (st.mode === 'live' && st.day === today) { st.T = realT(); }
    else if (st.mode === 'live') st.mode = 'replay';
    else if (st.mode === 'replay') { if (!st.paused) st.T = Math.min(1439, st.T + dt * st.speed / 60); if (st.day === today && st.T >= realT()) setMode('live'); } // 지금을 따라잡으면 실시간으로
    update(st.T, dt); lastT = st.T;
    const drawAll = () => {
    render(st.T, now);
      drawMini();
      if (focus) drawExit(c, focus);
      else for (const r of fl.rooms) { // 방 아래쪽에 작은 글씨로: 정원과 지금 근무 중인 사람
        const n = r.seats.filter(s => !s.screen).length; if (!n || r.rect[2] * scale < 60) continue;
        const on = r.seats.filter(s => { if (s.screen) return false; const z = stateAt(W, TL, s.id, st.T); return z && !z.away; }).length, px = Math.min(11 / scale, 14), t2 = `정원 ${n} · 근무 중 ${on}`;
        c.font = `600 ${px}px "Pretendard Variable"`; c.textAlign = 'left'; const tw = c.measureText(t2).width + px;
        c.fillStyle = 'rgba(23,20,15,.6)'; rr(c, r.rect[0] + 30, r.rect[1] + r.rect[3] - px * 1.5 - 5, tw, px * 1.5, px * .3); c.fill(); c.fillStyle = '#f4ecd6'; c.fillText(t2, r.rect[0] + 30 + px * .5, r.rect[1] + r.rect[3] - px * .45 - 5);
      }
    };
    if (panes) { const dpr = window.devicePixelRatio || 1; c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, cv.width, cv.height);
      panes.forEach(([sx, sy, sw, sh, px, py, cover]) => { c.save(); c.setTransform(scale * dpr, 0, 0, scale * dpr, (px - sx * scale) * dpr, (py - sy * scale) * dpr); c.beginPath(); c.rect(sx, sy, sw, sh); c.clip(); VIEW = [sx, sy, sx + sw, sy + sh]; drawAll();
        for (const [x, y, w2, h2] of cover) { c.fillStyle = '#e6dfd0'; c.fillRect(x, y, w2, h2); c.fillStyle = 'rgba(120,105,80,.16)'; for (let k = x + 14; k < x + w2; k += 28) c.fillRect(k, y, 1.5, h2); } // 다른 줄에 그린 방 자리는 복도로
        c.restore(); }); }
    else { // 화면에 보이는 곳과 그 둘레만 다시 그린다 (긴 층을 통째로 그리면 휴대폰이 버벅인다). 나머지는 앞 그림이 남아 있어 빨리 넘겨도 비지 않는다
      const r = cv.getBoundingClientRect(), pad = 260, y0 = oy + (-pad - r.top) / scale, y1 = oy + (innerHeight + pad - r.top) / scale, x0 = ox + (-pad - r.left) / scale, x1 = ox + (innerWidth + pad - r.left) / scale, sr = stage.getBoundingClientRect(), hb = st.all ? 0 : document.querySelector('.top').getBoundingClientRect().bottom;
      SEE = [ox + (Math.max(0, sr.left) - r.left) / scale, oy + (Math.max(hb, sr.top) - r.top) / scale, ox + (Math.min(innerWidth, sr.right) - r.left) / scale, oy + (Math.min(innerHeight - (st.all || innerWidth > 760 ? 0 : 64), sr.bottom) - r.top) / scale];
      const all = drawn !== bg || drawnAt !== cv.width || now - drawnT > 2000;
      c.save(); if (!all) { c.beginPath(); c.rect(x0, y0, x1 - x0, y1 - y0); c.clip(); } else { drawn = bg; drawnAt = cv.width; drawnT = now; }
      drawAll(); c.restore(); if (drawn !== bg) drawnT = 0; }
    main.querySelector('#clk').textContent = `${md(st.day)} ${hm(st.T)}` + (br ? ' KST' : '');
    { const el = main.querySelector('#sdate'); if (el) el.textContent = nowLabel(); }
    if (br) main.querySelector('#lclk').textContent = (() => { const m = st.T + br.off * 60, d = new Date(st.day + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + Math.floor(m / 1440)); return `${d.getUTCMonth() + 1}.${d.getUTCDate()} ${hm(local(st.T))}`; })(); // 현지 날짜는 서울과 다를 수 있다
    if (document.activeElement !== rng) rng.value = st.T;
    renderInfo(st.T);
    requestAnimationFrame(frame);
  }
  if (st.hl && !st.all) { const a0 = W.seatOf(st.hl); if (a0) setTimeout(() => stage.scrollTo({ left: a0.seat.x * scale - stage.clientWidth / 2 }), 50); }
  requestAnimationFrame(frame);
}
