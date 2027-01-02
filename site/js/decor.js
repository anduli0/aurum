import { pantryTables } from './local.js';
// 과별 인테리어: 업무 성격이 벽과 소품에서 보이게 한다. 벽 장식은 방 위쪽 띠(높이 34)에 그린다.
const G = '#c9a24b';
function rr(c, x, y, w, h, r, f) { c.beginPath(); c.roundRect(x, y, w, h, r); if (f) { c.fillStyle = f; c.fill(); } }
const txt = (c, s, x, y, f = '#e2c27a', font = '600 8.8px "Pretendard Variable"', al = 'center') => { c.fillStyle = f; c.font = font; c.textAlign = al; c.fillText(s, x, y); };
const frame = (c, x, y, w, h, f) => { rr(c, x, y, w, h, 2, f); c.strokeStyle = '#3a2a1c'; c.lineWidth = 1.2; c.stroke(); };
function chart(c, x, y, w, h, seed, col = '#5fd39a') { c.strokeStyle = col; c.lineWidth = 1.2; c.beginPath(); for (let i = 0; i <= 10; i++) { const v = Math.sin(i * 1.3 + seed) * 0.28 + Math.sin(i * 0.6 + seed * 2) * 0.2 + 0.5; c[i ? 'lineTo' : 'moveTo'](x + 3 + i * (w - 6) / 10, y + 3 + v * (h - 6)); } c.stroke(); }
const rug = (c, r, col) => { const [x, y, w, h] = r.rect; rr(c, x + 14, y + 42, w - 28, h - 58, 10, col); c.strokeStyle = 'rgba(255,248,230,.45)'; c.lineWidth = 1.5; rr(c, x + 19, y + 47, w - 38, h - 68, 7); c.stroke(); };

const D = {
  semi_desk(c, x, y, w) { // 공급망 도표와 웨이퍼
    frame(c, x + 24, y + 8, w - 130, 26, '#13222b'); const n = 7, s = (w - 170) / n;
    for (let i = 0; i < n; i++) { rr(c, x + 34 + i * s, y + 15, s * 0.6, 12, 3, ['#2f6f8f', '#3b8f6f', '#8f6f2f'][i % 3]); if (i < n - 1) { c.fillStyle = G; c.fillRect(x + 34 + i * s + s * 0.62, y + 20, s * 0.32, 1.6); } }
    for (const k of [0, 1]) { c.beginPath(); c.arc(x + w - 78 + k * 34, y + 21, 13, 0, 7); c.fillStyle = k ? '#8fb7d9' : '#c7a6d9'; c.fill(); c.strokeStyle = 'rgba(255,255,255,.5)'; c.lineWidth = 0.5; for (let i = -2; i <= 2; i++) { c.beginPath(); c.moveTo(x + w - 78 + k * 34 + i * 5, y + 10); c.lineTo(x + w - 78 + k * 34 + i * 5, y + 32); c.moveTo(x + w - 90 + k * 34, y + 21 + i * 5); c.lineTo(x + w - 66 + k * 34, y + 21 + i * 5); c.stroke(); } }
  },
  bigtech_desk(c, x, y, w) { // 네온 구름과 데모 화면
    c.strokeStyle = '#7fd4ff'; c.lineWidth = 2; c.shadowColor = '#7fd4ff'; c.shadowBlur = 8; c.beginPath(); c.arc(x + 48, y + 23, 8, Math.PI * 0.6, Math.PI * 1.6); c.arc(x + 60, y + 16, 9, Math.PI, Math.PI * 1.9); c.arc(x + 74, y + 23, 8, Math.PI * 1.4, Math.PI * 0.4); c.closePath(); c.stroke(); c.shadowBlur = 0;
    for (let i = 0; i < 4; i++) { frame(c, x + 110 + i * 70, y + 8, 60, 25, '#10151c'); chart(c, x + 110 + i * 70, y + 8, 60, 25, i + 1, ['#7fd4ff', '#f3b75b', '#5fd39a', '#e08fb0'][i]); }
    txt(c, 'SHIP THE ANSWER', x + w - 110, y + 25, '#f0a8c8', '500 11px "Pretendard Variable"');
  },
  growth_desk(c, x, y, w) { // 낙서 화이트보드와 로켓
    frame(c, x + 20, y + 7, w - 110, 28, '#fbfbf7'); c.strokeStyle = '#d05555'; c.lineWidth = 1.4; c.beginPath(); c.moveTo(x + 32, y + 30); c.quadraticCurveTo(x + 90, y + 28, x + 130, y + 11); c.stroke(); c.beginPath(); c.moveTo(x + 124, y + 10); c.lineTo(x + 131, y + 11); c.lineTo(x + 127, y + 17); c.stroke();
    txt(c, '왜 지금?', x + 170, y + 24, '#2f6f8f', '700 10px "Pretendard Variable"'); txt(c, '반증 먼저!', x + 236, y + 26, '#3b8f6f', '700 10px "Pretendard Variable"');
    const X = x + w - 56; c.save(); c.translate(X, y + 24); c.rotate(0.5); rr(c, -5, -14, 10, 22, 5, '#f4efe4'); c.fillStyle = '#d05555'; c.beginPath(); c.moveTo(-5, -8); c.lineTo(0, -18); c.lineTo(5, -8); c.fill(); c.fillStyle = '#7fa8d6'; c.beginPath(); c.arc(0, -3, 2.4, 0, 7); c.fill(); c.fillStyle = '#f3b75b'; c.beginPath(); c.moveTo(-3, 8); c.lineTo(0, 15); c.lineTo(3, 8); c.fill(); c.restore();
  },
  consumer_desk(c, x, y, w) { // 쇼윈도 선반
    rr(c, x + 20, y + 28, w - 40, 4, 1, '#8a5a3a');
    for (let i = 0; i < Math.floor((w - 60) / 44); i++) { const X = x + 40 + i * 44, k = i % 4, col = ['#b0603f', '#2f5a4f', '#d9b98a', '#6b2e35'][k];
      if (k < 2) { rr(c, X - 9, y + 15, 18, 13, 3, col); c.strokeStyle = col; c.lineWidth = 1.8; c.beginPath(); c.arc(X, y + 15, 6, Math.PI, 0); c.stroke(); c.fillStyle = G; c.fillRect(X - 2, y + 19, 4, 3); }
      else if (k === 2) { rr(c, X - 6, y + 17, 12, 11, 2, 'rgba(240,200,150,.9)'); c.fillStyle = G; c.fillRect(X - 2.5, y + 11, 5, 6); } else { c.fillStyle = col; c.beginPath(); c.moveTo(X - 9, y + 28); c.lineTo(X - 7, y + 20); c.lineTo(X + 2, y + 25); c.lineTo(X + 9, y + 28); c.fill(); c.fillRect(X - 8, y + 21, 1.6, 7); } }
  },
  health_desk(c, x, y, w) { // 임상 달력, 십자, 약병
    frame(c, x + 22, y + 7, 130, 28, '#fbfbf7'); for (let i = 0; i < 12; i++) for (let j = 0; j < 3; j++) { c.fillStyle = (i * 7 + j * 5) % 9 === 0 ? '#e08f8f' : (i + j) % 5 === 0 ? '#8fc7b0' : '#e4e4dc'; c.fillRect(x + 27 + i * 10, y + 12 + j * 7, 8, 5); }
    rr(c, x + 176, y + 9, 24, 24, 5, '#2f8f7a'); c.fillStyle = '#fff'; c.fillRect(x + 185, y + 14, 6, 14); c.fillRect(x + 181, y + 18, 14, 6);
    for (let i = 0; i < 4; i++) { rr(c, x + w - 130 + i * 24, y + 14, 14, 18, 3, ['#d98f4a', '#7fa8d6', '#d98f4a', '#a58fd0'][i]); c.fillStyle = '#f4f0e6'; c.fillRect(x + w - 131 + i * 24, y + 11, 16, 5); }
  },
  macro_desk(c, x, y, w) { // 세계 시계 다섯과 지도
    ['서울', '뉴욕', '런던', '도쿄', '파리'].forEach((n, i) => { const X = x + 44 + i * 46; c.beginPath(); c.arc(X, y + 17, 11, 0, 7); c.fillStyle = '#fdfaf0'; c.fill(); c.strokeStyle = G; c.lineWidth = 1.6; c.stroke(); c.strokeStyle = '#2a201a'; c.lineWidth = 1.1; c.beginPath(); c.moveTo(X, y + 17); c.lineTo(X + Math.sin(i * 1.7) * 5, y + 17 - Math.cos(i * 1.7) * 5); c.moveTo(X, y + 17); c.lineTo(X + 6, y + 12 + i); c.stroke(); txt(c, n, X, y + 37, '#fff1cf', '600 7.5px "Pretendard Variable"'); });
    frame(c, x + 290, y + 7, w - 330, 29, '#1f3547'); c.fillStyle = '#6f9f7f'; [[20, 12, 16, 6], [30, 21, 7, 6], [w * 0.21, 10, 12, 5], [w * 0.23, 19, 10, 7], [w * 0.31, 11, 28, 7], [w * 0.38, 22, 9, 5]].forEach(([a, b, p, q]) => { c.beginPath(); c.ellipse(x + 296 + a, y + 7 + b - 1, p, q, 0.2, 0, 7); c.save(); c.clip(); c.fillRect(x + 291, y + 8, w - 332, 27); c.restore(); });
  },
  oil_desk(c, x, y, w) { // 드럼통, 송유관, 펌프잭
    c.fillStyle = '#5b6a72'; c.fillRect(x + 20, y + 24, w - 40, 5); for (let i = 0; i < 6; i++) { c.fillStyle = '#46535a'; c.fillRect(x + 50 + i * 55, y + 21, 5, 11); }
    for (let i = 0; i < 3; i++) { const X = x + 28 + i * 24; rr(c, X, y + 8, 18, 26, 3, ['#2c5d7c', '#a33c32', '#2c5d7c'][i]); c.fillStyle = 'rgba(255,255,255,.35)'; c.fillRect(X, y + 15, 18, 1.6); c.fillRect(X, y + 25, 18, 1.6); }
    const X = x + w - 70; c.strokeStyle = '#2a2a2a'; c.lineWidth = 2.6; c.beginPath(); c.moveTo(X - 10, y + 34); c.lineTo(X, y + 14); c.lineTo(X + 10, y + 34); c.moveTo(X - 22, y + 19); c.lineTo(X + 22, y + 9); c.stroke(); c.fillStyle = '#a33c32'; c.beginPath(); c.arc(X + 22, y + 11, 5, 0, 7); c.fill();
    frame(c, x + 118, y + 6, 120, 16, '#10151c'); txt(c, 'WTI · BRENT · 재고', x + 178, y + 17, '#f3b75b');
  },
  sns_desk(c, x, y, w) { // 타임라인 화면 벽
    const n = Math.floor((w - 40) / 42); for (let i = 0; i < n; i++) { const X = x + 22 + i * 42; rr(c, X, y + 6, 34, 31, 4, '#10151c'); c.fillStyle = ['#7fa8d6', '#e08fb0', '#5fd39a', '#f3b75b'][i % 4]; c.beginPath(); c.arc(X + 7, y + 13, 3, 0, 7); c.fill(); c.fillStyle = '#59636f'; for (let k = 0; k < 4; k++) c.fillRect(X + 5, y + 20 + k * 4, 24 - (i * 3 + k * 5) % 11, 1.8); }
  },
  reg_desk(c, x, y, w) { // 뉴스 채널과 법전, 저울
    for (let i = 0; i < 2; i++) { frame(c, x + 24 + i * 78, y + 6, 70, 30, '#16222e'); c.fillStyle = '#a33c32'; c.fillRect(x + 26 + i * 78, y + 28, 66, 6); txt(c, 'LIVE', x + 38 + i * 78, y + 33.5, '#fff', '600 6px "Pretendard Variable"'); c.fillStyle = '#e3b08a'; c.beginPath(); c.arc(x + 62 + i * 78, y + 16, 5, 0, 7); c.fill(); c.fillStyle = '#3a4a5a'; c.fillRect(x + 55 + i * 78, y + 21, 14, 7); }
    for (let i = 0; i < 14; i++) rr(c, x + 192 + i * 8, y + 10, 6.4, 24, 1, i % 3 ? '#6b2e35' : '#2c3a55');
    const X = x + w - 44; c.strokeStyle = G; c.lineWidth = 1.8; c.beginPath(); c.moveTo(X, y + 8); c.lineTo(X, y + 34); c.moveTo(X - 14, y + 13); c.lineTo(X + 14, y + 13); c.stroke(); for (const k of [-14, 14]) { c.beginPath(); c.arc(X + k, y + 20, 5, 0, Math.PI); c.stroke(); }
  },
  compliance(c, x, y, w) { // 규정집과 금고, 엄숙한 표어
    for (let i = 0; i < 16; i++) rr(c, x + 24 + i * 9, y + 9, 7, 26, 1, ['#22303f', '#22303f', '#6b2e35'][i % 3]);
    frame(c, x + 190, y + 8, 180, 26, '#f4ecd8'); txt(c, '출처 없는 문장은 나가지 않는다', x + 280, y + 25, '#5a2a24', '700 11px "Pretendard Variable"');
    rr(c, x + w - 80, y + 6, 34, 32, 3, '#4d545c'); c.strokeStyle = G; c.lineWidth = 2; c.beginPath(); c.arc(x + w - 63, y + 22, 7, 0, 7); c.stroke();
  },
  ta_desk(c, x, y, w) { for (let i = 0; i < 4; i++) { const X = x + 20 + i * 66; frame(c, X, y + 6, 58, 31, '#0f1410'); for (let k = 0; k < 8; k++) { const up = (i * 3 + k * 5) % 3; c.fillStyle = up ? '#3ba272' : '#d05555'; const v = 13 + ((i * 7 + k * 11) % 9); c.fillRect(X + 5 + k * 6.4, y + v, 3.6, 8); c.fillRect(X + 6.4 + k * 6.4, y + v - 3, 0.8, 14); } } },
  scout_desk(c, x, y, w) { frame(c, x + 20, y + 7, w - 80, 29, '#ead9ae'); c.setLineDash([4, 3]); c.strokeStyle = '#8a5a3a'; c.lineWidth = 1.5; c.beginPath(); c.moveTo(x + 34, y + 28); c.quadraticCurveTo(x + 80, y + 6, x + 120, y + 24); c.lineTo(x + w - 90, y + 16); c.stroke(); c.setLineDash([]); txt(c, '✕', x + w - 84, y + 21, '#a33c32', '700 14px sans-serif'); c.strokeStyle = G; c.lineWidth = 3; c.beginPath(); c.arc(x + w - 40, y + 18, 9, 0, 7); c.moveTo(x + w - 33, y + 25); c.lineTo(x + w - 25, y + 34); c.stroke(); },
  hr_desk(c, x, y, w) { c.strokeStyle = '#efe8da'; c.lineWidth = 1; c.beginPath(); c.moveTo(x + 16, y + 9); c.quadraticCurveTo(x + w / 2, y + 26, x + w - 16, y + 9); c.stroke(); for (let i = 0; i < 15; i++) { const t = (i + 0.5) / 15, X = x + 16 + t * (w - 32), Y = y + 9 + 4 * t * (1 - t) * 8.5; c.fillStyle = ['#e08fb0', '#f3b75b', '#7fa8d6', '#8fc7b0'][i % 4]; c.beginPath(); c.moveTo(X - 6, Y); c.lineTo(X + 6, Y); c.lineTo(X, Y + 11); c.fill(); } txt(c, '함께라서 AURUM', x + w / 2, y + 37, '#fff1cf', '700 10px "Pretendard Variable"'); },
  client_desk(c, x, y, w) { for (let i = 0; i < 4; i++) { const X = x + 40 + i * (w - 80) / 3; rr(c, X - 6, y + 22, 12, 13, 3, '#f4efe4'); [['#f0a8b8', -6, 14], ['#f7d58a', 0, 9], ['#e58fa0', 6, 14]].forEach(([f, a, b]) => { c.fillStyle = f; c.beginPath(); c.arc(X + a, y + b, 5, 0, 7); c.fill(); }); } },
  labs(c, x, y, w) { for (let i = 0; i < Math.floor((w - 40) / 7); i++) { const hh = 14 + (i * 13) % 12; rr(c, x + 20 + i * 7, y + 36 - hh, 5.6, hh, 1, ['#6b2e35', '#2c3a55', '#c9a24b', '#244a3c', '#d8cdb5'][(i * 5) % 5 ^ (i % 3)] || '#5a4636'); } },
  ops_desk(c, x, y, w) { for (let i = 0; i < 5; i++) { const X = x + 24 + i * 72; frame(c, X, y + 6, 64, 30, '#0c1310'); chart(c, X, y + 6, 64, 22, i + 3); c.fillStyle = i === 3 ? '#e9b85a' : '#5fd39a'; c.beginPath(); c.arc(X + 8, y + 31, 2.4, 0, 7); c.fill(); } },
  admin_desk(c, x, y, w) { for (let i = 0; i < 6; i++) { rr(c, x + 22 + i * 36, y + 10, 30, 25, 2, '#b98a58'); c.fillStyle = '#e8d3ae'; c.fillRect(x + 34 + i * 36, y + 10, 5, 25); } },
};
const RUG = { semi_desk: '#5d7f93', bigtech_desk: '#7c86b8', growth_desk: '#d99a6c', consumer_desk: '#c98f97', health_desk: '#7fb3a4', macro_desk: '#6f7ba6', oil_desk: '#5b5f68', sns_desk: '#a48cc4', reg_desk: '#9c6468', compliance: '#4a5364', ta_desk: '#6f9a80', scout_desk: '#d3b469', hr_desk: '#ecc4ae', labs: '#8a7256', client_desk: '#e3cba6', ops_desk: '#56636b', admin_desk: '#c2ad8c' };

function cafe(c, [x, y, w, h]) { // 둥근 테이블, 소파, 간식 바구니
  for (const [X, Y] of pantryTables([x, y, w, h])) { for (const k of [-29, 29]) { c.fillStyle = '#6e4a30'; c.beginPath(); c.arc(X + k, Y + 2, 7, 0, 7); c.fill(); c.fillStyle = '#a9764a'; c.beginPath(); c.arc(X + k, Y + 1, 5.4, 0, 7); c.fill(); } c.fillStyle = 'rgba(0,0,0,.12)'; c.beginPath(); c.ellipse(X + 2, Y + 5, 21, 13, 0, 0, 7); c.fill(); c.fillStyle = '#fffdf7'; c.beginPath(); c.ellipse(X, Y, 21, 13, 0, 0, 7); c.fill(); c.strokeStyle = G; c.lineWidth = 1; c.stroke(); rr(c, X - 7, Y - 7, 5, 6, 1, '#d98f6a'); rr(c, X + 4, Y - 4, 5, 6, 1, '#8fb3a4'); }
  rr(c, x + 52, y + 9, 30, 17, 4, '#b98a58'); ['#e58f6a', '#f3cf6b', '#a8c98a', '#e08fb0'].forEach((f, i) => { c.fillStyle = f; c.beginPath(); c.arc(x + 58 + i * 6, y + 10, 4, 0, 7); c.fill(); });
  for (let i = 0; i < 4; i++) rr(c, x + 92 + i * 11, y + 11, 8, 10, 2, i % 2 ? '#fffdf7' : G);
}
function meet(c, [x, y, w, h]) { // 화이트보드와 붙임쪽지
  frame(c, x + 34, y + 8, Math.min(190, w - 80), 26, '#fbfbf7'); for (let i = 0; i < 8; i++) rr(c, x + 42 + i * 20, y + 13 + (i % 2) * 5, 12, 10, 1, ['#f7e08a', '#f3b0a0', '#a8d3e8', '#bfe0a8'][i % 4]);
}
export { cafe };
export function decorate(c, r) {
  if (RUG[r.id]) rug(c, r, RUG[r.id]);
  if (r.type === 'meeting') meet(c, r.rect);
  if (D[r.id]) { c.save(); D[r.id](c, r.rect[0], r.rect[1] + 1, r.rect[2]); c.restore(); }
}

// 과 분위기 소품. 자리 배치를 가리지 않도록 방 모서리에만 둔다
const leaf = (c, x, y, len, ang, col) => { // 잎 하나: 끝이 뾰족한 잎몸과 잎맥
  c.save(); c.translate(x, y); c.rotate(ang);
  c.beginPath(); c.moveTo(0, 0); c.quadraticCurveTo(len * 0.45, -len * 0.32, len, 0); c.quadraticCurveTo(len * 0.45, len * 0.32, 0, 0); c.fillStyle = col; c.fill();
  c.strokeStyle = 'rgba(20,40,25,.35)'; c.lineWidth = .5; c.stroke();
  c.strokeStyle = 'rgba(230,245,220,.45)'; c.beginPath(); c.moveTo(1, 0); c.lineTo(len * 0.85, 0); c.stroke();
  c.restore();
};
export function pottedPlant(c, px, py, kind = 0) {
  const pot = ['#b5683f', '#f1ede4', '#2b2b2e'][kind % 3]; // 테라코타·흰 도자기·검은 화분
  c.fillStyle = 'rgba(0,0,0,.18)'; c.beginPath(); c.ellipse(px, py + 6, 9, 2.6, 0, 0, 7); c.fill();
  c.beginPath(); c.moveTo(px - 7, py - 5); c.lineTo(px + 7, py - 5); c.lineTo(px + 5.4, py + 6); c.lineTo(px - 5.4, py + 6); c.closePath(); c.fillStyle = pot; c.fill(); c.strokeStyle = 'rgba(0,0,0,.3)'; c.lineWidth = .6; c.stroke();
  c.fillStyle = 'rgba(255,255,255,.18)'; c.fillRect(px - 7.4, py - 6.4, 14.8, 2.2); c.fillStyle = '#4a3324'; c.beginPath(); c.ellipse(px, py - 5, 6.4, 1.6, 0, 0, 7); c.fill();
  if (kind % 3 === 0) { // 몬스테라
    c.strokeStyle = '#3f6b3a'; c.lineWidth = 1; for (const a of [-1.2, -0.5, 0.3, 1.0]) { c.beginPath(); c.moveTo(px, py - 5); c.lineTo(px + Math.sin(a) * 12, py - 5 - Math.cos(a) * 14); c.stroke(); }
    for (const [a, l, col] of [[-2.3, 13, '#2f6b3f'], [-1.6, 15, '#3f8a4e'], [-0.9, 14, '#2f6b3f'], [-0.2, 12, '#4f9a5b']]) leaf(c, px + Math.cos(a + 1.57) * 4, py - 15, l, a, col);
  } else if (kind % 3 === 1) { // 고무나무
    c.strokeStyle = '#5a3f2a'; c.lineWidth = 1.6; c.beginPath(); c.moveTo(px, py - 5); c.lineTo(px, py - 30); c.stroke();
    for (let i = 0; i < 6; i++) leaf(c, px, py - 12 - i * 3.4, 8 - i * 0.3, i % 2 ? -0.5 : -2.6, i % 2 ? '#2e5a3a' : '#3d7448');
  } else { // 산세베리아
    for (const [dx, hh, col] of [[-4, 20, '#3f7a4a'], [-1.5, 26, '#5a8f4e'], [1.5, 23, '#3f7a4a'], [4, 18, '#6a9f5a']]) {
      c.beginPath(); c.moveTo(px + dx - 1.6, py - 5); c.quadraticCurveTo(px + dx - 1.2, py - 5 - hh * 0.6, px + dx, py - 5 - hh); c.quadraticCurveTo(px + dx + 1.2, py - 5 - hh * 0.6, px + dx + 1.6, py - 5); c.closePath(); c.fillStyle = col; c.fill();
      c.strokeStyle = 'rgba(230,220,140,.6)'; c.lineWidth = .4; c.stroke();
    }
  }
}
export function bunny(c, x, y) { // 책상 위 토끼 인형: 긴 귀, 분홍 귓속, 리본
  c.fillStyle = '#fbfaf6'; c.strokeStyle = 'rgba(60,40,25,.55)'; c.lineWidth = .5;
  for (const k of [-1, 1]) { c.beginPath(); c.ellipse(x + k * 1.9, y - 5.6, 1.25, 3.6, k * .16, 0, 7); c.fill(); c.stroke(); c.fillStyle = '#f4b6c2'; c.beginPath(); c.ellipse(x + k * 1.9, y - 5.4, .5, 2.3, k * .16, 0, 7); c.fill(); c.fillStyle = '#fbfaf6'; }
  c.beginPath(); c.ellipse(x, y + 4.2, 3.3, 3.1, 0, 0, 7); c.fill(); c.stroke();
  c.beginPath(); c.arc(x, y, 3.5, 0, 7); c.fill(); c.stroke();
  c.fillStyle = '#2a1d14'; c.fillRect(x - 1.7, y - 1, .9, .9); c.fillRect(x + .8, y - 1, .9, .9);
  c.fillStyle = '#e88aa0'; c.beginPath(); c.arc(x, y + .9, .55, 0, 7); c.fill();
  c.fillStyle = '#7fb4e0'; c.beginPath(); c.moveTo(x - 1.8, y + 3); c.lineTo(x, y + 3.8); c.lineTo(x + 1.8, y + 3); c.lineTo(x + 1.8, y + 4.4); c.lineTo(x, y + 3.8); c.lineTo(x - 1.8, y + 4.4); c.closePath(); c.fill();
}
export function teddy(c, x, y, col) { // 책상 위 곰 인형: 귀, 주둥이, 몸통, 리본
  c.fillStyle = col; c.strokeStyle = 'rgba(60,40,25,.6)'; c.lineWidth = .5;
  c.beginPath(); c.ellipse(x, y + 4.2, 3.6, 3.2, 0, 0, 7); c.fill(); c.stroke();
  for (const k of [-1, 1]) { c.beginPath(); c.arc(x + k * 3.1, y - 3.3, 1.7, 0, 7); c.fill(); c.stroke(); }
  c.beginPath(); c.arc(x, y, 3.7, 0, 7); c.fill(); c.stroke();
  c.fillStyle = 'rgba(255,248,235,.85)'; c.beginPath(); c.ellipse(x, y + 1.1, 1.7, 1.3, 0, 0, 7); c.fill();
  c.fillStyle = '#2a1d14'; c.fillRect(x - 1.7, y - 1.1, .9, .9); c.fillRect(x + .8, y - 1.1, .9, .9); c.beginPath(); c.arc(x, y + .7, .5, 0, 7); c.fill();
  c.fillStyle = '#c9524a'; c.beginPath(); c.moveTo(x - 1.8, y + 3); c.lineTo(x, y + 3.8); c.lineTo(x + 1.8, y + 3); c.lineTo(x + 1.8, y + 4.4); c.lineTo(x, y + 3.8); c.lineTo(x - 1.8, y + 4.4); c.closePath(); c.fill();
}
const purifier = (c, px, py) => { rr(c, px - 7, py - 26, 14, 26, 4, '#f4f2ec'); c.strokeStyle = '#bdb7aa'; c.lineWidth = .8; c.stroke(); rr(c, px - 5, py - 23, 10, 3, 1.5, '#e2ded4'); for (let i = 0; i < 4; i++) { c.fillStyle = '#cfcabd'; c.fillRect(px - 4.5, py - 17 + i * 3.4, 9, 1.1); } c.fillStyle = '#5fb8e8'; c.beginPath(); c.arc(px, py - 3.5, 1.5, 0, 7); c.fill(); };
const water = (c, px, py) => { rr(c, px - 6, py - 14, 12, 14, 2, '#e9e6de'); rr(c, px - 5, py - 27, 10, 13, 4, 'rgba(140,200,240,.85)'); c.fillStyle = '#d05555'; c.fillRect(px - 3, py - 9, 2, 2); c.fillStyle = '#5f9fd0'; c.fillRect(px + 1, py - 9, 2, 2); };
const aircon = (c, px, py) => { // 스탠드형 에어컨
  rr(c, px - 8, py - 38, 16, 38, 3, '#f7f6f2'); c.strokeStyle = '#c4beb2'; c.lineWidth = .8; c.stroke();
  c.fillStyle = '#dcd8ce'; for (let i = 0; i < 5; i++) c.fillRect(px - 6, py - 35 + i * 2.4, 12, 1.1);
  rr(c, px - 4, py - 20, 8, 4, 1, '#1d2a33'); c.fillStyle = '#7fd4ff'; c.fillRect(px - 2.5, py - 18.8, 5, 1.4);
};
const cabinet = (c, px, py, n = 3) => { // 서류 캐비닛
  rr(c, px - 10, py - 7 * n - 2, 20, 7 * n + 2, 1.5, '#8b929a'); c.strokeStyle = '#5d636a'; c.lineWidth = .7; c.stroke();
  for (let i = 0; i < n; i++) { const yy = py - 7 * n + i * 7; c.strokeStyle = '#6d737a'; c.strokeRect(px - 8.5, yy, 17, 6); c.fillStyle = '#dcdfe2'; c.fillRect(px - 3, yy + 2.4, 6, 1.2); c.fillStyle = '#f4efe4'; c.fillRect(px - 7.5, yy + 1, 3, 2); }
};
const coatRack = (c, px, py) => { // 옷걸이: 기둥, 갈고리, 코트와 우산
  c.strokeStyle = '#4a3324'; c.lineWidth = 1.6; c.beginPath(); c.moveTo(px, py); c.lineTo(px, py - 40); c.moveTo(px - 6, py); c.lineTo(px + 6, py); c.stroke();
  c.lineWidth = 1; c.beginPath(); c.moveTo(px, py - 38); c.lineTo(px - 5, py - 41); c.moveTo(px, py - 38); c.lineTo(px + 5, py - 41); c.stroke();
  c.fillStyle = '#2f3b55'; c.beginPath(); c.moveTo(px - 5, py - 39); c.lineTo(px - 9, py - 20); c.lineTo(px - 1, py - 20); c.closePath(); c.fill();
  c.fillStyle = '#b8895a'; c.beginPath(); c.moveTo(px + 5, py - 39); c.lineTo(px + 2, py - 24); c.lineTo(px + 9, py - 24); c.closePath(); c.fill();
  c.strokeStyle = '#7a2a2f'; c.lineWidth = 1.2; c.beginPath(); c.moveTo(px + 3, py - 18); c.lineTo(px + 4, py - 3); c.stroke();
};
export function props(c, r) {
  const [x, y, w, h] = r.rect;
  if (!['team', 'office', 'meeting', 'board', 'lounge', 'canteen'].includes(r.type)) return;
  const k = r.id.length;
  if (r.type === 'team' && w >= 240) {
    pottedPlant(c, x + 16, y + h - 10, k); purifier(c, x + w - 40, y + h - 8); aircon(c, x + 16, y + 84);
    if (w >= 380) { coatRack(c, x + w - 16, y + 88); cabinet(c, x + 44, y + h - 6); }
    if (w >= 500) { water(c, x + 70, y + h - 8); cabinet(c, x + w - 64, y + h - 6, 2); }
  }
  if (r.type === 'office') { purifier(c, x + w - 40, y + h - 8); coatRack(c, x + 16, y + 88); cabinet(c, x + w - 18, y + 58, 2); }
  if (r.type === 'meeting' || r.type === 'board') { pottedPlant(c, x + 16, y + h - 10, k + 1); aircon(c, x + w - 16, y + h - 6); }
  if (r.type === 'canteen' || r.type === 'lounge') { pottedPlant(c, x + w - 18, y + 46, k + 2); purifier(c, x + 22, y + 40); }
}

// 현수막: 과마다 하나씩, 방 안 벽에 건다
const SLOGAN = { semi_desk: '공급망 끝까지 본다', bigtech_desk: '결론 먼저, 근거는 표로', growth_desk: '반증부터 찾는다', consumer_desk: '숫자 뒤의 소비자를 본다',
  health_desk: '임상 일정이 우리의 달력', macro_desk: '수정치까지 확인한다', oil_desk: '재고와 지정학을 함께 본다', alt_desk: '값이 아니라 돈의 방향을 본다', industry_desk: '숫자보다 먼저 움직이는 것을 본다', sector_desk: '종목의 몫과 섹터의 몫을 가른다', sns_desk: '말한 것보다 뺀 것을 본다',
  reg_desk: '원문부터 확인한다', compliance: '출처 없는 문장은 나가지 않는다', labs: '가정을 의심한다', labs_b: '다른 관점이 판단을 지킨다',
  hr_desk: '함께라서 AURUM', client_desk: '고객의 말을 끝까지 듣는다', quant_room: '표본이 먼저다', situation_room: '세계는 늘 열려 있다',
  canteen: '오늘도 든든하게', brief_desk: '분야 밖도 따라잡는다', ta_desk: '거래량이 먼저 말한다', scout_desk: '다음 후보는 근거로 고른다' };
export function banner(c, r, fl) {
  const t = SLOGAN[r.id] || (r.id.endsWith('_desk') && fl.branch ? `AURUM ${fl.branch.city}` : null);
  if (!t || r.rect[2] < 240) return;
  c.font = '700 9.4px "Pretendard Variable"';
  const w = c.measureText(t).width + 22, x = r.rect[0] + (r.rect[2] - w) * (fl.branch ? .72 : .5) + 20, y = r.rect[1] + r.rect[3] - 19; // 방 안 아래쪽에 건다. 위쪽 벽에는 시계와 화면, 액자가 있다
  c.fillStyle = 'rgba(0,0,0,.18)'; c.fillRect(x + 2, y + 2, w, 13);
  c.fillStyle = r.id.includes('lab') ? '#244a3c' : '#6b1f2a'; c.beginPath(); c.moveTo(x, y); c.lineTo(x + w, y); c.lineTo(x + w - 5, y + 6.5); c.lineTo(x + w, y + 13); c.lineTo(x, y + 13); c.lineTo(x + 5, y + 6.5); c.closePath(); c.fill();
  c.strokeStyle = '#c9a24b'; c.lineWidth = .8; c.stroke();
  c.fillStyle = '#f3dc9c'; c.textAlign = 'center'; c.fillText(t, x + w / 2, y + 9.7);
  return [x, y, w, 13];
}
