// 해외 지사 공간 디자인: 나라와 도시의 특색을 바닥재, 복도 러너, 벽 무늬, 액자 속 랜드마크로 살린다
const frame = (c, x, y, w, h, bg) => { c.fillStyle = '#3a2c1e'; c.fillRect(x - 2, y - 2, w + 4, h + 4); c.fillStyle = bg; c.fillRect(x, y, w, h); };
const poly = (c, col, pts) => { c.fillStyle = col; c.beginPath(); c.moveTo(...pts[0]); for (const p of pts.slice(1)) c.lineTo(...p); c.closePath(); c.fill(); };
const dome = (c, col, x, y, r) => { c.fillStyle = col; c.beginPath(); c.moveTo(x - r, y); c.quadraticCurveTo(x - r, y - r * 1.3, x, y - r * 2); c.quadraticCurveTo(x + r, y - r * 1.3, x + r, y); c.closePath(); c.fill(); };
const skyline = (c, x, y, w, h, col, seed) => { c.fillStyle = col; for (let i = 0, xx = x; xx < x + w - 4; i++) { const bw = 6 + (seed * (i + 3)) % 7, bh = 8 + (seed * (i + 7) * 13) % (h - 10); c.fillRect(xx, y + h - bh, bw, bh); xx += bw + 1; } };

// 액자 속 랜드마크. (x, y)는 액자 왼쪽 위, 크기는 130×34
const ART = {
  LON(c, x, y) { frame(c, x, y, 130, 34, '#c9d6df'); skyline(c, x, y, 130, 34, '#7b8794', 5); c.fillStyle = '#5b4a36'; c.fillRect(x + 30, y + 4, 9, 30); poly(c, '#5b4a36', [[x + 29, y + 4], [x + 34.5, y - 1], [x + 40, y + 4]]); c.fillStyle = '#f4e9c8'; c.beginPath(); c.arc(x + 34.5, y + 10, 3, 0, 7); c.fill();
    c.fillStyle = '#c8202a'; c.fillRect(x + 96, y + 12, 10, 22); c.fillStyle = '#e9eef2'; for (let k = 0; k < 3; k++) c.fillRect(x + 98, y + 15 + k * 5, 6, 3); },
  PAR(c, x, y) { frame(c, x, y, 130, 34, '#e9dccb'); c.strokeStyle = '#4a4a52'; c.lineWidth = 1.4; c.beginPath(); c.moveTo(x + 50, y + 34); c.quadraticCurveTo(x + 62, y + 18, x + 65, y + 2); c.quadraticCurveTo(x + 68, y + 18, x + 80, y + 34); c.moveTo(x + 57, y + 22); c.lineTo(x + 73, y + 22); c.stroke();
    c.fillStyle = '#b9a58a'; c.fillRect(x + 6, y + 22, 34, 12); c.fillRect(x + 92, y + 20, 32, 14); c.fillStyle = '#5a6b80'; c.fillRect(x + 6, y + 19, 34, 3); c.fillRect(x + 92, y + 17, 32, 3); },
  NYC(c, x, y) { frame(c, x, y, 130, 34, '#f0c98f'); skyline(c, x, y, 130, 34, '#2f3a48', 3); c.fillStyle = '#2f3a48'; c.fillRect(x + 60, y + 6, 8, 28); poly(c, '#2f3a48', [[x + 60, y + 6], [x + 64, y - 1], [x + 68, y + 6]]); },
  FRA(c, x, y) { frame(c, x, y, 130, 34, '#dbe4ec'); for (let i = 0; i < 4; i++) { const X = x + 8 + i * 22; c.fillStyle = '#f3ead8'; c.fillRect(X, y + 14, 18, 20); poly(c, '#8a3b2a', [[X - 2, y + 14], [X + 9, y + 4], [X + 20, y + 14]]); c.strokeStyle = '#4a3324'; c.lineWidth = 1; c.strokeRect(X, y + 14, 18, 20); c.beginPath(); c.moveTo(X, y + 14); c.lineTo(X + 18, y + 34); c.moveTo(X + 18, y + 14); c.lineTo(X, y + 34); c.stroke(); }
    skyline(c, x + 96, y, 34, 34, '#5d6f80', 4); },
  SIN(c, x, y) { frame(c, x, y, 130, 34, '#f2b88a'); c.fillStyle = '#4b5a6a'; for (const X of [44, 62, 80]) c.fillRect(x + X, y + 8, 7, 26); c.fillRect(x + 40, y + 5, 52, 4); c.fillStyle = '#2f7a5a';
    for (const X of [14, 112]) { c.fillRect(x + X, y + 16, 2, 18); for (const a of [-1, -.4, .4, 1]) { c.beginPath(); c.ellipse(x + X + 1 + a * 5, y + 15 + Math.abs(a) * 2, 6, 2, a * .5, 0, 7); c.fill(); } } },
  HCM(c, x, y) { frame(c, x, y, 130, 34, '#f6e4c2'); for (let i = 0; i < 6; i++) { const X = x + 12 + i * 21, col = ['#d7322b', '#f2b322'][i % 2]; c.strokeStyle = '#5a3a20'; c.lineWidth = .6; c.beginPath(); c.moveTo(X, y); c.lineTo(X, y + 8); c.stroke();
    c.fillStyle = col; c.beginPath(); c.ellipse(X, y + 15, 7, 8, 0, 0, 7); c.fill(); c.fillStyle = '#5a3a20'; c.fillRect(X - 3, y + 6, 6, 2); c.fillRect(X - 3, y + 22, 6, 2); } },
  SHA(c, x, y) { frame(c, x, y, 130, 34, '#f1cfa8'); skyline(c, x, y, 130, 34, '#6b4e7a', 7); c.fillStyle = '#c23a5a'; c.beginPath(); c.arc(x + 66, y + 22, 4, 0, 7); c.fill(); c.beginPath(); c.arc(x + 66, y + 10, 3, 0, 7); c.fill(); c.fillStyle = '#6b4e7a'; c.fillRect(x + 65, y, 2, 34); },
  TYO(c, x, y) { frame(c, x, y, 130, 34, '#f4efe2'); poly(c, '#3f5f86', [[x + 30, y + 34], [x + 65, y + 6], [x + 100, y + 34]]); poly(c, '#ffffff', [[x + 56, y + 13], [x + 65, y + 6], [x + 74, y + 13], [x + 68, y + 15], [x + 62, y + 12]]); c.fillStyle = '#c8302a'; c.beginPath(); c.arc(x + 108, y + 9, 5, 0, 7); c.fill(); },
  HKG(c, x, y) { frame(c, x, y, 130, 34, '#1b2238'); skyline(c, x, y + 4, 130, 30, '#33405e', 9); c.font = '700 8px "Pretendard Variable"'; c.textAlign = 'center'; for (const [X, Y, col, t] of [[24, 12, '#ff4f7a', '茶餐廳'], [100, 10, '#4fe3ff', '金融'], [62, 20, '#ffd24f', '香港']]) { c.fillStyle = col; c.fillText(t, x + X, y + Y); } },
  MUM(c, x, y) { frame(c, x, y, 130, 34, '#f3d9a8'); c.fillStyle = '#c99a62'; c.fillRect(x + 40, y + 10, 50, 24); c.fillStyle = '#f3d9a8'; c.beginPath(); c.moveTo(x + 56, y + 34); c.lineTo(x + 56, y + 22); c.quadraticCurveTo(x + 65, y + 10, x + 74, y + 22); c.lineTo(x + 74, y + 34); c.fill();
    for (const X of [42, 84]) dome(c, '#b8854f', x + X + 2, y + 10, 4); c.fillStyle = '#b8854f'; c.fillRect(x + 40, y + 8, 50, 3); },
  DXB(c, x, y) { frame(c, x, y, 130, 34, '#f5d9a6'); skyline(c, x + 76, y, 54, 34, '#8a7a6a', 6); poly(c, '#6f7f8f', [[x + 58, y + 34], [x + 62, y + 10], [x + 64, y - 1], [x + 66, y + 10], [x + 70, y + 34]]); c.fillStyle = '#d9b57a'; c.beginPath(); c.ellipse(x + 24, y + 34, 26, 8, 0, Math.PI, 0); c.fill(); },
  MOW(c, x, y) { frame(c, x, y, 130, 34, '#dfe6ee'); c.fillStyle = '#a83a2e'; c.fillRect(x + 36, y + 20, 58, 14); for (const [X, r, col] of [[46, 6, '#2f7a5a'], [65, 8, '#c9a24b'], [84, 6, '#2f5aa8']]) { c.fillStyle = '#a83a2e'; c.fillRect(x + X - 3, y + 12, 6, 9); dome(c, col, x + X, y + 13, r * .7); }
    c.fillStyle = '#7a2a22'; c.fillRect(x + 8, y + 24, 24, 10); c.fillRect(x + 98, y + 24, 24, 10); },
  SFO(c, x, y) { frame(c, x, y, 130, 34, '#f6c79a'); c.fillStyle = '#5b7f9e'; c.fillRect(x, y + 28, 130, 6); c.fillStyle = '#c0432f'; for (const X of [34, 96]) c.fillRect(x + X, y + 4, 4, 26); c.fillRect(x, y + 22, 130, 2);
    c.strokeStyle = '#c0432f'; c.lineWidth = 1; c.beginPath(); c.moveTo(x, y + 18); c.quadraticCurveTo(x + 17, y + 22, x + 36, y + 5); c.quadraticCurveTo(x + 67, y + 24, x + 98, y + 5); c.quadraticCurveTo(x + 115, y + 22, x + 130, y + 18); c.stroke(); },
};

// 지사별 팔레트: 바닥(리서치 오피스·지사장실·회의실), 복도 러너, 벽 무늬
export const THEME = {
  LON: { team: ['#7d5135', '#704830'], office: ['#5a3a28', '#503323'], runner: '#1d3557', motif: 'tartan', note: '짙은 오크 바닥, 체크무늬 러너' },
  PAR: { team: ['#cdb08a', '#bf9f78'], office: ['#b99a74', '#ab8c66'], runner: '#2d4a7a', motif: 'herring', note: '헤링본 마루, 몰딩' },
  NYC: { team: ['#9c9a95', '#908e89'], office: ['#7a5a44', '#6e503c'], runner: '#2a2a2e', motif: 'brick', note: '로프트 콘크리트, 노출 벽돌' },
  FRA: { team: ['#b9a58a', '#ab977c'], office: ['#8a6a4a', '#7e6042'], runner: '#3b4a56', motif: 'grid', note: '밝은 원목, 정돈된 격자' },
  SIN: { team: ['#d2bf9a', '#c4b18c'], office: ['#a88a62', '#9b7e58'], runner: '#2f7a5a', motif: 'leaf', note: '열대 원목, 초록 러너' },
  HCM: { team: ['#a8733f', '#9a6838'], office: ['#7a4a2a', '#6e4226'], runner: '#b5302a', motif: 'tile', note: '자단목 바닥, 시멘트 타일' },
  SHA: { team: ['#9b6a4a', '#8f6043'], office: ['#7a2e26', '#6e2822'], runner: '#9e2a2a', motif: 'lattice', note: '붉은 칠기, 창살 무늬' },
  TYO: { team: ['#c9c08a', '#bdb37d'], office: ['#a89c6c', '#9c905f'], runner: '#3f5f86', motif: 'shoji', note: '다다미 빛 바닥, 미닫이 창살' },
  HKG: { team: ['#7c6a5a', '#705f50'], office: ['#4a3a30', '#42332a'], runner: '#c2185b', motif: 'neon', note: '짙은 바닥, 네온 띠' },
  MUM: { team: ['#c58b4f', '#b77f46'], office: ['#9a5a30', '#8e522c'], runner: '#d97a1f', motif: 'jali', note: '사암 빛 바닥, 잘리 무늬' },
  DXB: { team: ['#e3cfa6', '#d6c196'], office: ['#c9ae7c', '#bba06f'], runner: '#1f5f5a', motif: 'mashrabiya', note: '모래빛 대리석, 마슈라비야' },
  MOW: { team: ['#9b6b4a', '#8e6143'], office: ['#6e3a2a', '#633425'], runner: '#8f1f2a', motif: 'ornament', note: '파케이 마루, 붉은 러너' },
  SFO: { team: ['#c9b48e', '#bba680'], office: ['#a08a68', '#937e5e'], runner: '#4a5a6a', motif: 'circuit', note: '밝은 원목, 화이트보드 벽' },
};

// 벽 위쪽 띠 무늬 (x, y, 폭)
function motif(c, kind, x, y, w) {
  c.save(); c.globalAlpha = .55;
  for (let X = x + 6; X < x + w - 6; X += 12) {
    const i = (X - x) / 12 | 0;
    if (kind === 'tartan') { c.fillStyle = i % 2 ? '#1d3557' : '#8a1c2b'; c.fillRect(X, y, 12, 3); }
    else if (kind === 'lattice' || kind === 'shoji') { c.strokeStyle = kind === 'shoji' ? '#6b5a3a' : '#8a2a22'; c.lineWidth = .8; c.strokeRect(X, y, 10, 5); if (kind === 'lattice') { c.beginPath(); c.moveTo(X, y); c.lineTo(X + 10, y + 5); c.stroke(); } }
    else if (kind === 'jali' || kind === 'mashrabiya') { c.strokeStyle = kind === 'jali' ? '#a8642a' : '#1f5f5a'; c.lineWidth = .8; c.beginPath(); c.moveTo(X + 5, y); c.lineTo(X + 10, y + 3); c.lineTo(X + 5, y + 6); c.lineTo(X, y + 3); c.closePath(); c.stroke(); }
    else if (kind === 'neon') { c.fillStyle = ['#ff4f7a', '#4fe3ff', '#ffd24f'][i % 3]; c.fillRect(X, y + 1, 9, 2); }
    else if (kind === 'brick') { c.fillStyle = i % 2 ? '#9a4a3a' : '#8a3f32'; c.fillRect(X, y, 11, 3); c.fillRect(X + 5, y + 4, 11, 3); }
    else if (kind === 'circuit') { c.strokeStyle = '#4a7a9a'; c.lineWidth = .8; c.beginPath(); c.moveTo(X, y + 3); c.lineTo(X + 6, y + 3); c.lineTo(X + 6, y); c.stroke(); c.fillStyle = '#4a7a9a'; c.fillRect(X + 8, y + 2, 2, 2); }
    else if (kind === 'ornament') { c.fillStyle = '#c9a24b'; c.beginPath(); c.arc(X + 5, y + 3, 1.8, 0, 7); c.fill(); }
    else if (kind === 'leaf') { c.fillStyle = '#2f7a5a'; c.beginPath(); c.ellipse(X + 5, y + 3, 5, 2, i % 2 ? .4 : -.4, 0, 7); c.fill(); }
    else { c.fillStyle = '#7a6a5a'; c.fillRect(X, y + 2, 10, 1.5); }
  }
  c.restore();
}

// 지사 층 위에 덧그린다: 리서치 오피스와 회의실 벽에 무늬, 오피스 벽에 랜드마크 액자
export function localize(c, fl) {
  const T = THEME[fl.id]; if (!T) return;
  for (const r of fl.rooms) {
    const [x, y, w] = r.rect;
    if (['team', 'meeting', 'office'].includes(r.type)) motif(c, T.motif, x, y + 4, w);
    if (r.type === 'team' && ART[fl.id]) ART[fl.id](c, x + w - 150, y + 12);
  }
}
