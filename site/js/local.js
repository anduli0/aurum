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
  // 마리나 베이의 세 동짜리 호텔: 아래로 벌어지는 건물 셋 위에 배 모양 옥상 정원이 얹히고, 뱃머리는 왼쪽 밖으로 길게 나온다
  SIN(c, x, y) { frame(c, x, y, 130, 40, '#f2b88a'); c.save(); c.beginPath(); c.rect(x, y, 130, 40); c.clip();
    c.fillStyle = '#f7cfa4'; c.beginPath(); c.arc(x + 108, y + 15, 6, 0, 7); c.fill(); c.fillStyle = '#7fb0c4'; c.fillRect(x, y + 33, 130, 7); c.fillStyle = 'rgba(255,255,255,.5)'; for (const X of [8, 30, 66, 96, 116]) c.fillRect(x + X, y + 36, 9, .9);
    for (const X of [38, 59, 80]) { // 한 동은 앞뒤 두 장이 위에서 만나고 아래에서 벌어진다
      c.fillStyle = '#eef3f5'; c.beginPath(); c.moveTo(x + X + 2, y + 13); c.lineTo(x + X + 12, y + 13); c.quadraticCurveTo(x + X + 12.5, y + 25, x + X + 16, y + 34); c.lineTo(x + X - 1, y + 34); c.quadraticCurveTo(x + X + 2, y + 24, x + X + 2, y + 13); c.fill();
      c.fillStyle = '#5d7f93'; for (let k = 0; k < 7; k++) c.fillRect(x + X + 2.6 - k * .25, y + 15 + k * 2.7, 9 + k * .55, 1.2); c.strokeStyle = '#9fb4bf'; c.lineWidth = .6; c.beginPath(); c.moveTo(x + X + 7, y + 13); c.quadraticCurveTo(x + X + 7.4, y + 25, x + X + 8.5, y + 34); c.stroke(); }
    c.fillStyle = '#34495a'; c.beginPath(); c.moveTo(x + 20, y + 8.2); c.quadraticCurveTo(x + 62, y + 10.4, x + 101, y + 8.4); c.quadraticCurveTo(x + 100, y + 13.6, x + 92, y + 13.8); c.lineTo(x + 40, y + 13.8); c.quadraticCurveTo(x + 27, y + 13, x + 20, y + 8.2); c.fill(); // 배
    c.fillStyle = '#f4f7f8'; c.beginPath(); c.moveTo(x + 20, y + 8.2); c.quadraticCurveTo(x + 62, y + 10.4, x + 101, y + 8.4); c.lineTo(x + 100.6, y + 9.8); c.quadraticCurveTo(x + 62, y + 11.8, x + 22.5, y + 9.7); c.fill(); // 난간
    for (const X of [36, 43, 50, 64, 71, 85, 92]) { c.fillStyle = '#7a5a3c'; c.fillRect(x + X, y + 5.6, .8, 3.6); c.fillStyle = '#2f7a5a'; c.beginPath(); c.ellipse(x + X + .4, y + 5.2, 2.6, 1.7, 0, 0, 7); c.fill(); } // 옥상의 나무
    c.restore(); },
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

// 지사별 인테리어 전체: 방마다 바닥, 벽, 책상·회의 탁자 목재, 라운지 소파·러그, 복도 러너, 벽 무늬, 기후와 전통에 맞춘 소품
const W2 = (a, b) => [a, b];
export const THEME = {
  LON: { wall: '#3b4a3f', desk: '#5a3a28', table: ['#4a2e1e', '#5e3b27'], sofa: ['#6e2228', '#86303a'], rug: '#8a1c2b',
    team: W2('#7d5135', '#704830'), office: W2('#5a3a28', '#503323'), meeting: W2('#3b4a3f', '#35423a'), lounge: W2('#5a3a28', '#503323'), pantry: W2('#f1efe8', '#2a2a2a'), wc: W2('#e9ece9', '#cfd6d2'),
    runner: '#1d3557', motif: 'tartan', props: ['fireplace', 'umbrella', 'radiator'] },
  PAR: { wall: '#efe6d6', desk: '#e8dfcf', table: ['#cbb89a', '#ddd0b8'], sofa: ['#3f5a86', '#5470a0'], rug: '#c9b48a',
    team: W2('#cdb08a', '#bf9f78'), office: W2('#b99a74', '#ab8c66'), meeting: W2('#cdb08a', '#bf9f78'), lounge: W2('#e9dccb', '#dccdb8'), pantry: W2('#f4f1ea', '#d7cdbb'), wc: W2('#f1ede6', '#ddd6ca'),
    runner: '#2d4a7a', motif: 'herring', props: ['chandelier', 'espresso', 'mirror'] },
  NYC: { wall: '#8a3f32', desk: '#2f2f33', table: ['#2a2a2e', '#3a3a40'], sofa: ['#5a4636', '#6e5644'], rug: '#3a3a40',
    team: W2('#9c9a95', '#908e89'), office: W2('#7a5a44', '#6e503c'), meeting: W2('#9c9a95', '#908e89'), lounge: W2('#7a5a44', '#6e503c'), pantry: W2('#ecece9', '#d5d5d1'), wc: W2('#e6e6e3', '#cfcfcb'),
    runner: '#2a2a2e', motif: 'brick', props: ['radiator', 'neon', 'bike'] },
  FRA: { wall: '#e8ebee', desk: '#d8d3c8', table: ['#bfb9ad', '#d2ccc0'], sofa: ['#3b4a56', '#4f6070'], rug: '#6b7a86',
    team: W2('#c9c4b9', '#bdb8ad'), office: W2('#b9a58a', '#ab977c'), meeting: W2('#c9c4b9', '#bdb8ad'), lounge: W2('#b9a58a', '#ab977c'), pantry: W2('#eef0f2', '#d9dde1'), wc: W2('#eef0f2', '#d9dde1'),
    runner: '#3b4a56', motif: 'grid', props: ['bike', 'radiator', 'shelf'] },
  SIN: { wall: '#e4ede1', desk: '#a8834f', table: ['#8f6a3c', '#a47c4a'], sofa: ['#2f7a5a', '#3f9270'], rug: '#d9c39a',
    team: W2('#d2bf9a', '#c4b18c'), office: W2('#a88a62', '#9b7e58'), meeting: W2('#d2bf9a', '#c4b18c'), lounge: W2('#c8b28c', '#bba57f'), pantry: W2('#f2f2ee', '#dfe7da'), wc: W2('#eef3ec', '#d6e2d3'),
    runner: '#2f7a5a', motif: 'leaf', props: ['fan', 'palm', 'orchid'] },
  HCM: { wall: '#f3e2c4', desk: '#6e3f22', table: ['#5a3018', '#70401f'], sofa: ['#a82a24', '#c03a30'], rug: '#c9a24b',
    team: W2('#a8733f', '#9a6838'), office: W2('#7a4a2a', '#6e4226'), meeting: W2('#d9cbb0', '#b98a5a'), lounge: W2('#a8733f', '#9a6838'), pantry: W2('#e8d9bc', '#c9b48e'), wc: W2('#ece3d0', '#d3c6ac'),
    runner: '#b5302a', motif: 'tile', props: ['lantern', 'fan', 'palm'] },
  SHA: { wall: '#e9d7b8', desk: '#3a1f18', table: ['#2e1712', '#4a241b'], sofa: ['#8e2420', '#a8302a'], rug: '#c9a24b',
    team: W2('#9b6a4a', '#8f6043'), office: W2('#7a2e26', '#6e2822'), meeting: W2('#6e2822', '#632420'), lounge: W2('#9b6a4a', '#8f6043'), pantry: W2('#efe2cf', '#d9c7ad'), wc: W2('#efe6d6', '#d9cdb8'),
    runner: '#9e2a2a', motif: 'lattice', props: ['lantern', 'teaset', 'screen'] },
  TYO: { wall: '#f4efe2', desk: '#c9b48e', table: ['#b39b70', '#c7b088'], sofa: ['#5f6b5a', '#76836f'], rug: '#c9c08a',
    team: W2('#d8d0b8', '#ccc4ab'), office: W2('#c9c08a', '#bdb37d'), meeting: W2('#c9c08a', '#bdb37d'), lounge: W2('#d8d0b8', '#ccc4ab'), pantry: W2('#eeeae0', '#d8d2c4'), wc: W2('#eeeae0', '#d8d2c4'),
    runner: '#3f5f86', motif: 'shoji', props: ['bonsai', 'ikebana', 'umbrella'] },
  HKG: { wall: '#2a2e3a', desk: '#3a3a40', table: ['#2a2a30', '#3a3a42'], sofa: ['#4a5a7a', '#5e7094'], rug: '#2a2a2e',
    team: W2('#7c6a5a', '#705f50'), office: W2('#4a3a30', '#42332a'), meeting: W2('#2a2f3a', '#262b35'), lounge: W2('#4a3a30', '#42332a'), pantry: W2('#e9e6e0', '#cfcac0'), wc: W2('#e3e1dc', '#cbc7bf'),
    runner: '#c2185b', motif: 'neon', props: ['neon', 'teaset', 'lantern'] },
  MUM: { wall: '#f3d9a8', desk: '#8a5a30', table: ['#74481f', '#8a5a30'], sofa: ['#d06a18', '#e2832e'], rug: '#a8322a',
    team: W2('#c58b4f', '#b77f46'), office: W2('#9a5a30', '#8e522c'), meeting: W2('#c58b4f', '#b77f46'), lounge: W2('#d9a066', '#cc935a'), pantry: W2('#f1e6d0', '#d9c39a'), wc: W2('#f0e7d6', '#dccfb5'),
    runner: '#d97a1f', motif: 'jali', props: ['fan', 'diya', 'palm'] },
  DXB: { wall: '#f5ead6', desk: '#e9e2d3', table: ['#d9cdb5', '#ece4d2'], sofa: ['#1f5f5a', '#2f7a73'], rug: '#8a2a2a',
    team: W2('#e3cfa6', '#d6c196'), office: W2('#c9ae7c', '#bba06f'), meeting: W2('#ece6da', '#ddd5c6'), lounge: W2('#e3cfa6', '#d6c196'), pantry: W2('#f4efe6', '#e0d6c4'), wc: W2('#f4efe6', '#e0d6c4'),
    runner: '#1f5f5a', motif: 'mashrabiya', props: ['persian', 'dallah', 'palm'] },
  MOW: { wall: '#efe5d2', desk: '#4a2a1e', table: ['#3a2016', '#52301f'], sofa: ['#7e1a24', '#962634'], rug: '#8f1f2a',
    team: W2('#9b6b4a', '#8e6143'), office: W2('#6e3a2a', '#633425'), meeting: W2('#9b6b4a', '#8e6143'), lounge: W2('#6e3a2a', '#633425'), pantry: W2('#c79a6b', '#7c5233'), wc: W2('#ece7de', '#d6cdbd'),
    runner: '#8f1f2a', motif: 'ornament', props: ['samovar', 'radiator', 'fireplace'] },
  SFO: { wall: '#f6f6f4', desk: '#e3ddd0', table: ['#cfc6b4', '#e0d8c8'], sofa: ['#4a5a6a', '#5e7084'], rug: '#6a8a7a',
    team: W2('#c9b48e', '#bba680'), office: W2('#a08a68', '#937e5e'), meeting: W2('#c9b48e', '#bba680'), lounge: W2('#d8cfbf', '#ccc2b0'), pantry: W2('#f4f4f1', '#e1e3e0'), wc: W2('#f1f2f0', '#dcdfdc'),
    runner: '#4a5a6a', motif: 'circuit', props: ['beanbag', 'bike', 'whiteboard'] },
};

const PANTRY = { LON: 'teaset', PAR: 'espresso', NYC: 'espresso', FRA: 'espresso', SIN: 'teaset', HCM: 'teaset', SHA: 'teaset', TYO: 'teaset', HKG: 'teaset', MUM: 'teaset', DXB: 'dallah', MOW: 'samovar', SFO: 'espresso' };

// 지사 탕비실: 바닥색, 타일 벽, 조리대, 앉는 자리가 모두 다르다
// [바닥, 무늬, 타일 벽, 조리대, 상판, 냉장고, 조리대 배치, 앉는 자리]
export const PANTRYLOOK = {
  LON: ['#f1efe8', '#2a2a2a', '#1f4a3a', '#24483c', '#e8dcc2', '#8a1c2b', 'wall', 'booth'], PAR: ['#e6d6c2', '#b4553a', '#e9eef4', '#eef0ee', '#cfd3d6', '#e9e4da', 'split', 'bistro'],
  NYC: ['#d9dadb', '#8b8f94', '#2b2d31', '#1f2023', '#b98a58', '#c4c8cc', 'island', 'bar'], FRA: ['#e6eaee', '#b7c0c8', '#f4f6f8', '#e3d3b4', '#fbfbfa', '#ffffff', 'wall', 'high'],
  SIN: ['#d8efe8', '#3f9c8c', '#f3d9e0', '#2f7a6a', '#f7f4ec', '#f4c9a8', 'corner', 'kopi'], HCM: ['#e9cf9c', '#a9542f', '#f2c14e', '#7a4526', '#d9a066', '#3f8fa0', 'cart', 'plastic'],
  SHA: ['#e3e8ea', '#8fa3ad', '#dfe9ea', '#6a2f24', '#c98f6a', '#d0d4d6', 'corner', 'square'], TYO: ['#eef1f1', '#7d9db0', '#fbfaf5', '#d9bd8c', '#f0dfba', '#dfe6e6', 'split', 'low'],
  HKG: ['#e9e6e0', '#6f8f80', '#7fc0a8', '#b9bec2', '#e4e7e9', '#a8d5c4', 'wall', 'susan'], MUM: ['#f3dcc0', '#2f6f8f', '#e4762f', '#8a3b1e', '#e9e2d3', '#c23b4a', 'island', 'bench'],
  DXB: ['#f6f1e6', '#cbb48a', '#d8c39a', '#f3ead8', '#c9a24b', '#efe6d2', 'corner', 'majlis'], MOW: ['#b98455', '#6e4526', '#3a5f8a', '#4d6f96', '#f2ece0', '#e9e9e4', 'split', 'cloth'],
  SFO: ['#cfd2d1', '#7f8685', '#fafafa', '#3f6fd8', '#f4f4f1', '#ffd24f', 'island', 'picnic'],
};
const SEATS = {
  booth(c, X, Y) { for (const d of [-62, 62]) { box(c, X + d - 42, Y - 30, 84, 16, '#6e2228', 5); box(c, X + d - 42, Y + 18, 84, 16, '#6e2228', 5); box(c, X + d - 32, Y - 10, 64, 22, '#5a3a28', 3); dot(c, X + d - 12, Y, 5, '#f4f1ea'); dot(c, X + d + 12, Y, 5, '#f4f1ea'); } },
  bistro(c, X, Y) { for (const d of [-76, 0, 76]) { for (const e of [-22, 22]) { box(c, X + d + e - 8, Y - 9, 16, 18, '#c79a5e', 7); box(c, X + d + e - 5, Y - 6, 10, 12, '#e6c48c', 5); } dot(c, X + d, Y, 13, '#2b2b2e'); dot(c, X + d, Y - 1.5, 11.5, '#fbfbfa'); dot(c, X + d + 3, Y - 2, 2.6, '#7a4a2a'); } },
  bar(c, X, Y) { box(c, X - 100, Y - 12, 200, 20, '#b98a58', 2); box(c, X - 100, Y + 6, 200, 5, '#1f2023', 0); for (let i = 0; i < 6; i++) { dot(c, X - 84 + i * 33.5, Y + 26, 8, '#1f2023'); dot(c, X - 84 + i * 33.5, Y + 24, 6.5, '#8a3f32'); } },
  high(c, X, Y) { for (const [d, e] of [[-72, -6], [2, 14], [74, -6]]) { dot(c, X + d, Y + e + 3, 17, 'rgba(0,0,0,.18)'); dot(c, X + d, Y + e, 17, '#fbfbfa'); dot(c, X + d, Y + e, 13, '#e3d3b4'); box(c, X + d - 5, Y + e - 9, 6, 11, '#c0522a', 2); } },
  kopi(c, X, Y) { for (const d of [-60, 60]) { for (const [a, b] of [[-24, 0], [24, 0], [0, -20], [0, 20]]) { dot(c, X + d + a, Y + b, 7.5, '#7a4a2a'); dot(c, X + d + a, Y + b - 1, 5.5, '#a8703f'); } dot(c, X + d, Y, 16, '#2f7a6a'); dot(c, X + d, Y - 1.5, 14, '#f4f1ea'); dot(c, X + d - 4, Y - 3, 3, '#6e3a1e'); dot(c, X + d + 5, Y + 1, 3, '#6e3a1e'); } },
  plastic(c, X, Y) { for (const [d, e, col] of [[-78, 2, '#2f6fc0'], [-4, 12, '#d7322b'], [72, 0, '#2f6fc0']]) { box(c, X + d - 13, Y + e - 9, 26, 18, '#f6f6f4', 2); dot(c, X + d, Y + e, 4, '#5a2f18'); for (const [a, b] of [[-23, 2], [23, 2], [0, 19]]) { box(c, X + d + a - 6, Y + e + b - 5, 12, 11, col, 2); box(c, X + d + a - 3, Y + e + b - 3, 6, 4, 'rgba(255,255,255,.45)', 1); } } },
  square(c, X, Y) { for (const d of [-60, 60]) { for (const [a, b] of [[-27, -5], [17, -5], [-5, -27], [-5, 18]]) box(c, X + d + a, Y + b, 10, 10, '#8a3a2a', 1); box(c, X + d - 16, Y - 16, 32, 32, '#6a2f24', 2); box(c, X + d - 13, Y - 13, 26, 26, '#8f4a38', 1); dot(c, X + d, Y, 5, '#e9f0f2'); } },
  low(c, X, Y) { box(c, X - 104, Y - 26, 208, 54, '#cdd3a2', 0); for (const d of [-52, 52]) { box(c, X + d - 30, Y - 9, 60, 18, '#b98a58', 3); for (const [a, b] of [[-20, -21], [8, -21], [-20, 12], [8, 12]]) box(c, X + d + a, Y + b, 13, 10, '#33527a', 3); dot(c, X + d - 10, Y, 3.4, '#7d9a6a'); dot(c, X + d + 10, Y, 3.4, '#7d9a6a'); } },
  susan(c, X, Y) { for (let k = 0; k < 8; k++) { const t = k * Math.PI / 4; dot(c, X + 58 * Math.cos(t), Y + 27 * Math.sin(t), 7.5, '#c0392b'); } c.fillStyle = '#7fc0a8'; el(c, X, Y, 46, 20); c.fillStyle = '#f7f5ee'; el(c, X, Y - 2, 43, 17.5); c.fillStyle = 'rgba(130,170,180,.55)'; el(c, X, Y - 2, 19, 8); for (const [a, b] of [[-28, -4], [28, -2], [0, 9], [-4, -13]]) dot(c, X + a, Y + b, 3.6, '#e8b04a'); },
  bench(c, X, Y) { box(c, X - 96, Y - 28, 192, 9, '#5f2c18', 2); box(c, X - 96, Y + 20, 192, 9, '#5f2c18', 2); box(c, X - 100, Y - 14, 200, 28, '#a85a2c', 3); box(c, X - 100, Y - 4, 200, 8, '#e8b04a', 0); for (let i = 0; i < 5; i++) { dot(c, X - 76 + i * 38, Y - 1, 6, '#d5dade'); dot(c, X - 78 + i * 38, Y - 2, 2, '#c23b2a'); dot(c, X - 74 + i * 38, Y, 2, '#e8a02a'); } },
  majlis(c, X, Y) { box(c, X - 104, Y + 14, 208, 18, '#7a2a3a', 6); box(c, X - 104, Y - 28, 18, 56, '#7a2a3a', 6); box(c, X + 86, Y - 28, 18, 56, '#7a2a3a', 6); for (let i = 0; i < 6; i++) box(c, X - 78 + i * 27, Y + 16, 18, 12, i % 2 ? '#c9a24b' : '#e9dcc0', 3); dot(c, X, Y - 8, 17, '#c9a24b'); dot(c, X, Y - 9, 14.5, '#e2c27a'); for (const d of [-6, 0, 6]) dot(c, X + d, Y - 9, 2, '#5a3018'); },
  cloth(c, X, Y) { for (const d of [-58, 58]) { for (const e of [-34, 34]) box(c, X + d + e - 6, Y - 9, 12, 18, '#5a3a24', 3); c.fillStyle = '#f7f4ec'; el(c, X + d, Y, 28, 18); c.strokeStyle = '#a82a2a'; c.lineWidth = 1.6; c.setLineDash([3, 3]); c.beginPath(); c.ellipse(X + d, Y, 24, 14.5, 0, 0, 7); c.stroke(); c.setLineDash([]); dot(c, X + d, Y, 4.5, '#3a5f8a'); } },
  picnic(c, X, Y) { for (const [d, col] of [[-54, '#ff7a45'], [54, '#3fae7a']]) { box(c, X + d - 40, Y - 27, 80, 9, col, 4); box(c, X + d - 40, Y + 19, 80, 9, col, 4); box(c, X + d - 42, Y - 12, 84, 24, '#f4f4f1', 5); box(c, X + d - 16, Y - 6, 18, 12, '#2f3a48', 1); dot(c, X + d + 16, Y, 4, '#8fbf6a'); } },
};
// 앉는 자리: 위 그림의 의자 자리와 같은 좌표. 한 무리(탁자)씩 [가로, 의자 가운데 세로, 보는 쪽, 앉으면 1 · 서면 0]
const rep = (ds, g) => ds.map(d => { const [a, b] = [].concat(d); return g.map(([x, y, f, s]) => [a + x, (b || 0) + y, f, s]); });
export const SIT = {
  booth: rep([-62, 62], [[-14, -22, 'front', 1], [14, 26, 'back', 1], [14, -22, 'front', 1], [-14, 26, 'back', 1]]),
  bistro: rep([-76, 0, 76], [[-22, 0, 'right', 1], [22, 0, 'left', 1], [0, -22, 'front', 0]]),
  bar: rep([-50.5, 50], [[-33.5, 25, 'back', 1], [0, 25, 'back', 1], [33.5, 25, 'back', 1]]),
  high: rep([[-72, -6], [2, 14], [74, -6]], [[-25, 0, 'right', 0], [25, 0, 'left', 0], [0, -24, 'front', 0]]),
  kopi: rep([-60, 60], [[-24, 0, 'right', 1], [24, 0, 'left', 1], [0, -20, 'front', 1], [0, 20, 'back', 1]]),
  plastic: rep([[-78, 2], [-4, 12], [72, 0]], [[-23, 2, 'right', 1], [23, 2, 'left', 1], [0, 19, 'back', 1]]),
  square: rep([-60, 60], [[-22, 0, 'right', 1], [22, 0, 'left', 1], [0, -22, 'front', 1], [0, 23, 'back', 1]]),
  low: rep([-52, 52], [[-14, -16, 'front', 1], [14, 17, 'back', 1], [14, -16, 'front', 1], [-14, 17, 'back', 1]]),
  susan: [[[-58, 0, 'right', 1], [0, -27, 'front', 1], [-41, 19, 'back', 1], [-41, -19, 'front', 1]], [[58, 0, 'left', 1], [0, 27, 'back', 1], [41, -19, 'front', 1], [41, 19, 'back', 1]]],
  bench: rep([-60, 0, 60], [[-13, -23, 'front', 1], [13, 24, 'back', 1], [15, -23, 'front', 1]]),
  majlis: [[[-95, 0, 'right', 1], [-52, 23, 'back', 1], [-22, 23, 'back', 1]], [[95, 0, 'left', 1], [52, 23, 'back', 1], [22, 23, 'back', 1]]],
  cloth: rep([-58, 58], [[-34, 0, 'right', 1], [34, 0, 'left', 1], [0, -26, 'front', 0]]),
  picnic: rep([-54, 54], [[-16, -22, 'front', 1], [16, 23, 'back', 1], [16, -22, 'front', 1]]),
};
// 방의 자리 무리 [[{x, y, face, sit}]]. 탕비실은 탁자 둘레, 라운지는 소파
export function seatGroups(r, fid) {
  const [x, y, w, h] = r.rect, L = r.type === 'pantry' && PANTRYLOOK[fid], at = (X, Y, g) => g.map(([a, b, face, sit]) => ({ x: X + a, y: Y + b + (sit ? 8 : 0), face, sit: !!sit }));
  if (L) return SIT[L[7]].map(g => at(x + w / 2, y + h - 68, g));
  if (r.type === 'pantry') return pantryTables(r.rect).map(([X, Y]) => at(X, Y, CAFE));
  if (r.type === 'lounge') return (r.id === 'rest_12' || w >= 320 ? [70, w / 2, w - 70] : w < 240 ? [w / 2] : [70, w - 70]).map(k => at(x + k, r.row === 'bot' ? y + h - 66 : y + 54, // 문이 위에 있는 방은 소파를 안쪽(아래)에 둔다: 문 바로 앞을 막지 않는다
    [[-19, 0, 'front', 1], [19, 0, 'front', 1], [0, 36, 'back', 0]]));
  return null;
}
// 본사 탕비실의 원탁 자리: 방 폭에 맞춰 여러 개, 두세 줄 (company.py spots() 의 탕비실 자리와 같은 식)
export const pantryTables = ([x, y, w, h]) => { const cols = Math.max(2, Math.floor((w - 30) / 74)), rows = h > 300 ? [.44, .63, .82] : [.55, .83]; return rows.flatMap(b => Array.from({ length: cols }, (_, i) => [x + w * (i + .5) / cols, y + h * b])); };
export const CAFE = [[-29, 1, 'right', 1], [29, 1, 'left', 1], [0, -18, 'front', 0], [0, 20, 'back', 0]];
const box = (c, x, y, w, h, col, r = 0) => { c.fillStyle = col; c.beginPath(); c.roundRect(x, y, w, h, r); c.fill(); };
const dot = (c, x, y, r, col) => { c.fillStyle = col; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); };
const el = (c, x, y, a, b) => { c.beginPath(); c.ellipse(x, y, a, b, 0, 0, 7); c.fill(); };
export function drawPantry(c, id, [x, y, w, h]) {
  const [, , tile, body, top, fridge, lay, seat] = PANTRYLOOK[id];
  box(c, x + 4, y + 4, w - 8, 14, tile); c.strokeStyle = 'rgba(255,255,255,.35)'; c.lineWidth = .7; for (let i = x + 14; i < x + w - 6; i += 10) { c.beginPath(); c.moveTo(i, y + 4); c.lineTo(i, y + 18); c.stroke(); }
  const counter = (X, Y, W, H) => { box(c, X + 2, Y + 3, W, H, 'rgba(0,0,0,.2)', 2); box(c, X, Y, W, H, body, 2); box(c, X, Y, W, 7, top, 2); };
  const cups = (X, Y) => ['#ffffff', tile, top].forEach((k, i) => box(c, X + i * 9, Y, 6, 7, k, 1.5));
  const cook = (X, Y) => { box(c, X, Y - 10, 18, 17, '#33373c', 2); dot(c, X + 5, Y - 5, 1.6, '#e2574c'); };
  const cold = (X, Y) => { box(c, X, Y, 26, 34, fridge, 3); c.strokeStyle = 'rgba(0,0,0,.35)'; c.lineWidth = .8; c.strokeRect(X + .5, Y + .5, 25, 33); c.beginPath(); c.moveTo(X, Y + 12); c.lineTo(X + 26, Y + 12); c.stroke(); };
  if (lay === 'wall') { counter(x + 10, y + 18, w - 52, 20); cook(x + 22, y + 20); cups(x + 52, y + 16); cold(x + w - 36, y + 6); }
  else if (lay === 'split') { counter(x + 10, y + 18, 78, 20); counter(x + w - 100, y + 18, 90, 20); cook(x + 18, y + 20); cups(x + 46, y + 16); cold(x + w / 2 - 22, y + 6); }
  else if (lay === 'corner') { counter(x + 10, y + 18, w - 60, 18); counter(x + 10, y + 36, 20, 46); cook(x + 60, y + 20); cups(x + 90, y + 16); cold(x + w - 38, y + 6); }
  else if (lay === 'island') { cold(x + 14, y + 6); counter(x + 46, y + 18, 60, 14); counter(x + w / 2 - 44, y + 52, 100, 22); cook(x + 56, y + 18); cups(x + w / 2 - 34, y + 49); dot(c, x + w / 2 + 28, y + 58, 6, '#e8c86a'); dot(c, x + w / 2 + 25, y + 56, 2.6, '#d7553a'); }
  else if (lay === 'cart') { counter(x + 10, y + 18, 70, 18); cups(x + 20, y + 16); cold(x + 86, y + 6); box(c, x + 128, y + 28, 54, 20, '#3f8fa0', 2); box(c, x + 122, y + 12, 66, 8, '#d7322b', 2); for (let i = 0; i < 4; i++) box(c, x + 130 + i * 16, y + 12, 8, 8, '#f6f6f4'); dot(c, x + 138, y + 50, 5, '#2b2b2e'); dot(c, x + 172, y + 50, 5, '#2b2b2e'); cook(x + 144, y + 32); }
  SEATS[seat](c, x + w / 2, y + h - 68);
}

// 기후와 전통 소품 (x, y는 바닥 기준점)
const P = {
  fireplace(c, x, y) { c.fillStyle = '#6e5a4a'; c.fillRect(x - 18, y - 26, 36, 26); c.fillStyle = '#efe8da'; c.fillRect(x - 21, y - 29, 42, 4); c.fillStyle = '#1e1612'; c.fillRect(x - 11, y - 18, 22, 18); c.fillStyle = '#ff9a3c'; c.beginPath(); c.moveTo(x - 6, y); c.quadraticCurveTo(x, y - 16, x + 6, y); c.fill(); c.fillStyle = '#ffd36a'; c.beginPath(); c.moveTo(x - 3, y); c.quadraticCurveTo(x, y - 9, x + 3, y); c.fill(); },
  umbrella(c, x, y) { c.fillStyle = '#5a5f66'; c.fillRect(x - 6, y - 14, 12, 14); for (const [d, col] of [[-3, '#1d3557'], [0, '#8a1c2b'], [3, '#2b2b2b']]) { c.strokeStyle = col; c.lineWidth = 1.6; c.beginPath(); c.moveTo(x + d, y - 12); c.lineTo(x + d * 1.4, y - 30); c.stroke(); } },
  radiator(c, x, y) { c.fillStyle = '#e9e6de'; c.fillRect(x - 16, y - 16, 32, 14); c.fillStyle = '#c9c4b8'; for (let i = 0; i < 7; i++) c.fillRect(x - 15 + i * 4.6, y - 16, 1.2, 14); },
  chandelier(c, x, y) { y -= 60; c.strokeStyle = '#c9a24b'; c.lineWidth = 1; c.beginPath(); c.moveTo(x, y - 14); c.lineTo(x, y); c.stroke(); c.beginPath(); c.ellipse(x, y + 2, 14, 4, 0, 0, 7); c.stroke(); c.fillStyle = '#fff1c2'; for (const d of [-12, -6, 0, 6, 12]) { c.beginPath(); c.arc(x + d, y + 1, 1.8, 0, 7); c.fill(); } },
  espresso(c, x, y) { c.fillStyle = '#b9b9b9'; c.fillRect(x - 10, y - 18, 20, 16); c.fillStyle = '#7a2a2f'; c.fillRect(x - 10, y - 20, 20, 3); c.fillStyle = '#2b2b2b'; c.fillRect(x - 5, y - 8, 10, 2); },
  mirror(c, x, y) { c.strokeStyle = '#c9a24b'; c.lineWidth = 2; c.beginPath(); c.ellipse(x, y - 30, 10, 14, 0, 0, 7); c.stroke(); c.fillStyle = 'rgba(200,220,235,.6)'; c.fill(); },
  neon(c, x, y) { c.font = '700 9px "Pretendard Variable"'; c.textAlign = 'center'; c.shadowColor = '#ff4f7a'; c.shadowBlur = 6; c.fillStyle = '#ff7aa0'; c.fillText('OPEN DATA', x, y - 40); c.shadowBlur = 0; },
  bike(c, x, y) { c.strokeStyle = '#2f3a48'; c.lineWidth = 1.4; for (const d of [-9, 9]) { c.beginPath(); c.arc(x + d, y - 6, 6, 0, 7); c.stroke(); } c.beginPath(); c.moveTo(x - 9, y - 6); c.lineTo(x - 2, y - 14); c.lineTo(x + 6, y - 14); c.lineTo(x + 9, y - 6); c.moveTo(x - 2, y - 14); c.lineTo(x + 1, y - 6); c.stroke(); },
  shelf(c, x, y) { c.fillStyle = '#d8d3c8'; c.fillRect(x - 18, y - 30, 36, 30); c.fillStyle = '#9aa3ab'; for (let i = 0; i < 3; i++) c.fillRect(x - 16, y - 27 + i * 9, 32, 1.4); },
  fan(c, x, y) { y -= 70; c.fillStyle = '#5a3a28'; c.beginPath(); c.arc(x, y, 3, 0, 7); c.fill(); c.fillStyle = 'rgba(90,58,40,.55)'; for (let i = 0; i < 4; i++) { c.save(); c.translate(x, y); c.rotate(i * Math.PI / 2 + .3); c.beginPath(); c.ellipse(11, 0, 10, 2.6, 0, 0, 7); c.fill(); c.restore(); } },
  palm(c, x, y) { c.fillStyle = '#b5683f'; c.fillRect(x - 6, y - 10, 12, 10); c.strokeStyle = '#6b4a2a'; c.lineWidth = 2; c.beginPath(); c.moveTo(x, y - 10); c.lineTo(x + 1, y - 34); c.stroke(); c.fillStyle = '#2f7a4a'; for (const a of [-2.6, -2, -1.2, -.4, .2]) { c.save(); c.translate(x + 1, y - 34); c.rotate(a); c.beginPath(); c.ellipse(10, 0, 11, 2.6, 0, 0, 7); c.fill(); c.restore(); } },
  orchid(c, x, y) { c.fillStyle = '#f1ede4'; c.fillRect(x - 5, y - 8, 10, 8); c.strokeStyle = '#3f6b3a'; c.lineWidth = 1; c.beginPath(); c.moveTo(x, y - 8); c.quadraticCurveTo(x + 4, y - 20, x + 8, y - 22); c.stroke(); c.fillStyle = '#d97ab8'; for (const [dx, dy] of [[3, -16], [6, -20], [8, -23]]) { c.beginPath(); c.arc(x + dx, y + dy, 2.4, 0, 7); c.fill(); } },
  lantern(c, x, y) { y -= 64; for (const d of [-14, 0, 14]) { c.strokeStyle = '#5a3a20'; c.lineWidth = .6; c.beginPath(); c.moveTo(x + d, y - 8); c.lineTo(x + d, y - 3); c.stroke(); c.fillStyle = '#d7322b'; c.beginPath(); c.ellipse(x + d, y + 3, 5, 6, 0, 0, 7); c.fill(); c.fillStyle = '#f2b322'; c.fillRect(x + d - 2.5, y - 3.5, 5, 1.5); c.fillRect(x + d - 2.5, y + 8, 5, 1.5); } },
  teaset(c, x, y) { c.fillStyle = '#4a2a1e'; c.fillRect(x - 14, y - 6, 28, 6); c.fillStyle = '#e9e2d3'; c.beginPath(); c.ellipse(x - 4, y - 9, 5, 4, 0, 0, 7); c.fill(); for (const d of [5, 10]) { c.beginPath(); c.arc(x + d, y - 8, 2, 0, 7); c.fill(); } },
  screen(c, x, y) { for (let i = 0; i < 3; i++) { c.fillStyle = i % 2 ? '#8e2420' : '#a8302a'; c.fillRect(x - 18 + i * 12, y - 34, 11, 34); c.strokeStyle = '#c9a24b'; c.lineWidth = .6; c.strokeRect(x - 16 + i * 12, y - 31, 7, 28); } },
  bonsai(c, x, y) { c.fillStyle = '#3f5f86'; c.fillRect(x - 9, y - 6, 18, 6); c.strokeStyle = '#5a3f2a'; c.lineWidth = 2; c.beginPath(); c.moveTo(x, y - 6); c.quadraticCurveTo(x - 6, y - 14, x + 2, y - 20); c.stroke(); c.fillStyle = '#3d7448'; for (const [dx, dy, r] of [[-6, -18, 5], [4, -22, 6], [8, -15, 4]]) { c.beginPath(); c.ellipse(x + dx, y + dy, r, r * .6, 0, 0, 7); c.fill(); } },
  ikebana(c, x, y) { c.fillStyle = '#2b2b2e'; c.fillRect(x - 6, y - 7, 12, 7); c.strokeStyle = '#3f6b3a'; c.lineWidth = 1; c.beginPath(); c.moveTo(x, y - 7); c.lineTo(x - 6, y - 26); c.moveTo(x, y - 7); c.lineTo(x + 5, y - 20); c.stroke(); c.fillStyle = '#e66a7a'; c.beginPath(); c.arc(x - 6, y - 26, 2.6, 0, 7); c.fill(); },
  diya(c, x, y) { c.fillStyle = '#c9a24b'; c.beginPath(); c.ellipse(x, y - 4, 7, 3, 0, 0, Math.PI); c.fill(); c.fillStyle = '#ffb347'; c.beginPath(); c.moveTo(x - 1.5, y - 5); c.quadraticCurveTo(x, y - 12, x + 1.5, y - 5); c.fill(); c.fillStyle = '#f2a51a'; for (const d of [-16, 16]) { c.beginPath(); c.arc(x + d, y - 3, 3, 0, 7); c.fill(); } },
  persian(c, x, y) { c.fillStyle = '#8a2a2a'; c.fillRect(x - 34, y - 20, 68, 20); c.strokeStyle = '#d9b57a'; c.lineWidth = 1.2; c.strokeRect(x - 31, y - 17, 62, 14); c.fillStyle = '#1f3f6a'; c.beginPath(); c.moveTo(x, y - 16); c.lineTo(x + 8, y - 10); c.lineTo(x, y - 4); c.lineTo(x - 8, y - 10); c.closePath(); c.fill(); },
  dallah(c, x, y) { c.fillStyle = '#c9a24b'; c.beginPath(); c.moveTo(x - 6, y); c.lineTo(x - 4, y - 12); c.lineTo(x + 4, y - 12); c.lineTo(x + 6, y); c.closePath(); c.fill(); c.beginPath(); c.moveTo(x - 2, y - 12); c.lineTo(x, y - 18); c.lineTo(x + 2, y - 12); c.fill(); c.strokeStyle = '#c9a24b'; c.lineWidth = 1.2; c.beginPath(); c.moveTo(x - 5, y - 8); c.quadraticCurveTo(x - 12, y - 14, x - 10, y - 16); c.stroke(); },
  samovar(c, x, y) { c.fillStyle = '#c9a24b'; c.beginPath(); c.ellipse(x, y - 12, 8, 10, 0, 0, 7); c.fill(); c.fillRect(x - 5, y - 3, 10, 3); c.fillStyle = '#e9e2d3'; c.beginPath(); c.arc(x, y - 25, 3.5, 0, 7); c.fill(); c.fillStyle = '#7a5a26'; c.fillRect(x + 7, y - 10, 4, 1.6); },
  beanbag(c, x, y) { for (const [d, col] of [[-12, '#e2832e'], [12, '#4a7a9a']]) { c.fillStyle = col; c.beginPath(); c.ellipse(x + d, y - 7, 10, 7, 0, 0, 7); c.fill(); } },
  whiteboard(c, x, y) { c.fillStyle = '#fafafa'; c.fillRect(x - 24, y - 40, 48, 26); c.strokeStyle = '#9aa3ab'; c.lineWidth = 1; c.strokeRect(x - 24, y - 40, 48, 26); c.strokeStyle = '#3b6fd8'; c.beginPath(); c.moveTo(x - 18, y - 22); c.lineTo(x - 6, y - 32); c.lineTo(x + 4, y - 26); c.lineTo(x + 16, y - 36); c.stroke(); c.fillStyle = '#4a4a4a'; c.fillRect(x - 2, y - 14, 4, 14); },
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
    const [, , , h] = r.rect, pr = T.props || [];
    if (r.type === 'team') { if (P[pr[0]]) P[pr[0]](c, x + w - 30, y + h - 14); if (P[pr[1]]) P[pr[1]](c, x + w / 2, y + h - 10); }
    if (r.type === 'lounge') { if (P[pr[2]]) P[pr[2]](c, x + w - 34, y + h - 14); if (P[pr[0]]) P[pr[0]](c, x + 40, y + h - 14); }
    if (r.type === 'office' && P[pr[1]]) P[pr[1]](c, x + w - 30, y + h - 14);
    if (r.type === 'pantry' && P[PANTRY[fl.id]]) P[PANTRY[fl.id]](c, x + w - 70, y + 34); // 탕비실: 그 나라에서 마시는 것
  }
}

// 지사 건물 외관 (나라 지도 위). 원점은 건물 바닥 가운데
const TOWER = {
  LON: ['stone', '#b9a58a', 70, 'clock'], PAR: ['haussmann', '#e9dcc0', 56, 'mansard'], NYC: ['glass', '#5a7090', 120, 'spire'], FRA: ['glass', '#7a9ab0', 104, 'flat'],
  SIN: ['glass', '#9ac0c8', 96, 'garden'], HCM: ['colonial', '#e8c86a', 52, 'tile'], SHA: ['glass', '#6b7a96', 112, 'pagoda'], TYO: ['glass', '#8aa0b4', 100, 'flat'],
  HKG: ['glass', '#4a5a7a', 128, 'spire'], MUM: ['colonial', '#d9b58a', 58, 'dome'], DXB: ['glass', '#a8bfd0', 136, 'needle'], MOW: ['stone', '#c9a98a', 108, 'stalin'], SFO: ['campus', '#d8d2c4', 40, 'solar'],
};
export function tower(id, night) {
  const [kind, col, H, roof] = TOWER[id] || ['glass', '#5a7090', 96, 'flat'], W = kind === 'campus' ? 70 : kind === 'haussmann' || kind === 'colonial' ? 48 : 30, lit = night ? '#f2cf86' : '#d6e6f0';
  let s = `<ellipse cx="0" cy="2" rx="${W + 10}" ry="8" fill="rgba(0,0,0,.35)"/><rect x="${-W / 2}" y="${-H}" width="${W}" height="${H}" fill="${col}" stroke="#2a2a2e" stroke-width="1"/>`;
  const rows = Math.floor((H - 10) / 11), cols = Math.max(2, Math.floor((W - 6) / 9));
  for (let i = 0; i < rows; i++) for (let j = 0; j < cols; j++) s += `<rect x="${-W / 2 + 4 + j * ((W - 8) / cols)}" y="${-H + 6 + i * 11}" width="${(W - 8) / cols - 2.5}" height="${kind === 'glass' ? 8 : 6}" fill="${kind === 'glass' ? (night ? '#f2cf86' : 'rgba(220,235,245,.75)') : lit}" opacity="${kind === 'glass' ? .9 : 1}"/>`;
  const top = -H;
  s += { clock: `<rect x="-6" y="${top - 26}" width="12" height="26" fill="${col}" stroke="#2a2a2e"/><circle cx="0" cy="${top - 18}" r="4" fill="#f4e9c8" stroke="#2a2a2e"/><path d="M-7 ${top - 26} L0 ${top - 36} L7 ${top - 26}z" fill="#5a4a36"/>`,
    mansard: `<path d="M${-W / 2 - 3} ${top} L${-W / 2 + 6} ${top - 14} L${W / 2 - 6} ${top - 14} L${W / 2 + 3} ${top}z" fill="#5a6b80"/>${[-12, 0, 12].map(x => `<rect x="${x - 3}" y="${top - 11}" width="6" height="7" fill="${lit}"/>`).join('')}`,
    spire: `<path d="M-6 ${top} L0 ${top - 34} L6 ${top}z" fill="#c9ccd2"/>`, flat: `<rect x="${-W / 2 + 4}" y="${top - 5}" width="${W - 8}" height="5" fill="#3a4250"/>`,
    garden: `<rect x="${-W / 2 - 6}" y="${top - 6}" width="${W + 12}" height="6" fill="#6b7a80"/>${[-16, -6, 4, 14].map(x => `<circle cx="${x}" cy="${top - 10}" r="5" fill="#3f8a4e"/>`).join('')}`,
    tile: `<path d="M${-W / 2 - 4} ${top} L0 ${top - 14} L${W / 2 + 4} ${top}z" fill="#a8432f"/>`,
    pagoda: `${[0, 1, 2].map(k => `<path d="M${-14 + k * 3} ${top - k * 9} L0 ${top - 8 - k * 9} L${14 - k * 3} ${top - k * 9}z" fill="#9e2a2a"/>`).join('')}`,
    dome: `<path d="M-14 ${top} Q0 ${top - 26} 14 ${top}z" fill="#c9a24b"/><rect x="-1" y="${top - 30}" width="2" height="8" fill="#c9a24b"/>`,
    needle: `<path d="M-15 ${top + 20} L0 ${top - 48} L15 ${top + 20}z" fill="#b8c9d6" opacity=".9"/>`,
    stalin: `<rect x="-9" y="${top - 22}" width="18" height="22" fill="${col}" stroke="#2a2a2e"/><path d="M-4 ${top - 22} L0 ${top - 46} L4 ${top - 22}z" fill="#c9a24b"/><circle cx="0" cy="${top - 48}" r="2.4" fill="#d7322b"/>`,
    solar: `${[-26, -10, 6, 22].map(x => `<rect x="${x - 6}" y="${top - 5}" width="12" height="4" fill="#2f4a6a" transform="skewX(-20)"/>`).join('')}<path d="M${-W / 2 - 14} 0 v-18 h14" stroke="#c0432f" stroke-width="2" fill="none"/>`,
  }[roof] || '';
  return s + `<text y="${top - (roof === 'needle' ? 56 : roof === 'stalin' ? 56 : roof === 'spire' || roof === 'clock' ? 42 : 22)}" text-anchor="middle" font-family="Pretendard Variable, sans-serif" font-size="11" letter-spacing="3" fill="#e2c27a">AURUM</text>`;
}

// 지사별 바닥 무늬: 탕비실·라운지·화장실·회의실까지 나라마다 다른 바닥재 (pal = [바탕, 무늬])
export const FLOORPAT = {
  LON: { pantry: 'checker', lounge: 'herring', wc: 'hex', meeting: 'plankDark' }, PAR: { pantry: 'tomette', lounge: 'herring', wc: 'hex', meeting: 'herring' },
  NYC: { pantry: 'subway', lounge: 'concrete', wc: 'subway', meeting: 'concrete' }, FRA: { pantry: 'grid', lounge: 'plank', wc: 'grid', meeting: 'grid' },
  SIN: { pantry: 'flower', lounge: 'rattan', wc: 'terrazzo', meeting: 'plank' }, HCM: { pantry: 'encaustic', lounge: 'plankDark', wc: 'encaustic', meeting: 'encaustic' },
  SHA: { pantry: 'hex', lounge: 'parquet', wc: 'hex', meeting: 'lattice' }, TYO: { pantry: 'penny', lounge: 'tatami', wc: 'grid', meeting: 'tatami' },
  HKG: { pantry: 'terrazzo', lounge: 'concrete', wc: 'hex', meeting: 'concrete' }, MUM: { pantry: 'star', lounge: 'rattan', wc: 'terrazzo', meeting: 'plank' },
  DXB: { pantry: 'marble', lounge: 'marble', wc: 'marble', meeting: 'marble' }, MOW: { pantry: 'parquet', lounge: 'parquet', wc: 'grid', meeting: 'parquet' },
  SFO: { pantry: 'concrete', lounge: 'plank', wc: 'subway', meeting: 'concrete' },
};
const rnd = (i, j, k = 0) => ((i * 73856093) ^ (j * 19349663) ^ (k * 83492791)) >>> 0;
const deeper = h => { const v = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)); return v[0] + v[1] + v[2] > 520 ? `rgb(${v.map(n => Math.round(n * .8)).join(',')})` : h; }; // 밝은 바닥은 무늬가 묻히지 않게 진하게
export function floorPattern(c, kind, x, y, w, h, [a, b]) {
  if (kind !== 'checker') b = deeper(b);
  c.save(); c.beginPath(); c.rect(x, y, w, h); c.clip();
  c.fillStyle = a; c.fillRect(x, y, w, h); c.fillStyle = b; c.strokeStyle = b;
  if (kind === 'checker') { for (let i = 0; i * 20 < w; i++) for (let j = 0; j * 20 < h; j++) if ((i + j) % 2) c.fillRect(x + i * 20, y + j * 20, 20, 20); }
  else if (kind === 'hex') { c.lineWidth = .8; for (let j = 0; j * 13 < h + 13; j++) for (let i = 0; i * 22 < w + 22; i++) { const cx = x + i * 22 + (j % 2) * 11, cy = y + j * 13, R = 7.5; c.beginPath(); for (let k = 0; k < 6; k++) { const t = Math.PI / 3 * k + Math.PI / 6; c.lineTo(cx + R * Math.cos(t), cy + R * Math.sin(t)); } c.closePath(); c.stroke(); } }
  else if (kind === 'terrazzo') { for (let i = 0; i < w * h / 90; i++) { const r = rnd(i, 7); c.globalAlpha = .5 + (r % 50) / 100; c.fillRect(x + r % w, y + (r >> 8) % h, 1.5 + r % 3, 1.2 + (r >> 4) % 2); } c.globalAlpha = 1; }
  else if (kind === 'subway') { c.lineWidth = .7; for (let j = 0; j * 10 < h; j++) { c.beginPath(); c.moveTo(x, y + j * 10); c.lineTo(x + w, y + j * 10); c.stroke(); for (let i = -1; i * 24 < w; i++) { const xx = x + i * 24 + (j % 2) * 12; c.beginPath(); c.moveTo(xx, y + j * 10); c.lineTo(xx, y + j * 10 + 10); c.stroke(); } } }
  else if (kind === 'grid') { c.lineWidth = .8; for (let i = 0; i < w; i += 32) { c.beginPath(); c.moveTo(x + i, y); c.lineTo(x + i, y + h); c.stroke(); } for (let j = 0; j < h; j += 32) { c.beginPath(); c.moveTo(x, y + j); c.lineTo(x + w, y + j); c.stroke(); } }
  else if (kind === 'encaustic') { for (let i = 0; i * 24 < w; i++) for (let j = 0; j * 24 < h; j++) { const cx = x + i * 24 + 12, cy = y + j * 24 + 12; c.beginPath(); c.moveTo(cx, cy - 9); c.lineTo(cx + 9, cy); c.lineTo(cx, cy + 9); c.lineTo(cx - 9, cy); c.closePath(); c.fill(); c.fillStyle = a; c.beginPath(); c.arc(cx, cy, 3.2, 0, 7); c.fill(); c.fillStyle = b; c.strokeRect(x + i * 24, y + j * 24, 24, 24); } }
  else if (kind === 'tomette') { for (let j = 0; j * 15.6 < h + 16; j++) for (let i = 0; i * 18 < w + 18; i++) { const cx = x + i * 18 + (j % 2) * 9, cy = y + j * 15.6; c.fillStyle = ['#b4553a', '#a84c33', '#c06546', '#9c452f'][rnd(i, j) % 4]; c.beginPath(); for (let k = 0; k < 6; k++) { const t = Math.PI / 3 * k + Math.PI / 6; c.lineTo(cx + 9.7 * Math.cos(t), cy + 9.7 * Math.sin(t)); } c.closePath(); c.fill(); } } // 프랑스식 붉은 육각 타일
  else if (kind === 'star') { for (let i = 0; i * 34 < w; i++) for (let j = 0; j * 34 < h; j++) { const X = x + i * 34 + 17, Y = y + j * 34 + 17; for (const t of [0, Math.PI / 4]) { c.save(); c.translate(X, Y); c.rotate(t); c.fillRect(-8.5, -8.5, 17, 17); c.restore(); } c.fillStyle = '#e8b04a'; c.beginPath(); c.arc(X, Y, 3.4, 0, 7); c.fill(); c.fillStyle = b; } }
  else if (kind === 'flower') { for (let i = 0; i * 30 < w; i++) for (let j = 0; j * 30 < h; j++) { const X = x + i * 30 + 15, Y = y + j * 30 + 15; c.fillStyle = (i + j) % 2 ? '#e79ab0' : b; for (let k = 0; k < 4; k++) { c.beginPath(); c.ellipse(X + 5.5 * Math.cos(k * Math.PI / 2), Y + 5.5 * Math.sin(k * Math.PI / 2), 5, 3.4, k * Math.PI / 2, 0, 7); c.fill(); } c.fillStyle = '#f6e3a1'; c.beginPath(); c.arc(X, Y, 2.4, 0, 7); c.fill(); c.globalAlpha = .4; c.lineWidth = .7; c.strokeRect(X - 15, Y - 15, 30, 30); c.globalAlpha = 1; } }
  else if (kind === 'penny') { for (let j = 0; j * 8 < h + 8; j++) for (let i = 0; i * 9 < w + 9; i++) { c.globalAlpha = rnd(i, j) % 9 ? .55 : 1; c.beginPath(); c.arc(x + i * 9 + (j % 2) * 4.5, y + j * 8, 3.4, 0, 7); c.fill(); } c.globalAlpha = 1; }
  else if (kind === 'tatami') { c.lineWidth = 1.4; for (let j = 0; j * 30 < h; j++) for (let i = -1; i * 60 < w; i++) { const xx = x + i * 60 + (j % 2) * 30; c.strokeRect(xx, y + j * 30, 60, 30); } c.globalAlpha = .25; for (let j = 0; j < h; j += 3) c.fillRect(x, y + j, w, .6); c.globalAlpha = 1; }
  else if (kind === 'marble') { c.lineWidth = .7; c.globalAlpha = .55; for (let k = 0; k < w * h / 3000; k++) { const r = rnd(k, 3), sx = x + r % w, sy = y + (r >> 9) % h; c.beginPath(); c.moveTo(sx, sy); c.bezierCurveTo(sx + 20, sy + 6, sx + 30, sy - 10, sx + 60, sy + 4); c.stroke(); } c.globalAlpha = 1; c.lineWidth = .5; for (let i = 0; i < w; i += 48) { c.beginPath(); c.moveTo(x + i, y); c.lineTo(x + i, y + h); c.stroke(); } }
  else if (kind === 'parquet') { for (let i = 0; i * 24 < w; i++) for (let j = 0; j * 24 < h; j++) { const X = x + i * 24, Y = y + j * 24; c.globalAlpha = (i + j) % 2 ? .55 : .2; for (let k = 0; k < 4; k++) (i + j) % 2 ? c.fillRect(X, Y + k * 6, 24, 1) : c.fillRect(X + k * 6, Y, 1, 24); } c.globalAlpha = 1; }
  else if (kind === 'herring') { c.lineWidth = .8; for (let j = -1; j * 16 < h + 16; j++) for (let i = 0; i * 16 < w + 16; i++) { const X = x + i * 16, Y = y + j * 16; c.beginPath(); c.moveTo(X, Y + 8); c.lineTo(X + 8, Y); c.lineTo(X + 16, Y + 8); c.stroke(); } }
  else if (kind === 'concrete') { for (let i = 0; i < w * h / 60; i++) { const r = rnd(i, 11); c.globalAlpha = .12 + (r % 20) / 100; c.fillRect(x + r % w, y + (r >> 8) % h, 1, 1); } c.globalAlpha = .35; c.fillRect(x + w / 2, y, 1, h); c.fillRect(x, y + h / 2, w, 1); c.globalAlpha = 1; }
  else if (kind === 'rattan') { c.lineWidth = .7; for (let i = 0; i < w + h; i += 6) { c.beginPath(); c.moveTo(x + i, y); c.lineTo(x + i - h, y + h); c.stroke(); c.beginPath(); c.moveTo(x + i - h, y); c.lineTo(x + i, y + h); c.stroke(); } }
  else if (kind === 'lattice') { c.lineWidth = 1; for (let i = 0; i < w; i += 18) for (let j = 0; j < h; j += 18) { c.strokeRect(x + i + 3, y + j + 3, 12, 12); } }
  else if (kind === 'plankDark' || kind === 'plank') { for (let j = 0, k = 0; j < h; j += 12, k++) { c.fillRect(x, y + j, w, 1); for (let i = (k % 2) * 34; i < w; i += 68) c.fillRect(x + i, y + j, 1, 12); } }
  c.restore();
}

// 용도가 비슷한 방도 건물·층마다 다르게: 기록보관소(철제 서가와 보관 상자), 연구 자료실(열람 책상과 낮은 서가), 연구소 로비와 라운지(전시)
export const ROOMLOOK = {
  archive: { pat: 'concrete', pal: ['#a9adb1', '#7d8288'] }, lab_library: { pat: 'herring', pal: ['#d9c39c', '#b99a6c'] },
  lab_lobby: { pat: 'terrazzo', pal: ['#dfe8e2', '#7fa08e'] }, lab_lounge: { pat: 'plank', pal: ['#c8b28c', '#a78d64'], sofa: ['#2f5f55', '#417a6e'], rug: '#7fa08e' },
};
export const ROOMART = {
  archive(c, x, y, w, h) {
    for (let k = 0; k < 2; k++) { const Y = y + 14 + k * 92, W = w - 40; // 철제 서가 두 줄에 라벨 붙은 보관 상자
      c.fillStyle = '#5b636b'; c.fillRect(x + 20, Y, W, 74); c.fillStyle = '#3f464d'; c.fillRect(x + 24, Y + 4, W - 8, 66);
      for (let j = 0; j < 2; j++) for (let i = 0; i * 31 < W - 38; i++) { const X = x + 28 + i * 31, V = Y + 8 + j * 32, r = rnd(i, j, k + 3) % 10; if (r === 0) continue;
        c.fillStyle = ['#c9a274', '#b98f60', '#8d9aa6', '#d3b48a'][r % 4]; c.fillRect(X, V, 27, 24); c.fillStyle = 'rgba(0,0,0,.18)'; c.fillRect(X, V, 27, 5); c.fillStyle = '#f6f2e8'; c.fillRect(X + 6, V + 10, 15, 8); c.fillStyle = r % 3 ? '#a8432f' : '#1b4f9c'; c.fillRect(X + 8, V + 13, 11, 1.6); }
      c.fillStyle = '#8b939b'; c.fillRect(x + 20, Y + 36, W, 3); for (let i = 0; i <= 4; i++) c.fillRect(x + 20 + i * (W - 3) / 4, Y, 3, 74);
      c.fillStyle = '#e8a317'; c.fillRect(x + 24, Y - 9, 58, 11); c.fillStyle = '#17140f'; c.font = '700 8px "Pretendard Variable"'; c.textAlign = 'left'; c.fillText(k ? '리포트 · 회의록' : '예측 원장 · 시세', x + 26, Y - .6); }
    c.fillStyle = '#6b737b'; c.fillRect(x + w - 74, y + h - 26, 40, 5); c.fillStyle = '#c9a274'; c.fillRect(x + w - 70, y + h - 44, 32, 18); c.fillStyle = '#222'; for (const d of [-68, -42]) { c.beginPath(); c.arc(x + w + d, y + h - 18, 3.4, 0, 7); c.fill(); } // 운반 수레
  },
  lab_library(c, x, y, w, h) {
    c.fillStyle = '#e9dcc2'; c.fillRect(x + 20, y + 12, w - 40, 50); c.fillStyle = '#8a6a44'; c.fillRect(x + 20, y + 58, w - 40, 5); // 밝은 벽 서가: 학술지는 표지가 보이게 세운다
    for (let i = 0; i * 26 < w - 66; i++) { const r = rnd(i, 5); c.fillStyle = ['#4f7f74', '#d9a441', '#5a7fa8', '#b5564a', '#e9e2d3', '#7a6a9a'][r % 6]; c.fillRect(x + 28 + i * 26, y + 20, 19, 34); c.fillStyle = 'rgba(255,255,255,.75)'; c.fillRect(x + 31 + i * 26, y + 25, 13, 3); c.fillRect(x + 31 + i * 26, y + 31, 9, 1.6); }
    for (let k = 0; k < 2; k++) { const X = x + 46 + k * (w / 2 - 18), Y = y + 116, W = w / 2 - 74; // 열람 책상과 초록 갓 등
      c.fillStyle = 'rgba(0,0,0,.18)'; c.fillRect(X + 3, Y + 5, W, 40); c.fillStyle = '#a97f4e'; c.fillRect(X, Y, W, 38); c.fillStyle = '#8d673c'; c.fillRect(X, Y + 34, W, 6);
      for (let j = 0; j < 2; j++) { const lx = X + W * (.28 + j * .44); c.fillStyle = '#c9a24b'; c.fillRect(lx - 1, Y - 8, 2, 16); c.fillStyle = '#2f7a5a'; c.beginPath(); c.ellipse(lx, Y - 9, 12, 5, 0, Math.PI, 0); c.fill(); c.fillStyle = '#fff'; c.fillRect(lx - 11, Y + 14, 10, 13); c.fillRect(lx + 1, Y + 14, 10, 13); c.fillStyle = '#6e4a30'; for (const V of [-24, 50]) { c.beginPath(); c.roundRect(lx - 9, Y + V, 18, 12, 4); c.fill(); } } }
  },
  lab_lobby(c, x, y, w, h) {
    c.fillStyle = '#2f4a42'; c.fillRect(x + 20, y + 10, w - 40, 48); c.fillStyle = '#cfe3d6'; c.font = '700 15px "Pretendard Variable"'; c.textAlign = 'center'; c.fillText('AURUM 연구소', x + w / 2, y + 32); c.font = '500 9.5px "Pretendard Variable"'; c.fillText('독립된 연구, 공개된 근거', x + w / 2, y + 48);
    c.fillStyle = 'rgba(0,0,0,.16)'; c.beginPath(); c.ellipse(x + w / 2 + 2, y + 132, 104, 25, 0, 0, 7); c.fill(); c.fillStyle = '#b98f60'; c.beginPath(); c.ellipse(x + w / 2, y + 126, 104, 25, 0, 0, 7); c.fill(); c.fillStyle = '#e9e2d3'; c.beginPath(); c.ellipse(x + w / 2, y + 120, 100, 20, 0, 0, 7); c.fill(); // 둥근 안내대
    c.fillStyle = '#1d2a33'; c.fillRect(x + w / 2 - 12, y + 104, 24, 15); c.fillStyle = '#7fd4b0'; c.fillRect(x + w / 2 - 10, y + 106, 20, 10);
    for (const X of [x + 46, x + w - 46]) { c.fillStyle = '#f7f6f2'; c.fillRect(X - 13, y + 118, 26, 52); c.fillStyle = '#4f7f74'; c.fillRect(X - 13, y + 118, 26, 4); c.strokeStyle = '#4f7f74'; c.lineWidth = 1.4; c.beginPath(); c.moveTo(X - 8, y + 154); c.lineTo(X - 2, y + 142); c.lineTo(X + 3, y + 148); c.lineTo(X + 9, y + 134); c.stroke(); } // 연구 소개 배너
  },
};
