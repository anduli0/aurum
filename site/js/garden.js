// 옥상정원. 벽도 복도도 없이 한 장소다: 위쪽은 나무와 연못, 아래쪽은 잔디 마당. 행사 날에만 마당에 무대와 소품을 놓는다. 건물관리본부의 공사 단계(0 빈 옥상 · 1 설계 · 2 바닥 · 3 식재 · 4 마감 · 5 개장)대로 그린다.
// 가구가 놓이는 자리는 층 자료(scripts/company.py spots)의 좌표를 쓰고, 꽃과 나뭇잎은 달마다 바뀐다.
import { heavens, moonPath, mix } from './weather.js';
const hash = s => { let h = 2166136261; for (const ch of String(s)) h = Math.imul(h ^ ch.charCodeAt(0), 16777619); h ^= h >>> 15; h = Math.imul(h, 2246822519); h ^= h >>> 13; h = Math.imul(h, 3266489917); return (h ^ h >>> 16) >>> 0; }; // 이웃한 이름도 고르게 흩어진다
const season = m => m >= 3 && m <= 5 ? 'spring' : m >= 6 && m <= 8 ? 'summer' : m >= 9 && m <= 11 ? 'autumn' : 'winter';
const GRASS = { spring: ['#8fc06b', '#a3cf7d'], summer: ['#67a84f', '#7cbb60'], autumn: ['#a3a457', '#b6b268'], winter: ['#93a380', '#a6b492'] };
const BLOOM = { // 꽃의 색: 정원의 결(숲, 뜰, 꽃)과 철
  숲: { spring: ['#f3b6cf', '#fbe08a', '#b9a4e6'], summer: ['#9b8be0', '#ffffff', '#f6d463'], autumn: ['#e08a3c', '#c95b4a', '#e9c46a'], winter: ['#d8435e', '#f4f1ea', '#7fa36a'] },
  뜰: { spring: ['#f7d5e2', '#ffffff', '#e8c6dd'], summer: ['#8fb8e8', '#ffffff', '#b7cdf2'], autumn: ['#c65a3f', '#e3a34f', '#f0e2c0'], winter: ['#cf3b55', '#ffffff', '#86a377'] },
  꽃: { spring: ['#f58fb0', '#ffd76b', '#ff9f80'], summer: ['#f0668c', '#8a9bea', '#ffd15c'], autumn: ['#f08a4b', '#d9534f', '#ffcf66'], winter: ['#e0486a', '#ffe3ea', '#8fb07c'] },
};
const rr = (c, x, y, w, h, r) => { c.beginPath(); c.roundRect(x, y, w, h, r); };
const oval = (c, x, y, a, b) => { c.beginPath(); c.ellipse(x, y, a, b, 0, 0, 7); };
const shade = (c, x, y, a, b) => { c.fillStyle = 'rgba(30,25,15,.18)'; oval(c, x + 2, y + 2, a, b); c.fill(); };

// 그 시각의 공사 단계
export function gardenStage(g, stamp) { return g?.steps?.length ? g.steps.filter(s => s.at <= stamp).length : 0; }

export const band = r => Math.round(r.rect[3] * (r.rect[2] > r.rect[3] * 1.5 ? .2 : .16)); // 난간 너머 도시가 보이는 높이
const wide = r => r.rect[2] > r.rect[3] * 1.5;

// ---------- 나무와 꽃 ----------
function tree(c, x, y, k, s, style, lit) {
  k *= 1.28; const h = hash(`${x | 0}|${y | 0}`), pine = s === 'winter' ? h % 5 < 3 : style === '뜰' ? h % 3 > 0 : h % 4 === 0;
  shade(c, x, y, 15 * k, 5 * k);
  if (pine) { // 늘푸른 소나무: 겹친 가지
    c.fillStyle = '#6b4a32'; c.fillRect(x - 2.2 * k, y - 16 * k, 4.4 * k, 17 * k);
    for (const [dy, w, col] of [[-12, 17, '#2f6247'], [-24, 14, '#387354'], [-35, 10, '#458663'], [-44, 6, '#549872']]) { c.fillStyle = col; c.beginPath(); c.moveTo(x - w * k, y + dy * k); c.quadraticCurveTo(x, y + (dy - 6) * k, x + w * k, y + dy * k); c.lineTo(x, y + (dy - 17) * k); c.fill(); }
    if (s === 'winter') { c.fillStyle = 'rgba(255,255,255,.85)'; for (const [dy, w] of [[-27, 7], [-38, 5], [-50, 4]]) { oval(c, x - 2 * k, y + dy * k, w * k, 1.8 * k); c.fill(); } }
  } else {
    c.strokeStyle = style === '숲' ? '#d9d2c4' : '#7a5a40'; c.lineCap = 'round'; c.lineWidth = 4 * k; c.beginPath(); c.moveTo(x, y); c.lineTo(x, y - 24 * k); c.stroke();
    c.lineWidth = 1.8 * k; for (const [a, b] of [[-11, -36], [10, -38], [-5, -44], [5, -47], [0, -50]]) { c.beginPath(); c.moveTo(x, y - 20 * k); c.quadraticCurveTo(x + a * .3 * k, y - 32 * k, x + a * k, y + b * k); c.stroke(); }
    if (style === '숲') { c.strokeStyle = '#8b8577'; c.lineWidth = .9 * k; for (const d of [-6, -12, -18]) { c.beginPath(); c.moveTo(x - 1.6 * k, y + d * k); c.lineTo(x + .6 * k, y + d * k); c.stroke(); } } // 자작나무 껍질
    if (s !== 'winter') {
      const L = { spring: h % 2 ? ['#f2a9c4', '#f8c6d8', '#fde3ec'] : ['#8cc27a', '#a5d191', '#c0e0ac'], summer: ['#3f8a4d', '#55a05f', '#74b878'], autumn: h % 2 ? ['#c8562f', '#dd7a3b', '#efa251'] : ['#c99a2e', '#dfb448', '#f0cf73'] }[s];
      for (const [a, b, q, n] of [[-11, -34, 12, 0], [11, -35, 12, 0], [0, -30, 13, 0], [-6, -45, 12, 1], [7, -47, 11, 1], [-2, -40, 9, 2], [5, -52, 6, 2]]) { c.fillStyle = L[n]; c.beginPath(); c.arc(x + a * k, y + b * k, q * k, 0, 7); c.fill(); }
    }
  }
  if (s === 'winter' && !pine) for (let i = 0; i < 9; i++) { const q = hash(`n${x | 0}${i}`); c.fillStyle = ['#d8435e', '#e8c26a', '#ffffff'][q % 3]; c.beginPath(); c.arc(x + (q % 21 - 10) * k * .9, y - (28 + (q >>> 6) % 20) * k, 1.9 * k, 0, 7); c.fill(); } // 겨울 나무에 단 장식
  if (lit) for (let i = 0; i < 7; i++) { const a = h % 9 + i * 2.4; c.fillStyle = 'rgba(255,214,120,.95)'; c.beginPath(); c.arc(x + Math.cos(a) * 9 * k, y - (22 + i * 4) * k, 1.1 * k, 0, 7); c.fill(); }
}
function flowers(c, x, y, w, style, s, rows = 2) { // 나무 화단에 심은 꽃
  const P = (BLOOM[style] || BLOOM.숲)[s]; shade(c, x + w / 2, y + 9, w / 2 + 2, 4);
  c.fillStyle = s === 'winter' ? '#5d7a55' : '#4f8a4f'; rr(c, x + 1, y - 9, w - 2, 12, 5); c.fill();
  for (let i = 0; i * 6.4 < w - 8; i++) for (let j = 0; j < rows; j++) { const q = hash(`${x}${i}${j}`); c.fillStyle = P[q % 3]; c.beginPath(); c.arc(x + 5 + i * 6.4 + (q % 3), y - 7 + j * 5 - (q % 4), 2.5 + q % 2 * .5, 0, 7); c.fill(); c.fillStyle = 'rgba(255,240,170,.9)'; c.beginPath(); c.arc(x + 5 + i * 6.4 + (q % 3), y - 7 + j * 5 - (q % 4), .8, 0, 7); c.fill(); }
  c.fillStyle = '#9a6c44'; rr(c, x, y, w, 10, 2); c.fill(); c.fillStyle = '#b07f54'; c.fillRect(x, y, w, 3); c.fillStyle = 'rgba(70,45,25,.35)'; for (let i = x + 14; i < x + w - 4; i += 16) c.fillRect(i, y, 1, 10);
}
function shrub(c, x, y, k, s) { shade(c, x, y, 10 * k, 3.5 * k); const G = s === 'autumn' ? ['#b0683a', '#c98550'] : s === 'winter' ? ['#57775a', '#6d8d6d'] : ['#4b8a52', '#66a468']; for (const [a, b, q, n] of [[-6, -4, 6, 0], [6, -4, 6, 0], [0, -8, 7.5, 1]]) { c.fillStyle = G[n]; c.beginPath(); c.arc(x + a * k, y + b * k, q * k, 0, 7); c.fill(); } }

// ---------- 도시와 난간 ----------
function skyline(c, x, y, w, h, o) {
  const S = heavens(o.day, o.at, o.w), night = S.mode === 'night', dusk = S.mode === 'dusk', dawn = S.mode === 'dawn', [s1, s2, s3] = S.sky, low = S.glow, hz = y + h * .8;
  const g = c.createLinearGradient(0, y, 0, y + h); g.addColorStop(0, s1); g.addColorStop(.45, s2); g.addColorStop(.85, s3); c.fillStyle = g; c.fillRect(x, y, w, h);
  const spot = q => [x + w * (.04 + q.f * .92), hz - Math.sin(q.alt * Math.PI / 180) * h * .66], r = Math.min(10, h * .13);
  if (S.dark) for (let i = 0; i < w / 14; i++) { const q = hash(`st${i}`); c.fillStyle = `rgba(255,255,255,${((.35 + q % 5 * .12) * S.dark * S.clear).toFixed(2)})`; c.fillRect(x + q % w, y + 2 + (q >>> 5) % (h * .5), 1.1, 1.1); }
  if (low * S.clear) { const [sx, sy] = spot(S.sun), q = c.createRadialGradient(sx, Math.min(sy, hz), 0, sx, Math.min(sy, hz), w * .5); c.globalAlpha = low * S.clear; q.addColorStop(0, mix(s3, '#fff0c8', .5)); q.addColorStop(.35, s3 + '80'); q.addColorStop(1, s3 + '00'); c.fillStyle = q; c.fillRect(x, y, w, h); }
  if (S.moon.alt > -3) { c.save(); c.translate(...spot(S.moon)); c.rotate((S.moon.f - .5) * 1.2); c.globalAlpha = (.3 + .7 * S.dark) * S.clear; c.fillStyle = '#f6eed8'; c.fill(new Path2D(moonPath(r, S.moon.phase))); c.restore(); }
  if (S.sun.alt > -3) { c.globalAlpha = .15 + .82 * S.clear; c.fillStyle = mix('#fff0b8', '#ff8a4a', low * .75); c.beginPath(); c.arc(...spot(S.sun), r * (1 + low * .3), 0, 7); c.fill(); }
  if (!night) { c.globalAlpha = .75; c.fillStyle = mix('#ffffff', s3, .2 + low * .6); const cv = o.w?.cloud ?? 30; for (const [p, q] of [[.46, .12], [.18, .2], [.9, .34], [.68, .24], [.05, .1], [.31, .33], [.8, .09]].slice(0, cv < 15 ? 1 : cv < 50 ? 3 : 7)) { oval(c, x + w * p, y + h * q, 20, 4.5); c.fill(); oval(c, x + w * p + 9, y + h * q - 3, 11, 4.5); c.fill(); } }
  c.globalAlpha = 1;
  const tone = night ? ['#1a2444', '#222f56'] : dusk || dawn ? ['#6d6a8c', '#857d98'] : ['#9fb6c9', '#b5c8d6'];
  for (const [n, k] of [[1, .42], [0, .62]]) for (let i = 0, px = x - 6; px < x + w; i++) { const q = hash(`b${n}${i}`), bw = 12 + q % 20, bh = h * k * (.35 + (q >>> 8) % 75 / 100); c.fillStyle = tone[n]; c.fillRect(px, y + h - bh, bw, bh); if (q % 7 === 0) c.fillRect(px + bw / 2 - .7, y + h - bh - 7, 1.4, 7);
    if (!n) for (let yy = y + h - bh + 4; yy < y + h - 12; yy += 5) for (let xx = px + 3; xx < px + bw - 3; xx += 4.5) if (hash(`w${i}${xx | 0}${yy | 0}`) % (night ? 3 : 7) === 0) { c.fillStyle = night ? 'rgba(255,214,130,.9)' : 'rgba(255,255,255,.4)'; c.fillRect(xx, yy, 2, 2.4); } px += bw + q % 4; }
}
function railing(c, x, y, w, ready) { // 유리 난간과 나무 손잡이. 공사 중에는 안전망이다
  if (!ready) { c.fillStyle = 'rgba(232,120,40,.5)'; c.fillRect(x, y - 16, w, 15); c.strokeStyle = '#d4641e'; c.lineWidth = .8; for (let i = 0; i < w; i += 7) { c.beginPath(); c.moveTo(x + i, y - 16); c.lineTo(x + i + 7, y - 1); c.stroke(); } for (let i = 0; i <= w; i += 46) { c.fillStyle = '#8b8f95'; c.fillRect(x + Math.min(i, w - 2), y - 19, 2.4, 20); } return; }
  c.fillStyle = 'rgba(215,236,246,.42)'; c.fillRect(x, y - 17, w, 17); c.fillStyle = 'rgba(255,255,255,.5)'; for (let i = 10; i < w; i += 46) { c.beginPath(); c.moveTo(x + i, y - 2); c.lineTo(x + i + 9, y - 16); c.lineTo(x + i + 13, y - 16); c.lineTo(x + i + 4, y - 2); c.fill(); }
  for (let i = 0; i <= w; i += 46) { c.fillStyle = '#4b5158'; c.fillRect(x + Math.min(i, w - 2), y - 18, 2, 19); } c.fillStyle = '#8a5c38'; c.fillRect(x, y - 20, w, 3.6); c.fillStyle = '#a8764b'; c.fillRect(x, y - 20, w, 1.3);
}

// ---------- 바닥 ----------
function concrete(c, x, y, w, h) { c.fillStyle = '#b9b7b0'; c.fillRect(x, y, w, h); c.strokeStyle = 'rgba(90,88,80,.25)'; c.lineWidth = 1; for (let i = 60; i < w; i += 60) { c.beginPath(); c.moveTo(x + i, y); c.lineTo(x + i, y + h); c.stroke(); } for (let j = 60; j < h; j += 60) { c.beginPath(); c.moveTo(x, y + j); c.lineTo(x + w, y + j); c.stroke(); } for (let i = 0; i < w * h / 4200; i++) { const q = hash(`c${i}`); c.fillStyle = 'rgba(95,92,84,.16)'; oval(c, x + q % w, y + (q >>> 6) % h, 7 + q % 12, 3 + q % 5); c.fill(); } }
function deck(c, x, y, w, h, to = 1) { const T = ['#c49a6c', '#bd9163', '#c9a174']; for (let j = 0, k = 0; j < h; j += 11, k++) { const ww = w * to; c.fillStyle = T[k % 3]; c.fillRect(x, y + j, ww, Math.min(11, h - j)); c.fillStyle = 'rgba(95,62,35,.35)'; c.fillRect(x, y + j, ww, 1); for (let i = (k % 2) * 46 + 30; i < ww; i += 92) c.fillRect(x + i, y + j, 1, 11); } }
function blob(c, x, y, a, b) { // 굽이진 덩어리 모양
  const n = 12, P = Array.from({ length: n }, (_, i) => { const th = i / n * 6.2832, q = hash(`o${x | 0}${y | 0}${i}`), f = .9 + q % 100 / 100 * .2; return [x + Math.cos(th) * a * f, y + Math.sin(th) * b * f]; });
  const mid = (p, q) => [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2], m0 = mid(P[n - 1], P[0]); c.moveTo(...m0); P.forEach((p, i) => c.quadraticCurveTo(p[0], p[1], ...mid(p, P[(i + 1) % n])));
}
function lawn(c, pts, s, snow) {
  const G = GRASS[s], all = () => { c.beginPath(); for (const p of pts) blob(c, ...p); };
  c.lineJoin = 'round'; all(); c.strokeStyle = 'rgba(60,42,25,.35)'; c.lineWidth = 12; c.stroke(); all(); c.strokeStyle = '#b9a58a'; c.lineWidth = 9; c.stroke(); all(); c.setLineDash([7, 3]); c.strokeStyle = '#d3c3a8'; c.lineWidth = 6; c.stroke(); c.setLineDash([]);
  c.save(); all(); c.fillStyle = G[0]; c.fill(); c.clip();
  for (const [x, y, a, b] of pts) {
    for (let i = 0; i < 5; i++) { const q = hash(`l${x | 0}${i}`); c.fillStyle = i % 2 ? G[1] : 'rgba(40,70,30,.08)'; c.globalAlpha = i % 2 ? .5 : 1; oval(c, x - a + q % (a * 2), y - b + (q >>> 8) % (b * 2), a * .34, b * .24); c.fill(); c.globalAlpha = 1; }
    for (let i = 0; i < a * b / 34; i++) { const q = hash(`g${x | 0}${i}`), px = x - a + q % (a * 2), py = y - b + (q >>> 9) % (b * 2); c.strokeStyle = i % 3 ? G[1] : 'rgba(50,85,40,.38)'; c.lineWidth = .9; c.beginPath(); c.moveTo(px, py); c.lineTo(px - 1.6, py - 3.8); c.moveTo(px, py); c.lineTo(px + 1.5, py - 4.2); c.stroke(); }
    for (let i = 0; i < a * b / 260; i++) { const q = hash(`d${x | 0}${i}`), px = x - a + q % (a * 2), py = y - b + (q >>> 9) % (b * 2); c.fillStyle = { spring: ['#ffffff', '#ffe27a', '#f7b6cd'], summer: ['#ffffff', '#ffe27a', '#b9a4e6'], autumn: ['#d9743a', '#e9b64a', '#b9502f'], winter: ['#eef4ee', '#dfe9df', '#ffffff'] }[s][q % 3]; oval(c, px, py, 1.7, 1.4); c.fill(); }
    if (snow) for (let i = 0; i < a * b / 900 + 4; i++) { const q = hash(`s${x | 0}${i}`); c.fillStyle = 'rgba(255,255,255,.88)'; oval(c, x - a * .9 + q % (a * 1.8), y - b * .85 + (q >>> 9) % (b * 1.7), 10 + q % 15, 4 + q % 5); c.fill(); }
  }
  c.restore();
}
function drift(c, x, y, k, style, s) { // 모아 심은 꽃 무리
  const P = (BLOOM[style] || BLOOM.숲)[s]; shade(c, x, y + 1, 15 * k, 4 * k);
  for (let i = 0; i < 8; i++) { const q = hash(`e${x | 0}${y | 0}${i}`); c.fillStyle = s === 'winter' ? ['#5f7d5c', '#7a9672'][i % 2] : ['#4f8f52', '#6fae66'][i % 2]; c.beginPath(); c.arc(x + (q % 25 - 12) * k, y - 2 - (q >>> 6) % 7 * k, 4.6 * k, 0, 7); c.fill(); }
  for (let i = 0; i < 13; i++) { const q = hash(`f${x | 0}${y | 0}${i}`), px = x + (q % 29 - 14) * k, py = y - 3 - (q >>> 7) % 11 * k; c.fillStyle = P[q % 3]; for (const [a, b] of [[-1.6, 0], [1.6, 0], [0, -1.6], [0, 1.6]]) { c.beginPath(); c.arc(px + a * k, py + b * k, 1.7 * k, 0, 7); c.fill(); } c.fillStyle = '#fff1b0'; c.beginPath(); c.arc(px, py, 1.1 * k, 0, 7); c.fill(); }
}
function lantern(c, x, y, lit) { if (lit) { const g = c.createRadialGradient(x, y - 9, 1, x, y - 9, 26); g.addColorStop(0, 'rgba(255,214,130,.6)'); g.addColorStop(1, 'rgba(255,214,130,0)'); c.fillStyle = g; c.fillRect(x - 26, y - 35, 52, 52); } shade(c, x, y, 4, 1.6); c.fillStyle = '#4b5158'; c.fillRect(x - 1, y - 8, 2, 8); c.fillStyle = lit ? '#ffedb8' : '#efe6cf'; rr(c, x - 3, y - 14, 6, 7, 1.5); c.fill(); c.fillStyle = '#4b5158'; c.beginPath(); c.moveTo(x - 4.5, y - 14); c.lineTo(x + 4.5, y - 14); c.lineTo(x, y - 18); c.fill(); }
function blanket(c, x, y, a, b) { shade(c, x + 26, y + 20, 30, 8); c.save(); c.translate(x, y); c.transform(1, 0, -.25, 1, 0, 0); for (let i = 0; i < 6; i++) for (let j = 0; j < 3; j++) { c.fillStyle = (i + j) % 2 ? a : b; c.fillRect(i * 9, j * 7, 9, 7); } c.restore(); c.fillStyle = '#b98a5c'; rr(c, x + 32, y + 1, 13, 9, 2); c.fill(); c.strokeStyle = '#8a5c38'; c.lineWidth = 1.3; c.beginPath(); c.arc(x + 38.5, y + 2, 5, Math.PI, 0); c.stroke(); }
function sunbed(c, x, y, col) { shade(c, x + 15, y + 9, 20, 4); c.fillStyle = '#9a6c44'; c.fillRect(x - 2, y + 3, 34, 3); c.fillRect(x, y + 5, 2.4, 5); c.fillRect(x + 27, y + 5, 2.4, 5); c.fillStyle = col; c.beginPath(); c.moveTo(x - 2, y + 3); c.lineTo(x + 20, y + 3); c.lineTo(x + 34, y - 9); c.lineTo(x + 36, y - 5); c.lineTo(x + 22, y + 6); c.lineTo(x - 2, y + 6); c.fill(); }

function stones(c, P) { for (const [x, y] of P) { c.fillStyle = 'rgba(40,35,25,.22)'; oval(c, x + 1, y + 2, 11, 6); c.fill(); c.fillStyle = '#d9d4c8'; oval(c, x, y, 10.5, 5.6); c.fill(); c.fillStyle = '#e8e4da'; oval(c, x - 2, y - 1.4, 6, 2.6); c.fill(); } }

export const pondOf = r => { const [x, y, w, h] = r.rect; return wide(r) ? [x + w * .695, y + h * .56, w * .07, h * .125] : [x + w * .77, y + h * .475, w * .155, h * .062]; };
function pond(c, r, s, water) { const [x, y, a, b] = pondOf(r);
  c.fillStyle = '#8d8778'; oval(c, x, y + 1, a + 9, b + 8); c.fill(); for (let i = 0; i < 20; i++) { const t = i / 20 * 6.283, q = hash(`p${i}`); c.fillStyle = ['#b9b3a4', '#a39d8f', '#cbc6b9'][q % 3]; oval(c, x + Math.cos(t) * (a + 5), y + Math.sin(t) * (b + 4.5), 7 + q % 3, 4.6); c.fill(); }
  if (!water) { c.fillStyle = '#3b3f45'; oval(c, x, y, a, b); c.fill(); return; }
  const g = c.createRadialGradient(x - a * .3, y - b * .4, 2, x, y, a); g.addColorStop(0, s === 'winter' ? '#dbeaf2' : '#8fd0de'); g.addColorStop(1, s === 'winter' ? '#9dbfd0' : '#3f8fa8'); c.fillStyle = g; oval(c, x, y, a, b); c.fill();
  if (s !== 'winter') for (const [p, q, k] of [[-.45, .3, 1], [.5, -.25, .8], [.25, .5, .9]]) { c.fillStyle = '#4f9a5c'; c.beginPath(); c.ellipse(x + a * p, y + b * q, 8 * k, 4 * k, 0, .4, 6); c.lineTo(x + a * p, y + b * q); c.fill(); if (k === 1) { c.fillStyle = '#f7c9da'; oval(c, x + a * p + 1, y + b * q - 3, 3.6, 2.6); c.fill(); } } }

// ---------- 가구 ----------
function table(c, t, s, lamp) { const [x, y, w, h] = t.rect, cx = x + w / 2, cy = y + h / 2;
  for (const [a, b] of t.chairs) { c.fillStyle = 'rgba(30,25,15,.16)'; oval(c, a + 1, b + 2, 8, 3.6); c.fill(); c.fillStyle = '#6f8f7a'; oval(c, a, b, 7.6, 3.8); c.fill(); c.fillStyle = '#86a690'; oval(c, a, b - 1, 6.4, 2.8); c.fill(); }
  shade(c, cx, cy + 9, 17, 5); c.fillStyle = '#4b5158'; c.fillRect(cx - 1.4, cy, 2.8, 9); c.fillStyle = '#e9e3d6'; oval(c, cx, cy, 19, 8); c.fill(); c.fillStyle = '#fbf8f1'; oval(c, cx, cy - 1.4, 18, 7); c.fill();
  c.fillStyle = s === 'winter' ? '#c2414f' : '#e79ab4'; c.beginPath(); c.arc(cx - 6, cy - 4, 2.2, 0, 7); c.arc(cx - 3.4, cy - 5.4, 2, 0, 7); c.fill(); c.fillStyle = '#fff'; c.fillRect(cx - 6.4, cy - 2.6, 4, 3); // 작은 꽃병
  if (lamp) { c.fillStyle = '#3b3f45'; rr(c, cx + 4, cy - 6, 5, 6, 1); c.fill(); c.fillStyle = '#ffd98a'; c.fillRect(cx + 5, cy - 5, 3, 4); } }
function bench(c, x, y) { shade(c, x, y + 8, 31, 4); c.fillStyle = '#4b5158'; c.fillRect(x - 25, y + 2, 3, 8); c.fillRect(x + 22, y + 2, 3, 8); c.fillStyle = '#a8764b'; rr(c, x - 30, y - 11, 60, 4, 1.5); c.fill(); rr(c, x - 30, y - 5, 60, 4, 1.5); c.fill(); c.fillStyle = '#bb8a5d'; rr(c, x - 31, y + 1, 62, 5, 2); c.fill(); }
function pergola(c, x, y, w, h, s, style, lit) { // 덩굴이 오른 퍼걸러와 안락의자
  shade(c, x + w / 2, y + h, w / 2, 7); c.fillStyle = '#8b2f3a'; rr(c, x + w * .2, y + h - 30, w * .6, 11, 5); c.fill(); c.fillStyle = '#e9e1d0'; rr(c, x + w * .2, y + h - 22, w * .6, 13, 5); c.fill(); c.fillStyle = '#f7f2e6'; rr(c, x + w * .24, y + h - 21, w * .25, 8, 3); c.fill(); rr(c, x + w * .51, y + h - 21, w * .25, 8, 3); c.fill();
  c.fillStyle = '#6e4a30'; for (const px of [x + 3, x + w - 8]) c.fillRect(px, y + 8, 5, h - 6); c.fillStyle = '#845c3d'; rr(c, x - 5, y + 4, w + 10, 6, 2); c.fill(); for (let i = 0; i <= w; i += 13) { c.fillStyle = '#9a6c44'; c.fillRect(x + i - 2, y - 2, 4, 15); }
  const V = { spring: ['#b79be0', '#cdb6ec', '#8cc27a'], summer: ['#4f9a5c', '#6bb070', '#8cc27a'], autumn: ['#cf6a3a', '#e29450', '#b8894a'], winter: ['#6d7f63', '#82936f', '#a8b294'] }[s];
  for (let i = 0; i < w / 5; i++) { const q = hash(`v${x | 0}${i}`); c.fillStyle = V[q % 3]; c.beginPath(); c.arc(x + i * 5 + q % 3, y + 1 - q % 5, 4.4, 0, 7); c.fill(); if (q % 3 === 0) { const d = 6 + q % 12; for (let k = 0; k < d / 4; k++) { c.beginPath(); c.arc(x + i * 5, y + 10 + k * 4, 2.8 - k * .4, 0, 7); c.fill(); } } }
  if (lit) for (let i = 8; i < w; i += 14) { c.fillStyle = '#ffe2a0'; c.beginPath(); c.arc(x + i, y + 15 + Math.sin(i) * 2, 1.9, 0, 7); c.fill(); } }
function greenhouse(c, x, y, w, h, s) { shade(c, x + w / 2, y + h, w / 2, 6); c.fillStyle = 'rgba(205,232,226,.62)'; c.beginPath(); c.moveTo(x, y + h); c.lineTo(x, y + h * .42); c.lineTo(x + w / 2, y); c.lineTo(x + w, y + h * .42); c.lineTo(x + w, y + h); c.fill(); for (let i = 0; i < 6; i++) { const q = hash(`h${i}`); c.fillStyle = ['#4b8a52', '#66a468', '#d9667f', '#f0c35c'][q % 4]; c.beginPath(); c.arc(x + 9 + i * (w - 18) / 5, y + h - 8 - q % 9, 5, 0, 7); c.fill(); } c.strokeStyle = '#f7f4ec'; c.lineWidth = 2; c.beginPath(); c.moveTo(x, y + h); c.lineTo(x, y + h * .42); c.lineTo(x + w / 2, y); c.lineTo(x + w, y + h * .42); c.lineTo(x + w, y + h); c.closePath(); c.moveTo(x, y + h * .42); c.lineTo(x + w, y + h * .42); c.moveTo(x + w / 2, y); c.lineTo(x + w / 2, y + h); c.stroke(); }
function bulbs(c, x0, y0, x1, y1, sag, lit, n = 11) { c.strokeStyle = 'rgba(50,45,38,.75)'; c.lineWidth = .9; c.beginPath(); c.moveTo(x0, y0); c.quadraticCurveTo((x0 + x1) / 2, (y0 + y1) / 2 + sag * 2, x1, y1); c.stroke(); for (let i = 1; i < n; i++) { const t = i / n, px = (1 - t) * (1 - t) * x0 + 2 * t * (1 - t) * (x0 + x1) / 2 + t * t * x1, py = (1 - t) * (1 - t) * y0 + 2 * t * (1 - t) * ((y0 + y1) / 2 + sag * 2) + t * t * y1; if (lit) { const g = c.createRadialGradient(px, py + 2, 0, px, py + 2, 15); g.addColorStop(0, 'rgba(255,214,120,.55)'); g.addColorStop(1, 'rgba(255,214,120,0)'); c.fillStyle = g; c.fillRect(px - 15, py - 13, 30, 30); } c.fillStyle = lit ? '#fff0c0' : '#f3e3b4'; c.beginPath(); c.arc(px, py + 2, 2.1, 0, 7); c.fill(); } }
function pole(c, x, y, h) { c.fillStyle = '#4b5158'; c.fillRect(x - 1.3, y - h, 2.6, h); shade(c, x, y, 5, 2); }
function heater(c, x, y) { shade(c, x, y, 8, 3); c.fillStyle = '#5a6068'; c.fillRect(x - 1.5, y - 32, 3, 32); c.fillStyle = '#ffb36b'; rr(c, x - 4, y - 36, 8, 7, 2); c.fill(); c.fillStyle = '#8b9299'; c.beginPath(); c.moveTo(x - 12, y - 36); c.lineTo(x + 12, y - 36); c.lineTo(x, y - 43); c.fill(); }
function plate(c, x, y, text, k = 1) { c.font = `700 ${10 * k}px "Pretendard Variable"`; c.textAlign = 'center'; const w = c.measureText(text).width + 16 * k; shade(c, x, y + 13 * k, w / 2, 3); c.fillStyle = '#6e4a30'; c.fillRect(x - w / 2 + 6, y, 3, 14 * k); c.fillRect(x + w / 2 - 9, y, 3, 14 * k); c.fillStyle = '#f6efdf'; rr(c, x - w / 2, y - 12 * k, w, 17 * k, 3); c.fill(); c.strokeStyle = '#8a5c38'; c.lineWidth = 1.4; c.stroke(); c.fillStyle = '#3f5b3c'; c.fillText(text, x, y); }

// ---------- 공사 현장 ----------
export function cone(c, x, y) { shade(c, x, y, 7, 2.6); c.fillStyle = '#ef7b2d'; c.beginPath(); c.moveTo(x - 5, y); c.lineTo(x + 5, y); c.lineTo(x + 1.3, y - 15); c.lineTo(x - 1.3, y - 15); c.fill(); c.fillStyle = '#fff'; c.beginPath(); c.moveTo(x - 3.7, y - 5); c.lineTo(x + 3.7, y - 5); c.lineTo(x + 2.8, y - 8.4); c.lineTo(x - 2.8, y - 8.4); c.fill(); }
export function tape(c, x0, x1, y) { for (const x of [x0, x1]) { c.fillStyle = '#5a5f66'; c.fillRect(x - 1.5, y - 16, 3, 18); } for (let x = x0, i = 0; x < x1; x += 9, i++) { c.fillStyle = i % 2 ? '#2b2b2b' : '#f2c230'; c.fillRect(x, y - 13, Math.min(9, x1 - x), 5); } }
export function stack(c, x, y, n, col) { shade(c, x + 24, y + 3, 30, 4); for (let i = 0; i < n; i++) { c.fillStyle = col[i % col.length]; rr(c, x + (i % 2) * 3, y - 5 - i * 5, 48, 4.4, 1); c.fill(); } }
export function bags(c, x, y, n) { for (let i = 0; i < n; i++) { c.fillStyle = ['#8a6b4a', '#9b7a56'][i % 2]; rr(c, x + (i % 3) * 20 + (i > 2 ? 9 : 0), y - (i > 2 ? 11 : 0), 19, 11, 4); c.fill(); c.fillStyle = 'rgba(255,255,255,.6)'; c.fillRect(x + (i % 3) * 20 + (i > 2 ? 9 : 0) + 6, y - (i > 2 ? 11 : 0) + 4, 7, 2.6); } }
function barrow(c, x, y) { shade(c, x, y + 2, 15, 4); c.strokeStyle = '#4b5158'; c.lineWidth = 2; c.beginPath(); c.moveTo(x - 20, y - 9); c.lineTo(x + 8, y - 1); c.stroke(); c.fillStyle = '#3f7a5a'; c.beginPath(); c.moveTo(x - 13, y - 16); c.lineTo(x + 13, y - 16); c.lineTo(x + 7, y - 4); c.lineTo(x - 7, y - 4); c.fill(); c.fillStyle = '#6b4a32'; oval(c, x, y - 16, 12, 4); c.fill(); c.fillStyle = '#2b2b2b'; c.beginPath(); c.arc(x + 11, y - 1, 4, 0, 7); c.fill(); }
function site(c, r, k, fence = true) { const [x, y, w, h] = r.rect, b = band(r), W = wide(r), P = (a, q) => [x + w * a, y + b + (h - b) * q];
  if (k === 1) { // 설계: 분필로 그은 자리, 측량 말뚝, 도면을 편 탁자
    c.setLineDash([7, 5]); c.strokeStyle = 'rgba(255,255,255,.95)'; c.lineWidth = 2; const [px, py, a, q] = pondOf(r); oval(c, px, py, a, q); c.stroke(); for (const t of r.spots?.tables || []) { oval(c, t.rect[0] + 20, t.rect[1] + 9, 22, 11); c.stroke(); } rr(c, ...P(.05, .1), w * (W ? .13 : .26), 62, 4); c.stroke(); c.setLineDash([]);
    for (const [a2, q2] of [[.1, .3], [.35, .62], [.66, .24], [.9, .68]]) { const [sx, sy] = P(a2, q2); c.fillStyle = '#b98d5a'; c.fillRect(sx - 1.4, sy - 15, 2.8, 16); c.fillStyle = '#e8483c'; c.beginPath(); c.moveTo(sx + 1, sy - 15); c.lineTo(sx + 11, sy - 11.5); c.lineTo(sx + 1, sy - 8); c.fill(); }
    const [tx, ty] = P(W ? .47 : .36, .84); shade(c, tx, ty + 14, 38, 5); c.fillStyle = '#8a6a43'; c.fillRect(tx - 32, ty, 4, 15); c.fillRect(tx + 28, ty, 4, 15); c.fillStyle = '#b98d5a'; rr(c, tx - 38, ty - 8, 76, 10, 2); c.fill(); c.fillStyle = '#2f6fb3'; c.beginPath(); c.moveTo(tx - 28, ty - 6); c.lineTo(tx + 24, ty - 6); c.lineTo(tx + 29, ty - 22); c.lineTo(tx - 23, ty - 22); c.fill(); c.strokeStyle = 'rgba(255,255,255,.85)'; c.lineWidth = .9; c.strokeRect(tx - 16, ty - 18, 14, 8); oval(c, tx + 11, ty - 14, 8, 4); c.stroke(); }
  if (k === 2) { stack(c, ...P(.72, .32), 7, ['#c49a6c', '#b98a5c']); stack(c, ...P(.76, .5), 4, ['#cda679', '#bd9163']); bags(c, ...P(.66, .8), 3); }
  if (k === 3) { bags(c, ...P(.08, .9), 5); barrow(c, ...P(W ? .5 : .6, .62)); }
  if (k === 4) { stack(c, ...P(.06, .94), 3, ['#e9e3d6', '#d9d2c2']); const [lx, ly] = P(W ? .33 : .36, .4); c.strokeStyle = '#c9a24b'; c.lineWidth = 2.4; c.beginPath(); c.moveTo(lx - 11, ly); c.lineTo(lx - 2, ly - 44); c.lineTo(lx + 2, ly - 44); c.lineTo(lx + 11, ly); for (let i = 1; i < 5; i++) { c.moveTo(lx - 10 + i * 2, ly - i * 9); c.lineTo(lx + 10 - i * 2, ly - i * 9); } c.stroke(); }
  if (!fence) return; for (const [a, q] of [[.05, .98], [.3, .99], [.7, .99], [.95, .98]]) cone(c, ...P(a, q)); tape(c, x + w * .33, x + w * .67, y + h - 4); }

// ---------- 엘리베이터 ----------
function lift(c, x, y, night) { // 옥상으로 나오는 유리 승강기. y 는 내려서는 자리
  const w = 62, h = 64, x0 = x - w / 2, y0 = y - 8 - h; shade(c, x, y - 7, w / 2 + 5, 6);
  c.fillStyle = '#6e4a30'; rr(c, x0 - 3, y0 - 7, w + 6, 9, 3); c.fill(); c.fillStyle = '#7fa36a'; rr(c, x0 - 1, y0 - 11, w + 2, 6, 3); c.fill();
  c.fillStyle = '#3a3128'; rr(c, x0, y0, w, h, 3); c.fill(); c.fillStyle = '#17140f'; rr(c, x0 + 15, y0 + 4, w - 30, 14, 3); c.fill(); c.fillStyle = '#ffb35c'; c.font = '700 11px "Pretendard Variable"'; c.textAlign = 'center'; c.fillText('RF', x, y0 + 15);
  const g = c.createLinearGradient(x0, y0, x0 + w, y0 + h); g.addColorStop(0, night ? '#f7dca0' : '#cfe3ee'); g.addColorStop(1, night ? '#d9a94e' : '#9dbccd'); c.fillStyle = g; c.fillRect(x0 + 6, y0 + 22, w / 2 - 7, h - 24); c.fillRect(x + 1, y0 + 22, w / 2 - 7, h - 24); c.strokeStyle = '#c9a24b'; c.lineWidth = 1.4; c.strokeRect(x0 + 6, y0 + 22, w / 2 - 7, h - 24); c.strokeRect(x + 1, y0 + 22, w / 2 - 7, h - 24);
  c.fillStyle = 'rgba(122,42,47,.85)'; rr(c, x0 + 8, y - 9, w - 16, 8, 2); c.fill(); }

// ---------- 그리기 ----------
// 옥상 전체. parts 가 있으면 정원과 마당을 한 바닥 위에 이어 그린다. 없으면(행사 영상의 배경) 마당만 그린다
export function drawGarden(c, r, o) {
  const ps = r.spots?.parts; if (!ps) return layer(c, r, o, true);
  const [x, y, w, h] = r.rect, k = o.stage, g = { ...r, rect: ps.garden }, b = band(g);
  c.save(); c.beginPath(); c.rect(x, y, w, h); c.clip();
  const top = ps.garden[1] + b; concrete(c, x, top, w, y + h - top); if (k >= 2) deck(c, x, top, w, y + h - top, k === 2 ? .68 : 1);
  skyline(c, x, y, w, top - y, o); railing(c, x, top, w, k >= 4);
  layer(c, g, o, false); layer(c, { id: 'roof_terrace', rect: ps.yard, spots: {} }, o, false); lift(c, ...r.spots.lift, o.hour < 6 || o.hour >= 18);
  c.restore();
}
function layer(c, r, o, alone) {
  const [x, y, w, h] = r.rect, k = o.stage, s = season(o.month), st = o.style || '숲', b = band(r), W = wide(r), P = (a, q) => [x + w * a, y + h * q], night = o.hour < 6 || o.hour >= 18, terr = r.id === 'roof_terrace', snow = s === 'winter' && (o.w?.kind === 'snow' || o.snow);
  const fair = o.props || alone; // 행사가 있는 때: 무대와 꽃 아치, 그릴이 놓인다
  if (alone) { c.save(); c.beginPath(); c.rect(x, y, w, h); c.clip();
    concrete(c, x, y + b, w, h - b); if (k >= 2) deck(c, x, y + b, w, h - b, k === 2 ? .68 : 1);
    skyline(c, x, y, w, b, o); railing(c, x, y + b, w, k >= 4); }
  if (k >= 3) {
    if (terr) { // 잔디 마당
      lawn(c, W ? [[x + w * .5, y + h * .68, w * .36, h * .27]] : [[x + w * .5, y + h * .6, w * .43, h * .26]], s, snow);
      stones(c, (W ? [[.5, .93], [.5, .85], [.5, .77], [.5, .69]] : [[.5, .35], [.5, .395], [.5, .44], [.5, .84], [.5, .885], [.5, .93]]).map(p => P(...p)));
      if (k >= 4 && s !== 'winter' && !fair) { blanket(c, ...P(W ? .24 : .16, W ? .68 : .66), '#d9534f', '#fbf3e4'); blanket(c, ...P(W ? .7 : .66, W ? .74 : .7), '#4f86c6', '#fbf3e4'); }
    } else {
      lawn(c, W ? [[x + w * .36, y + h * .62, w * .17, h * .3], [x + w * .69, y + h * .58, w * .13, h * .27], [x + w * .9, y + h * .68, w * .1, h * .26]] : [[x + w * .3, y + h * .6, w * .27, h * .2], [x + w * .76, y + h * .48, w * .22, h * .12], [x + w * .72, y + h * .78, w * .25, h * .12]], s, snow);
      stones(c, W ? [[.495, .95], [.49, .87], [.475, .79], [.465, .71], [.46, .63], [.465, .55], [.48, .47], [.49, .39]].map(p => P(...p)) : [[.5, .24], [.5, .30], [.49, .36], [.52, .42], [.55, .48], [.56, .61], [.55, .67], [.63, .70], [.37, .84], [.44, .86]].map(p => P(...p)));
      pond(c, r, s, true);
    }
  }
  const fy = y + b + 15;
  if (k >= 3 && (!terr || alone)) { // 난간을 따라 놓은 화단
    const seg = W ? 8 : 4; for (let i = 0; i < seg; i++) { const fw = w / seg - 22, fx = x + 11 + i * w / seg; if (!terr || Math.abs(fx + fw / 2 - x - w / 2) > (W ? 190 : 100)) flowers(c, fx, fy, fw, st, s); }
  }
  const G = []; const put = (yy, f) => G.push([yy, f]);
  if (k >= 3) for (const [a, q, z] of terr
    ? (W ? Array.from({ length: 26 }, (_, i) => { const th = i / 26 * 6.283; return [.5 + Math.cos(th) * .385, .68 + Math.sin(th) * .3, .95]; }) : Array.from({ length: 22 }, (_, i) => { const th = i / 22 * 6.283; return [.5 + Math.cos(th) * .455, .6 + Math.sin(th) * .285, .95]; })).filter(([a, q]) => q < .97 && !(Math.abs(a - .5) < .11 && q > .7))
    : (W ? [[.19, .6, 1.1], [.25, .88, 1], [.33, .34, 1], [.5, .66, .9], [.57, .78, 1.1], [.6, .6, 1], [.66, .8, 1], [.79, .6, 1], [.82, .82, 1.1], [.96, .62, 1], [.1, .96, 1.1], [.14, .78, 1], [.9, .36, 1], [.05, .74, 1]] : [[.08, .385, .9], [.27, .4, 1], [.4, .47, .9], [.06, .67, 1], [.33, .745, 1.1], [.6, .415, .9], [.9, .555, 1], [.68, .56, .9], [.6, .86, 1], [.93, .8, 1], [.24, .8, .9], [.44, .335, .9], [.62, .7, .8]])) { const p = P(a, q); put(p[1], () => drift(c, p[0], p[1], z, st, s)); }
  if (k >= 4) for (const [a, q] of terr ? (W ? [[.13, .5], [.87, .5], [.2, .93], [.8, .93]] : [[.03, .5], [.97, .5], [.08, .82], [.3, .895], [.7, .895]]) : (W ? [[.515, .9], [.44, .66], [.505, .44], [.62, .74], [.78, .72], [.25, .6]] : [[.45, .3], [.455, .4], [.61, .48], [.5, .63], [.6, .735], [.3, .85]])) { const p = P(a, q); put(p[1], () => lantern(c, ...p, night)); }
  if (k >= 3) for (const [a, q, z] of terr ? (W ? [[.03, .5, 1.25], [.97, .5, 1.25], [.045, .96, 1.1], [.955, .62, 1]] : [[.07, .38, 1.15], [.93, .38, 1.15], [.06, .99, 1.05], [.95, .76, .95]])
    : (W ? [[.025, .5, 1.2], [.235, .42, 1.15], [.475, .36, 1], [.615, .4, 1.2], [.79, .36, 1.1], [.975, .44, 1.2], [.03, .95, 1.15], [.56, .97, 1.05], [.985, .97, 1.1], [.36, .97, .9]] : [[.07, .44, 1.1], [.94, .41, 1.1], [.33, .41, .95], [.95, .63, 1.15], [.06, .79, 1.05], [.34, .99, 1], [.96, .985, 1.1], [.67, .99, .85], [.66, .64, .85]])) { const p = P(a, q); put(p[1], () => tree(c, p[0], p[1], z, s, st, night && k >= 4)); }
  if (k >= 3 && !terr) for (const [a, q, z] of W ? [[.265, .95, 1], [.44, .96, .9], [.66, .95, 1], [.755, .47, .8], [.84, .96, 1]] : [[.05, .56, .9], [.9, .54, .8], [.62, .55, .8], [.08, .93, .9], [.7, .88, .8]]) { const p = P(a, q); put(p[1], () => shrub(c, p[0], p[1], z, s)); }
  if (k >= 3 && !terr) { const a = W ? [x + w * .055, y + h * .4, w * .125, 86] : [x + w * .05, y + h * .255, w * .27, 66]; if (k >= 4) put(a[1] + a[3], () => pergola(c, ...a, s, st, night)); const g = W ? [x + w * .005 + 6, y + h * .7, 0, 0] : [x + w * .69, y + h * .25, w * .24, 62]; if (!W) put(g[1] + g[3], () => greenhouse(c, ...g, s)); }
  if (k >= 4) {
    for (const t of r.spots?.tables || []) put(t.rect[1] + 12, () => table(c, t, s, night)); for (const [bx, by] of r.spots?.benches || []) put(by, () => bench(c, bx, by));
    if (terr) for (const [a, q] of W ? [[.3, .95], [.68, .95]] : [[.40, .955], [.63, .955]]) { const p = P(a, q); put(p[1], () => bench(c, ...p)); } // 마당의 벤치
    if (terr && s !== 'winter') for (const [a, q, col] of W ? [[.22, .95, '#f3efe4'], [.76, .93, '#f3efe4']] : [[.25, .905, '#f3efe4']]) { const p = P(a, q); put(p[1], () => sunbed(c, ...p, col)); }
    if (terr && s === 'winter') for (const [a, q] of W ? [[.2, .6], [.8, .6]] : [[.14, .5], [.86, .5], [.33, .95]]) { const p = P(a, q); put(p[1], () => heater(c, ...p)); }
    if (s === 'winter' && !terr) { const p = P(W ? .355 : .335, W ? .56 : .545); put(p[1], () => heater(c, ...p)); const q2 = P(W ? .895 : .66, W ? .72 : .815); put(q2[1], () => heater(c, ...q2)); }
    if (terr) { const gx = x + w - (W ? 120 : 92), gy = y + h - 34; if (alone || /바비큐/.test(o.props || '')) put(gy, () => { // 그릴과 조리대
        shade(c, gx + 28, gy + 12, 44, 6); c.fillStyle = '#8a5c38'; rr(c, gx + 30, gy - 10, 46, 18, 2); c.fill(); c.fillStyle = '#b07f54'; c.fillRect(gx + 30, gy - 10, 46, 4); c.fillStyle = '#3b3f45'; c.fillRect(gx - 9, gy + 2, 3, 12); c.fillRect(gx + 13, gy + 2, 3, 12); rr(c, gx - 16, gy - 12, 38, 16, 6); c.fill(); c.fillStyle = '#5a6068'; c.beginPath(); c.ellipse(gx + 3, gy - 12, 19, 11, 0, Math.PI, 0); c.fill(); c.fillStyle = '#c9a24b'; c.fillRect(gx - 3, gy - 24, 12, 2.4); });
      const fx = fireX(r), fy2 = y + h - 36; put(fy2, () => { shade(c, fx, fy2 + 4, 24, 7); for (let i = 0; i < 10; i++) { const t = i / 10 * 6.283; c.fillStyle = i % 2 ? '#8d8778' : '#a39d8f'; oval(c, fx + Math.cos(t) * 18, fy2 + Math.sin(t) * 8, 6, 4.4); c.fill(); } c.fillStyle = '#2e2a26'; oval(c, fx, fy2, 13, 5.5); c.fill(); c.strokeStyle = '#6b4a32'; c.lineWidth = 3.4; c.beginPath(); c.moveTo(fx - 8, fy2 + 2); c.lineTo(fx + 7, fy2 - 3); c.moveTo(fx - 7, fy2 - 3); c.lineTo(fx + 8, fy2 + 2); c.stroke(); }); }
  }
  G.sort((a, q) => a[0] - q[0]).forEach(([, f]) => f());
  if (terr && k >= 4 && fair) { // 무대와 꽃 아치
    const cx = x + w / 2, sw = W ? 340 : 250, sy = y + b + 6; c.fillStyle = 'rgba(30,25,15,.22)'; c.fillRect(cx - sw / 2 + 4, sy + 40, sw, 7); c.fillStyle = '#a8764b'; rr(c, cx - sw / 2, sy - 6, sw, 46, 3); c.fill(); for (let i = 0; i < 46; i += 8) { c.fillStyle = 'rgba(95,62,35,.28)'; c.fillRect(cx - sw / 2, sy - 6 + i, sw, 1); } c.fillStyle = '#7d5435'; c.fillRect(cx - sw / 2, sy + 37, sw, 5);
    c.strokeStyle = '#6e4a30'; c.lineWidth = 5; c.beginPath(); c.moveTo(cx - 74, sy + 6); c.lineTo(cx - 74, sy - 24); c.quadraticCurveTo(cx, sy - 62, cx + 74, sy - 24); c.lineTo(cx + 74, sy + 6); c.stroke(); const Q = (BLOOM[st])[s]; for (let i = 0; i <= 34; i++) { const t = i / 34, ax = cx - 74 + 148 * t, ay = (1 - t) * (1 - t) * (sy - 24) + 2 * t * (1 - t) * (sy - 62) + t * t * (sy - 24), q = hash(`a${i}`); c.fillStyle = '#5c8f5c'; c.beginPath(); c.arc(ax + q % 4, ay + q % 5, 4.4, 0, 7); c.fill(); c.fillStyle = Q[q % 3]; c.beginPath(); c.arc(ax, ay - 2 + q % 4, 3.4, 0, 7); c.fill(); }
    if (!alone) plate(c, cx, sy - 50, o.props, 1);
  }
  if (night) { c.fillStyle = 'rgba(14,20,48,.44)'; c.fillRect(x, y + b, w, h - b); }
  if (k >= 4) { // 줄전구
    const L = terr && !fair ? [] : terr ? (W ? [[.09, .34, .44, .1], [.56, .1, .91, .34], [.09, .34, .91, .34]] : [[.1, .31, .33, .1], [.67, .1, .9, .31], [.1, .31, .9, .31], [.1, .31, .9, .62], [.9, .31, .1, .62]]) : (W ? [[.2, .3, .44, .3], [.44, .3, .58, .3], [.8, .3, .97, .3]] : [[.05, .42, .5, .38], [.5, .38, .95, .36], [.05, .64, .46, .66]]);
    for (const [a, q, a2, q2] of L) if (Math.abs(a - a2) > .1) { const p = P(a, q), p2 = P(a2, q2); if (!terr || q > .2) pole(c, p[0], p[1] + 44, 46); if (!terr || q2 > .2) pole(c, p2[0], p2[1] + 44, 46); bulbs(c, p[0], p[1], p2[0], p2[1], 10, night, Math.round(Math.abs(p2[0] - p[0]) / 24)); }
  }
  if (night && k >= 4 && !terr) for (const t of r.spots?.tables || []) { const g = c.createRadialGradient(t.rect[0] + 20, t.rect[1] + 6, 2, t.rect[0] + 20, t.rect[1] + 6, 44); g.addColorStop(0, 'rgba(255,205,110,.34)'); g.addColorStop(1, 'rgba(255,205,110,0)'); c.fillStyle = g; c.fillRect(t.rect[0] - 24, t.rect[1] - 38, 88, 88); }
  if (k >= 4 && !terr && o.name) plate(c, ...P(W ? .5 : .5, W ? .44 : .255).map((v, i) => i ? v : v + (W ? 0 : 0)), o.name, 1);
  if (k > 0 && k < 5) site(c, r, k, terr || alone);
  if (k === 0 && !terr) plate(c, x + w / 2, y + h * .9, '옥상정원 예정지 · 건물관리본부', 1.25);
  if (alone) c.restore();
}

// ---------- 움직이는 것 ----------
const fireX = r => r.rect[0] + (wide(r) ? 130 : r.rect[2] * .29);
export function gardenLife(c, r, t, o) {
  const ps = r.spots?.parts;
  if (ps) { life(c, { ...r, rect: ps.garden }, t, o, false); life(c, { id: 'roof_terrace', rect: ps.yard }, t, o, false); falls(c, r, t, o); } else { life(c, r, t, o, true); falls(c, r, t, o); }
}
function falls(c, r, t, o) { // 눈, 비, 꽃잎, 낙엽, 바람, 안개
  const [x, y, w, h] = r.rect, k = o.stage, s = season(o.month), v = o.w?.wind ?? 8, on = (q, u) => ((q + t * u) % w + w) % w; // on: 바람에 밀려 옆으로 흐르는 자리
  const fall = o.w?.kind === 'snow' ? ['rgba(255,255,255,.95)', 60, 1.5] : k >= 3 && s === 'spring' && o.month === 4 ? ['rgba(247,190,210,.95)', 16, 2] : k >= 3 && s === 'autumn' ? ['rgba(214,120,60,.9)', 10, 2.4] : null;
  if (fall) for (let i = 0; i < fall[1]; i++) { const q = hash(`f${i}${r.id}`), yy = (q % h + t * (14 + q % 12)) % h, xx = on((q >>> 5) % w, v * .9) + Math.sin(t * .8 + i) * 9; c.fillStyle = fall[0]; oval(c, x + Math.max(3, Math.min(w - 3, xx)), y + yy, fall[2], fall[2] * .8); c.fill(); }
  if (o.w?.kind === 'rain') { c.strokeStyle = 'rgba(190,215,235,.7)'; c.lineWidth = 1; for (let i = 0; i < 46; i++) { const q = hash(`r${i}${r.id}`), yy = (q % h + t * 260) % (h - 10), xx = (q >>> 5) % w; c.beginPath(); c.moveTo(x + xx, y + yy); c.lineTo(x + Math.max(0, xx - 1 - v * .22), y + yy + 8); c.stroke(); } }
  if (v >= 20) { c.lineWidth = 1.2; c.lineCap = 'round'; for (let i = 0; i < Math.min(9, v / 5); i++) { const q = hash(`w${i}${r.id}`), f = (t * (.25 + v / 120) + (q % 100) / 100) % 1, a = x + w * (f * 1.3 - .15), b = y + 20 + (q >>> 7) % Math.max(1, h - 40); c.strokeStyle = `rgba(255,255,255,${(.6 * Math.sin(Math.PI * f)).toFixed(2)})`; c.beginPath(); c.moveTo(Math.max(x, a - 46), b); c.quadraticCurveTo(a - 18, b - 7, Math.min(x + w, a), b - 1); c.stroke(); } } // 센 바람
  if (o.w?.kind === 'fog') for (let i = 0; i < 7; i++) { const q = hash(`g${i}${r.id}`), a = x + on((q >>> 4) % w, 3 + v * .4), b = y + h * (i + .5) / 7, R = w * .42, g = c.createRadialGradient(a, b, 0, a, b, R); g.addColorStop(0, 'rgba(238,241,244,.5)'); g.addColorStop(1, 'rgba(238,241,244,0)'); c.fillStyle = g; c.fillRect(x, Math.max(y, b - R), w, Math.min(y + h, b + R) - Math.max(y, b - R)); }
}
function life(c, r, t, o, alone) {
  const [x, y, w, h] = r.rect, k = o.stage, s = season(o.month), b = band(r), terr = r.id === 'roof_terrace', night = o.hour < 6 || o.hour >= 18;
  if (k >= 3 && !terr && s !== 'winter') { const [px, py, a, q] = pondOf(r); c.save(); oval(c, px, py, a, q); c.clip(); c.strokeStyle = 'rgba(255,255,255,.5)'; c.lineWidth = 1; for (let i = 0; i < 3; i++) { const f = (t * .22 + i / 3) % 1; c.globalAlpha = 1 - f; oval(c, px + (i - 1) * a * .3, py, a * .55 * f, q * .55 * f); c.stroke(); } c.globalAlpha = 1; for (let i = 0; i < 3; i++) { const g = t * .35 + i * 2.1, fx = px + Math.cos(g) * a * .55, fy = py + Math.sin(g * 1.3) * q * .5; c.fillStyle = ['#f08a4b', '#ffffff', '#e0523f'][i]; oval(c, fx, fy, 5, 2); c.fill(); } c.restore(); }
  if (k === 5 && !night && (s === 'spring' || s === 'summer')) for (let i = 0; i < 3; i++) { const g = t * .5 + i * 2.6, bx = x + w * (.25 + i * .25) + Math.sin(g) * 34, by = y + b + 46 + Math.sin(g * 1.7) * 18 + i * 40, f = Math.abs(Math.sin(t * 9 + i)) * 3.4 + .6; c.fillStyle = ['#f6c244', '#ffffff', '#8fb3f0'][i]; oval(c, bx - f, by, f, 2.6); c.fill(); oval(c, bx + f, by, f, 2.6); c.fill(); }
  if (terr && k === 5 && o.fire) { const fx = fireX(r), fy = y + h - 38; for (let i = 0; i < 5; i++) { c.fillStyle = ['#ff8a3c', '#ffb347', '#ffe08a'][i % 3]; const q = 9 + Math.sin(t * 8 + i * 1.7) * 3; c.beginPath(); c.moveTo(fx - 8 + i * 3.6, fy); c.quadraticCurveTo(fx - 8 + i * 4, fy - q * 1.6, fx - 4 + i * 2.4, fy - q * 2); c.quadraticCurveTo(fx - 1 + i * 2.6, fy - q, fx - 3 + i * 3.6, fy); c.fill(); } }
  if (terr && o.grill) { const gx = x + w - (wide(r) ? 117 : 89), gy = y + h - 60; for (let i = 0; i < 4; i++) { const f = (t * .35 + i / 4) % 1; c.fillStyle = `rgba(235,235,235,${.45 * (1 - f)})`; c.beginPath(); c.arc(gx + Math.sin(t + i) * 5, gy - f * 40, 4 + f * 8, 0, 7); c.fill(); } }
  if (terr && o.cut != null) { const cx = x + w / 2; ribbon(c, cx - 112, cx + 112, y + b + 66, o.cut, [], t, .8); if (o.cut > 0 && o.cut < 2.6) for (let i = 0; i < 40; i++) { const q = hash(`k${i}`), yy = (q % 150 + t * (40 + q % 30)) % 170; c.fillStyle = ['#e2c27a', '#d9364a', '#ffffff', '#8fb3f0'][i % 4]; c.fillRect(cx - 120 + (q >>> 6) % 240, y + b + yy, 4, 2.6); } } // 개소식: 무대 앞의 테이프
  if (k > 0 && k < 5 && (terr || alone) && Math.sin(t * 5) > 0) { c.fillStyle = '#ffb02e'; for (const a of [.33, .67]) { c.beginPath(); c.arc(x + w * a, y + h - 23, 3, 0, 7); c.fill(); } } // 안전 경광등
}

// 개소식의 테이프. cut: 0 팽팽함 → 1 잘려 떨어짐. 가위는 사람마다 하나씩 든다
export function ribbon(c, x0, x1, y, cut, hands = [], t = 0, k = 1) {
  const mid = (x0 + x1) / 2, f = Math.max(0, Math.min(1, cut)), drop = f * f * 46 * k, gap = f * (x1 - x0) * .2, red = '#d9364a', band = (a, b, ya, yb) => { c.beginPath(); c.moveTo(a, ya); c.quadraticCurveTo((a + b) / 2, (ya + yb) / 2 + (7 + Math.sin(t * 2) * 1.4) * k + drop * .5, b, yb); c.strokeStyle = '#a81f34'; c.lineWidth = 9 * k; c.stroke(); c.strokeStyle = red; c.lineWidth = 7 * k; c.stroke(); c.strokeStyle = 'rgba(255,255,255,.35)'; c.lineWidth = 1.6 * k; c.stroke(); };
  for (const x of [x0, x1]) { c.fillStyle = '#c9a24b'; c.fillRect(x - 2.4 * k, y - 10 * k, 4.8 * k, 44 * k); c.fillStyle = '#e8cd85'; c.beginPath(); c.arc(x, y - 12 * k, 5 * k, 0, 7); c.fill(); }
  c.lineCap = 'round'; if (f === 0) band(x0, x1, y, y); else { band(x0, mid - gap, y, y + drop); band(mid + gap, x1, y + drop, y); }
  for (const [bx, by] of f === 0 ? [[mid, y + 4 * k]] : [[mid - gap, y + drop], [mid + gap, y + drop]]) for (const s of [-1, 1]) { c.fillStyle = red; c.beginPath(); c.ellipse(bx + s * 9 * k, by - 3 * k, 9 * k, 5.4 * k, s * .5, 0, 7); c.fill(); c.fillStyle = '#a81f34'; c.beginPath(); c.arc(bx, by, 3.6 * k, 0, 7); c.fill(); }
  for (const hx of hands) { const open = f === 0 ? .42 + Math.sin(t * 5 + hx) * .14 : Math.max(.03, .42 - f * 1.6), hy = y + 1 * k; c.save(); c.translate(hx, hy); for (const s of [-1, 1]) { c.save(); c.rotate(s * open); c.fillStyle = '#eef1f4'; c.beginPath(); c.moveTo(-1.8 * k, 0); c.lineTo(0, -19 * k); c.lineTo(1.8 * k, 0); c.fill(); c.strokeStyle = '#c9a24b'; c.lineWidth = 2.4 * k; c.beginPath(); c.arc(s * 1.5 * k, 8 * k, 4.4 * k, 0, 7); c.stroke(); c.restore(); } c.fillStyle = '#8a6a2a'; c.beginPath(); c.arc(0, 0, 1.8 * k, 0, 7); c.fill(); c.restore(); }
  if (f > 0 && f < 1) { c.font = `800 ${22 * k}px "Pretendard Variable"`; c.textAlign = 'center'; c.fillStyle = '#fff'; c.strokeStyle = '#a81f34'; c.lineWidth = 5 * k; c.strokeText('싹둑!', mid, y - 34 * k - f * 10 * k); c.fillText('싹둑!', mid, y - 34 * k - f * 10 * k); }
}

// ---------- 건물 바깥에서 보이는 옥상 ----------
export function roofSvg(x, w, top, stage, month, night) {
  const s = season(month), out = [], T = top - 10, L = { spring: '#f2a9c4', summer: '#4f9a5c', autumn: '#dd7a3b', winter: '#7f9a86' }[s];
  if (stage >= 4) out.push(`<rect x="${x}" y="${T - 12}" width="${w}" height="12" fill="rgba(205,230,240,.35)" stroke="#8a5c38" stroke-width="1.4"/>`);
  else out.push(Array.from({ length: 19 }, (_, i) => `<path d="M${x + i * w / 19} ${T} v-11 h${w / 19} v11" fill="rgba(232,120,40,.45)" stroke="#d4641e" stroke-width=".7"/>`).join(''));
  if (stage >= 3) for (const [a, k] of [[.045, 1.1], [.12, .85], [.87, .9], [.95, 1.15]]) { const px = x + w * a; out.push(`<rect x="${px - 1.5}" y="${T - 16 * k}" width="3" height="${16 * k}" fill="#6b4a32"/><circle cx="${px}" cy="${T - 24 * k}" r="${11 * k}" fill="${L}"/><circle cx="${px - 4 * k}" cy="${T - 29 * k}" r="${5 * k}" fill="#fff" opacity=".28"/>`); }
  if (stage >= 4) { const B = Array.from({ length: 13 }, (_, i) => { const t = i / 12; return `<circle cx="${x + 20 + (w - 40) * t}" cy="${T - 20 + Math.sin(t * Math.PI * 3) ** 2 * 6}" r="2" fill="${night ? '#ffe2a0' : '#f3e3b4'}" ${night ? 'filter="url(#glow)"' : ''}/>`; }).join(''); out.push(B); }
  if (stage > 0 && stage < 4) { const cx = x + w * .09, up = T - 62; out.push(`<g stroke="#e0a021" stroke-width="2.4" fill="none"><path d="M${cx} ${T} V${up} M${cx - 16} ${up} H${cx + 78} M${cx} ${up - 10} L${cx + 74} ${up} M${cx} ${up - 10} L${cx - 15} ${up} M${cx} ${up} v-10"/></g><path d="M${cx + 62} ${up} v20" stroke="#333" stroke-width="1"/><rect x="${cx + 55}" y="${up + 20}" width="14" height="8" fill="${stage === 2 ? '#c49a6c' : stage === 3 ? '#4f9a5c' : '#9aa3ab'}"><animateTransform attributeName="transform" type="translate" values="0 0;0 12;0 0" dur="6s" repeatCount="indefinite"/></rect><rect x="${cx - 20}" y="${up - 2}" width="9" height="7" fill="#5a6068"/>`); }
  return out.join('');
}
