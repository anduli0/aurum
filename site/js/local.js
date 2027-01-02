// 해외 지사 공간 디자인: 나라와 도시의 특색을 바닥재, 복도 러너, 벽 무늬, 액자 속 랜드마크로 살린다
const frame = (c, x, y, w, h, bg) => { c.fillStyle = '#3a2c1e'; c.fillRect(x - 2, y - 2, w + 4, h + 4); c.fillStyle = bg; c.fillRect(x, y, w, h); };
const poly = (c, col, pts) => { c.fillStyle = col; c.beginPath(); c.moveTo(...pts[0]); for (const p of pts.slice(1)) c.lineTo(...p); c.closePath(); c.fill(); };
const dome = (c, col, x, y, r) => { c.fillStyle = col; c.beginPath(); c.moveTo(x - r, y); c.quadraticCurveTo(x - r, y - r * 1.3, x, y - r * 2); c.quadraticCurveTo(x + r, y - r * 1.3, x + r, y); c.closePath(); c.fill(); };

// 액자 한 폭: 하늘을 깔고 액자 안에서만 그린다. 안에서는 왼쪽 위가 (0, 0), 크기는 130×40
const scene = (c, x, y, top, low, fn) => { frame(c, x, y, 130, 40, low); c.save(); c.beginPath(); c.rect(x, y, 130, 40); c.clip(); c.translate(x, y); const g = c.createLinearGradient(0, 0, 0, 36); g.addColorStop(0, top); g.addColorStop(1, low); c.fillStyle = g; c.fillRect(0, 0, 130, 40); fn(c); c.restore(); };
const R = (c, col, ...L) => { c.fillStyle = col; for (const [x, y, w, h] of L) c.fillRect(x, y, w, h); };
const O = (c, col, ...L) => { c.fillStyle = col; for (const [x, y, rx, ry = rx] of L) { c.beginPath(); c.ellipse(x, y, rx, ry, 0, 0, 7); c.fill(); } };
const S = (c, col, w, ...L) => { c.strokeStyle = col; c.lineWidth = w; for (const P of L) { c.beginPath(); c.moveTo(...P[0]); for (const p of P.slice(1)) p.length > 2 ? c.quadraticCurveTo(...p) : c.lineTo(...p); c.stroke(); } };
const sea = (c, y, col, hi = 'rgba(255,255,255,.45)') => { R(c, col, [0, y, 130, 40 - y]); R(c, hi, ...[6, 27, 49, 73, 95, 116].map((X, i) => [X, y + 1.6 + i % 3 * 1.5, 8, .6])); };
const win = (c, col, x, y, w, h, nx, ny) => { c.fillStyle = col; for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) c.fillRect(x + (i + .25) * w / nx, y + (j + .25) * h / ny, w / nx * .5, h / ny * .5); };

// 액자 속 랜드마크. (x, y)는 액자 왼쪽 위, 크기는 130×40
const ART = {
  // 웨스트민스터의 시계탑과 의사당, 강 건너 대관람차, 빨간 이층버스
  LON: (c, x, y) => scene(c, x, y, '#8fa9bf', '#eadfcd', c => { O(c, 'rgba(255,255,255,.5)', [30, 8, 12, 2.4], [96, 6, 14, 2.6]);
    S(c, '#f4f7fa', 1.1, Array.from({ length: 33 }, (_, i) => [104 + Math.cos(i / 32 * 6.2832) * 13, 18 + Math.sin(i / 32 * 6.2832) * 13])); for (let i = 0; i < 8; i++) { const a = i * .7854; S(c, 'rgba(244,247,250,.7)', .35, [[104, 18], [104 + Math.cos(a) * 13, 18 + Math.sin(a) * 13]]); } for (let i = 0; i < 16; i++) O(c, '#5f7f9c', [104 + Math.cos(i * .3927) * 13.6, 18 + Math.sin(i * .3927) * 13.6, .9]); S(c, '#f4f7fa', 1, [[98, 34], [104, 18], [110, 34]]);
    R(c, '#c9a873', [44, 22, 46, 12]); for (let i = 0; i < 9; i++) { R(c, '#a9854f', [45 + i * 5, 23.5, 2.2, 8]); poly(c, '#c9a873', [[44.4 + i * 5, 22], [45.6 + i * 5, 18.6], [46.8 + i * 5, 22]]); }
    R(c, '#c49c5f', [29, 11, 9, 23]); R(c, '#9c7740', [30.6, 20, 1, 13], [33, 20, 1, 13], [35.4, 20, 1, 13]); R(c, '#b38a4c', [28.2, 10.4, 10.6, 9]); O(c, '#fdf6df', [33.5, 14.9, 3.5]); S(c, '#2e3b46', .6, [[33.5, 14.9], [33.5, 12.4]], [[33.5, 14.9], [35.4, 15.8]]); poly(c, '#4a5f6b', [[28.4, 10.4], [33.5, 1.4], [38.6, 10.4]]); R(c, '#d9b56a', [33.1, .2, .8, 2.4], [30.5, 7.6, 6, .8]);
    sea(c, 34, '#6f8795'); R(c, '#8d9aa3', [0, 32.6, 130, 1.8]); R(c, '#c8202a', [68, 26.4, 13, 6.4]); R(c, '#dbe9f2', [69, 27.4, 11, 1.7], [69, 30, 8.4, 1.5]); O(c, '#22262b', [71, 33, 1.1], [78, 33, 1.1]); }),
  // 철골이 비쳐 보이는 탑과 오스만 양식의 지붕
  PAR: (c, x, y) => scene(c, x, y, '#a9bfe0', '#f8dcc4', c => { O(c, 'rgba(255,255,255,.55)', [24, 7, 13, 2.2], [104, 10, 12, 2]);
    for (const [X, w, h] of [[-2, 20, 13], [18, 18, 11], [93, 18, 12], [111, 21, 14]]) { R(c, '#efe3cc', [X, 36 - h, w, h]); poly(c, '#5d6f86', [[X, 36 - h], [X + 2, 32 - h], [X + w - 2, 32 - h], [X + w, 36 - h]]); win(c, '#8796a6', X, 37 - h, w, h - 2, 5, 3); R(c, '#b7573c', [X + 4, 30.6 - h, 1.6, 2.4], [X + w - 6, 30.6 - h, 1.6, 2.4]); }
    const L = '#5b4a3c'; poly(c, L, [[50, 36], [55.6, 26], [59.4, 26], [56.6, 36]]); poly(c, L, [[80, 36], [74.4, 26], [70.6, 26], [73.4, 36]]); S(c, L, 1.1, [[56, 36], [65, 24.6, 74, 36]]); R(c, L, [54.4, 24.6, 21.2, 1.8]); poly(c, L, [[56.6, 24.8], [61, 15.6], [62.8, 15.6], [60.4, 24.8]]); poly(c, L, [[73.4, 24.8], [69, 15.6], [67.2, 15.6], [69.6, 24.8]]); R(c, L, [60.2, 14.2, 9.6, 1.5]);
    poly(c, L, [[61.8, 14.4], [64.3, 3.6], [65.7, 3.6], [68.2, 14.4]]); S(c, '#f3dcc6', .35, [[63, 12.6], [66.6, 9.6], [64, 7]], [[67, 12.6], [63.4, 9.6], [66, 7]], [[58.4, 22.6], [61.6, 18]], [[71.6, 22.6], [68.4, 18]], [[52.6, 34], [57.6, 28]], [[77.4, 34], [72.4, 28]]); R(c, L, [63.2, 3, 3.6, 1.2], [64.7, .2, .6, 3]);
    R(c, '#7f9a5b', [0, 36, 130, 4]); O(c, '#5f8447', [44, 35, 4, 3], [86, 35, 4, 3], [38, 36, 3, 2.2], [92, 36, 3, 2.2]); }),
  // 계단처럼 좁아지는 첨탑 건물, 은빛 왕관 지붕, 유리 쐐기 탑, 왼쪽 물 위의 횃불 든 여신상
  NYC: (c, x, y) => scene(c, x, y, '#6f7fb0', '#f7bd86', c => { O(c, '#ffe3b0', [100, 24, 7]); R(c, '#8b7f9f', [34, 22, 9, 12], [44, 18, 7, 16], [78, 19, 8, 15], [96, 21, 9, 13], [116, 17, 14, 17]);
    poly(c, '#5b7a98', [[104, 34], [105.6, 8], [110.4, 8], [113, 34]]); poly(c, '#a9c7dc', [[107.6, 34], [105.6, 8], [110.4, 8]]); S(c, '#5b7a98', .7, [[108, 8], [108, 1]]);
    R(c, '#3a4560', [56, 25, 18, 9], [58, 17, 14, 9], [60, 11, 10, 7], [62, 8, 6, 4]); poly(c, '#56647f', [[63, 8], [64.4, 4.6], [65.6, 4.6], [67, 8]]); S(c, '#3a4560', .8, [[65, 5], [65, .4]]); win(c, '#ffd88a', 58.6, 17.6, 12.8, 15, 7, 8); win(c, '#ffd88a', 60.6, 11.6, 8.8, 5.4, 5, 3);
    R(c, '#566180', [86, 18, 10, 16]); poly(c, '#d5dde6', [[87, 18], [88.6, 12], [91, 5], [93.4, 12], [95, 18]]); S(c, '#7d8aa0', .5, [[88, 16.6], [91, 13, 94, 16.6]], [[88.8, 13.6], [91, 10.4, 93.2, 13.6]], [[91, 5], [91, .8]]); win(c, '#ffe2a6', 86.6, 19, 8.8, 14, 5, 7);
    sea(c, 34, '#4f6a92'); R(c, '#b9a98c', [13, 27.6, 9, 6.6], [11, 32.6, 13, 2]); poly(c, '#6fa893', [[14.8, 27.8], [16, 17.6], [19, 17.6], [20.4, 27.8]]); O(c, '#6fa893', [17.5, 15.6, 1.6, 1.9]); S(c, '#6fa893', 1.2, [[18.8, 18.4], [21, 12.6]]); S(c, '#6fa893', .6, [[15.4, 14.6], [14.4, 12.8]], [[16.6, 13.9], [16.3, 12]], [[18.4, 13.9], [18.8, 12]]); O(c, '#ffcf5a', [21.3, 11.4, 1.1, 1.6]); }),
  // 뒤로 은행가의 고층, 앞으로 구시가의 목골 집과 강
  FRA: (c, x, y) => scene(c, x, y, '#9dbbd6', '#eef1ea', c => { R(c, '#7f97ab', [70, 15, 8, 20], [122, 18, 8, 17]); R(c, '#6c879e', [82, 9, 9, 26]); R(c, '#8fa9bd', [84, 4.6, 5, 5]); S(c, '#6c879e', .8, [[86.5, 5], [86.5, .4]]); win(c, '#d4e3ee', 82.5, 10, 8, 23, 4, 10); R(c, '#b07a60', [97, 12, 9, 23]); poly(c, '#8f5f49', [[97, 12], [101.5, 3.4], [106, 12]]); win(c, '#f0dccb', 97.5, 13, 8, 20, 4, 9); R(c, '#a8bccb', [110, 7, 4.6, 28], [115.4, 9.4, 4.6, 26]); win(c, '#eef5fa', 110.3, 8, 4, 25, 2, 11); win(c, '#eef5fa', 115.7, 10, 4, 23, 2, 10);
    for (let i = 0; i < 4; i++) { const X = 4 + i * 16.4, w = 14.6, t = 17 - i % 2 * 2; R(c, ['#f6ead2', '#f3d9b0', '#f7efe0', '#eecfc0'][i], [X, t, w, 35 - t]); poly(c, ['#9a4331', '#7c3a2c', '#a24d36', '#84402f'][i], [[X - 1, t], [X + w / 2, t - 10.6], [X + w + 1, t]]); poly(c, ['#f6ead2', '#f3d9b0', '#f7efe0', '#eecfc0'][i], [[X + 3, t], [X + w / 2, t - 6.6], [X + w - 3, t]]);
      S(c, '#5b3a26', .8, [[X, t], [X + w, t]], [[X, t + 6], [X + w, t + 6]], [[X, t + 12], [X + w, t + 12]], [[X + .4, t], [X + .4, 35]], [[X + w - .4, t], [X + w - .4, 35]], [[X, t + 6], [X + 4, t]], [[X + w, t + 6], [X + w - 4, t]], [[X, t + 12], [X + 4, t + 6]], [[X + w, t + 12], [X + w - 4, t + 6]]); R(c, '#4c6a80', [X + 5, t + 1.4, 1.8, 3.4], [X + 8, t + 1.4, 1.8, 3.4], [X + 5, t + 7.4, 1.8, 3.4], [X + 8, t + 7.4, 1.8, 3.4], [X + 6.5, t - 4, 1.6, 2.4]); }
    sea(c, 35, '#7fa3b8'); }),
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
  // 연꽃 모양의 고층과 헬기 착륙장, 붉은 벽돌의 성당, 오토바이와 등
  HCM: (c, x, y) => scene(c, x, y, '#7fc0d4', '#fdeac0', c => { O(c, '#fff3cf', [22, 11, 5]); R(c, '#a9c3c6', [4, 24, 9, 10], [14, 20, 8, 14], [104, 22, 9, 12], [115, 19, 10, 15]);
    c.fillStyle = '#4f86a8'; c.beginPath(); c.moveTo(83, 34); c.quadraticCurveTo(81.6, 18, 90.6, 1.6); c.quadraticCurveTo(99, 16, 97, 34); c.fill(); c.fillStyle = '#9fcbe0'; c.beginPath(); c.moveTo(87, 34); c.quadraticCurveTo(86, 17, 90.6, 1.6); c.quadraticCurveTo(93, 18, 91.6, 34); c.fill(); S(c, 'rgba(255,255,255,.5)', .35, ...Array.from({ length: 9 }, (_, i) => [[83.4, 31 - i * 2.8], [97, 31 - i * 2.8]])); O(c, '#dbe7ec', [97.6, 14.6, 5.4, 1.5]); O(c, '#5f7c8c', [97.6, 14.2, 3.4, .8]);
    R(c, '#c26648', [40, 22, 28, 12]); for (const X of [38, 61]) { R(c, '#b55a3e', [X, 13, 9, 21]); poly(c, '#c9cfd2', [[X + .6, 13], [X + 4.5, 2.6], [X + 8.4, 13]]); S(c, '#8b9499', .6, [[X + 4.5, 3], [X + 4.5, .6]], [[X + 3.5, 1.4], [X + 5.5, 1.4]]); R(c, '#6d2f22', [X + 2, 15, 1.8, 4.4], [X + 5.2, 15, 1.8, 4.4], [X + 3, 22.6, 3, 4]); } poly(c, '#c26648', [[46, 22], [54, 15.6], [62, 22]]); O(c, '#f6e3c4', [54, 21.4, 2.4]); for (const X of [49, 54, 59]) { R(c, '#6d2f22', [X - 1.5, 28, 3, 6]); O(c, '#6d2f22', [X, 28, 1.5]); }
    R(c, '#b9a27c', [0, 34, 130, 6]); O(c, '#3f7f4a', [32, 30, 5, 4], [74, 30, 5, 4], [113, 31, 5, 3.4]); R(c, '#6b4a2e', [31.4, 32, 1.2, 3], [73.4, 32, 1.2, 3]); for (const [X, col] of [[20, '#d7322b'], [102, '#2f6fa8']]) { O(c, '#23272b', [X, 37.4, 1.5], [X + 6, 37.4, 1.5]); R(c, col, [X, 35, 6, 1.6]); O(c, '#f2c7a0', [X + 3, 31.4, 1]); R(c, '#e9eef2', [X + 2, 32.2, 2, 3]); poly(c, '#e8cf8f', [[X + .8, 31.2], [X + 3, 29.4], [X + 5.2, 31.2]]); } }),
  // 구슬을 꿴 듯한 방송탑, 비틀려 오르는 초고층, 위에 구멍이 뚫린 탑, 황푸강의 유람선
  SHA: (c, x, y) => scene(c, x, y, '#5a5f9c', '#f5b79a', c => { R(c, '#8d7fa6', [2, 24, 9, 11], [13, 21, 8, 14], [22, 25, 8, 10], [52, 23, 8, 12], [62, 20, 7, 15], [106, 22, 9, 13], [117, 18, 10, 17]);
    S(c, '#c9ccd8', 1.3, [[34, 35], [40, 24]], [[46, 35], [40, 24]], [[40, 35], [40, 8]]); O(c, '#c0395f', [40, 25.4, 4.8], [40, 11.6, 3.1]); O(c, '#e88aa4', [38.6, 23.8, 1.6], [39.2, 10.6, 1]); O(c, '#c0395f', [40, 5.6, 1.3], [36.8, 19, .9], [43.2, 19, .9], [34.2, 34, 1.5], [45.8, 34, 1.5]); S(c, '#c9ccd8', .7, [[40, 5], [40, .2]], [[38.8, 21], [38.8, 14]], [[41.2, 21], [41.2, 14]]);
    c.fillStyle = '#9fb8d8'; c.beginPath(); c.moveTo(91, 35); c.quadraticCurveTo(91.6, 16, 94.6, 1.4); c.lineTo(99, 3); c.quadraticCurveTo(102.4, 18, 103, 35); c.fill(); S(c, '#5f7db0', .8, [[93, 35], [100.6, 20, 97, 2.2]], [[101, 35], [93.4, 22, 96.6, 8]]); S(c, 'rgba(255,255,255,.4)', .3, ...Array.from({ length: 10 }, (_, i) => [[92, 32 - i * 3], [102, 31 - i * 3]]));
    poly(c, '#6d86ad', [[76, 35], [77.8, 6.4], [85.2, 6.4], [87, 35]]); poly(c, '#7b75a8', [[79.4, 7.6], [83.6, 7.6], [82.8, 11.6], [80.2, 11.6]]); win(c, '#ffe2a6', 77.6, 13, 7.8, 20, 4, 9); poly(c, '#b98f74', [[69, 35], [70, 13], [72.5, 7.6], [75, 13], [76, 35]]); S(c, '#7c5646', .5, ...[14, 18, 22, 26, 30].map(Y => [[69.6, Y], [75.4, Y]])); S(c, '#b98f74', .6, [[72.5, 8], [72.5, 3]]);
    sea(c, 35, '#4d5a8f', 'rgba(255,214,150,.6)'); poly(c, '#8a2f2a', [[14, 36.6], [30, 36.6], [28, 39], [16, 39]]); R(c, '#f2c66b', [17, 34.4, 10, 2.2]); poly(c, '#a83a2e', [[15.6, 34.6], [22, 32], [28.4, 34.6]]); }),
  // 눈 덮인 산, 붉은 철탑, 벚꽃 가지
  TYO: (c, x, y) => scene(c, x, y, '#8fbfe6', '#fbe3e0', c => { c.fillStyle = '#5c7ba6'; c.beginPath(); c.moveTo(4, 34); c.quadraticCurveTo(30, 27, 42, 9); c.quadraticCurveTo(47, 7.4, 52, 9); c.quadraticCurveTo(64, 27, 92, 34); c.fill(); c.fillStyle = '#fff'; c.beginPath(); c.moveTo(42, 9); c.quadraticCurveTo(47, 7.4, 52, 9); c.quadraticCurveTo(54.6, 14, 57.4, 17.6); c.lineTo(53.6, 16); c.lineTo(51, 19.6); c.lineTo(47.6, 16); c.lineTo(44, 20); c.lineTo(41, 16.2); c.lineTo(36.8, 17.6); c.quadraticCurveTo(40, 13, 42, 9); c.fill(); O(c, 'rgba(255,255,255,.75)', [24, 24, 12, 1.6], [68, 22, 11, 1.5]);
    R(c, '#a7b2c4', [70, 27, 8, 8], [79, 24, 7, 11], [108, 25, 8, 10], [117, 28, 11, 7]); win(c, '#f4f7fb', 79.4, 25, 6.2, 9, 3, 4); win(c, '#f4f7fb', 108.4, 26, 7.2, 8, 3, 4);
    const r = '#d8432f'; S(c, r, 1.5, [[89, 35], [95.6, 20], [97.4, 5]], [[106, 35], [99.4, 20], [97.6, 5]]); R(c, r, [91.4, 27.4, 12.2, 1.1], [94.9, 12.6, 5.2, 1.1]); R(c, '#fff', [92.8, 23.8, 9.4, 2.7], [95.2, 10.6, 4.6, 2]); S(c, r, .5, [[91, 31], [102.4, 27.6]], [[104, 31], [92.6, 27.6]], [[95.4, 20.6], [99.6, 17]], [[99.6, 20.6], [95.8, 17]], [[97.5, 6], [97.5, .6]]); S(c, r, .9, [[91, 35], [97.5, 27.6, 104, 35]]);
    R(c, '#7d9a6a', [0, 34.6, 130, 6]); S(c, '#5b3f33', 1.3, [[-1, 6], [12, 5, 25, 10]], [[10, 5.6], [15, 9, 17, 14]]); O(c, '#f6b3c8', [3, 5, 3, 2.3], [9, 7.6, 3, 2.3], [14, 4.4, 2.8, 2.1], [19, 8.6, 3, 2.2], [25, 11, 2.5, 2], [16.6, 14, 2.6, 2], [7, 2.6, 2.6, 1.8]); O(c, '#fff', [4, 4.6, .7], [13.6, 4.2, .7], [19.6, 8.2, .7], [16.4, 13.6, .7]); O(c, '#f9c6d6', [36, 29, .8, .5], [30, 21, .8, .5], [62, 31, .8, .5]); }),
  // 산을 등진 항구의 밤, 삼각형이 포개진 은행 탑, 붉은 돛의 배
  HKG: (c, x, y) => scene(c, x, y, '#141b3a', '#4a4f86', c => { O(c, '#f5e9c4', [112, 7, 3]); O(c, '#1a2242', [113.6, 6.2, 2.6]); c.fillStyle = '#25304f'; c.beginPath(); c.moveTo(0, 22); c.quadraticCurveTo(24, 8, 46, 15); c.quadraticCurveTo(70, 5, 92, 16); c.quadraticCurveTo(112, 11, 130, 20); c.lineTo(130, 34); c.lineTo(0, 34); c.fill();
    const B = (X, t, w, col, n = 3) => { R(c, col, [X, t, w, 34 - t]); win(c, 'rgba(255,221,140,.9)', X, t + 1, w, 33 - t, n, Math.floor((33 - t) / 2.3)); }; B(3, 21, 7, '#3b4a74'); B(11, 17, 6, '#45557f'); B(18, 23, 8, '#35436b'); B(27, 15, 6, '#3f4f7b'); B(74, 18, 7, '#3b4a74'); B(82, 21, 8, '#45557f'); B(104, 19, 7, '#3b4a74'); B(112, 16, 6, '#45557f'); B(119, 22, 9, '#35436b');
    poly(c, '#4a6fa6', [[39, 34], [39, 15], [44, 8], [49, 13], [51, 18], [51, 34]]); S(c, '#dbe9ff', .6, [[39, 34], [39, 15], [44, 8], [49, 13], [51, 18], [51, 34]], [[39, 15], [51, 24], [39, 34]], [[44, 8], [39, 24], [51, 34]], [[49, 13], [39, 15]], [[51, 18], [39, 24]]); S(c, '#dbe9ff', .5, [[43, 9], [43, 2]], [[45, 9], [45, 2]]);
    R(c, '#7f93bd', [60, 9, 9, 25], [61, 6.6, 7, 3], [62.4, 4.4, 4.2, 2.6]); S(c, '#cfdcf5', .4, ...[61.6, 63.4, 65.2, 67].map(X => [[X, 9], [X, 34]])); win(c, 'rgba(255,232,170,.9)', 60, 10, 9, 23, 4, 9); R(c, '#ff4f7a', [93, 24, 2.4, 9]); R(c, '#4fe3ff', [97, 22, 2.4, 11]);
    sea(c, 34, '#1d2850', 'rgba(255,205,120,.55)'); poly(c, '#5a3222', [[88, 36.4], [106, 36.4], [103, 39], [91, 39]]); for (const [X, h] of [[91, 8], [96.6, 12], [102, 8]]) { c.fillStyle = '#c8362f'; c.beginPath(); c.moveTo(X, 36); c.quadraticCurveTo(X - .6, 36 - h * .6, X + .6, 36 - h); c.quadraticCurveTo(X + 5, 36 - h * .6, X + 4.4, 35.4); c.fill(); S(c, '#7c1f1c', .4, [[X, 33.6], [X + 4.4, 33]], [[X, 31], [X + 3.8, 30.6]]); } }),
  // 바닷가의 돌 개선문: 가운데 큰 아치와 네 탑, 앞바다의 나룻배
  MUM: (c, x, y) => scene(c, x, y, '#f2a65e', '#fde3b4', c => { O(c, '#fff1c4', [104, 20, 7]); R(c, '#d9a878', [0, 26, 18, 9], [112, 27, 18, 8]); dome(c, '#c98f63', 9, 26, 5); S(c, '#c98f63', .6, [[9, 17], [9, 14]]);
    const s = '#c79556', d = '#8f6232'; R(c, s, [36, 16, 58, 19]); R(c, '#dcae72', [36, 14.6, 58, 2.2], [52, 11.6, 26, 3.4]); R(c, d, [36, 17.4, 58, .7], [52, 14, 26, .6]); for (const X of [50.6, 75.4]) { R(c, s, [X, 6.6, 4, 28.4]); R(c, '#dcae72', [X - .5, 9.6, 5, 1.1], [X - .5, 15, 5, 1]); dome(c, '#b27d42', X + 2, 6.8, 2.3); S(c, d, .5, [[X + 2, 2.4], [X + 2, .8]]); } for (const X of [36, 90]) { R(c, s, [X, 11.6, 4, 24]); dome(c, '#b27d42', X + 2, 11.8, 2.1); }
    c.fillStyle = '#6a4522'; c.beginPath(); c.moveTo(58, 35); c.lineTo(58, 24); c.quadraticCurveTo(58.4, 19.4, 65, 17.6); c.quadraticCurveTo(71.6, 19.4, 72, 24); c.lineTo(72, 35); c.fill(); c.fillStyle = '#fbd9a0'; c.beginPath(); c.moveTo(60.4, 35); c.lineTo(60.4, 25); c.quadraticCurveTo(60.8, 21.4, 65, 20); c.quadraticCurveTo(69.2, 21.4, 69.6, 25); c.lineTo(69.6, 35); c.fill(); for (const X of [45, 85]) { c.fillStyle = '#7a5229'; c.beginPath(); c.moveTo(X - 3, 35); c.lineTo(X - 3, 27); c.quadraticCurveTo(X, 21.6, X + 3, 27); c.lineTo(X + 3, 35); c.fill(); } win(c, d, 53, 12.2, 24, 1.8, 10, 1);
    sea(c, 35, '#5f8fa3'); S(c, '#5b4a3a', .4, [[20, 8], [22, 7, 23, 8.4]], [[23, 8.4], [24.4, 7, 26, 8]], [[28, 12], [29.6, 11, 30.6, 12.2]], [[30.6, 12.2], [32, 11, 33.4, 12]]); for (const X of [14, 100]) { poly(c, '#7a3b2a', [[X, 36.4], [X + 14, 36.4], [X + 11.6, 38.8], [X + 2.4, 38.8]]); poly(c, '#f6efe0', [[X + 6, 36], [X + 6.6, 28], [X + 12, 35]]); } }),
  // 사막 도시의 초고층: 계단처럼 물러나며 좁아지는 은빛 탑과 긴 첨탑, 바다 위의 돛 모양 호텔, 분수
  DXB: (c, x, y) => scene(c, x, y, '#6f9cc8', '#fbd9a4', c => { O(c, '#fff0c8', [101, 23, 6]); R(c, '#c3a98c', [40, 29, 6, 7], [47, 26, 4, 10], [52, 29, 5, 7], [75, 28, 5, 8], [81, 24.6, 4, 11], [86, 28.6, 6, 7], [94, 30, 8, 6]); R(c, '#a98f76', [81, 24.6, 4, .8], [47, 26, 4, .8]); win(c, '#f6e3c2', 81.2, 26, 3.6, 9, 2, 5); win(c, '#f6e3c2', 47.2, 27.2, 3.6, 8, 2, 4);
    const L = [[0, 2.6, 7], [.7, 7, 11.6], [1.5, 11.6, 16], [2.5, 16, 20.6], [3.6, 20.6, 25.4], [5, 25.4, 30.2], [6.8, 30.2, 35.4]], g = c.createLinearGradient(58, 0, 73, 0); g.addColorStop(0, '#f6fafc'); g.addColorStop(.45, '#c3d3df'); g.addColorStop(1, '#6c8499'); c.fillStyle = g;
    for (const [w, a, b] of L) { c.fillRect(65 - w - .5, a, w + .5, 35.4 - a); c.fillRect(65, a + 2.2, w + .5, 33.2 - a); } // 왼쪽과 오른쪽의 단이 번갈아 물러난다
    S(c, '#dfe9ef', .7, [[65, 4], [65, .2]]); S(c, 'rgba(70,95,118,.55)', .35, ...[-5.6, -4, -2.6, -1.4, 1.4, 2.6, 4, 5.6].map(k => [[65 + k, Math.abs(k) * 4.2 + 9.4], [65 + k, 35.4]])); R(c, 'rgba(70,95,118,.6)', [63, 15.4, 3.6, .5], [62, 20.2, 5.4, .5], [60.9, 25, 7.8, .5], [59.5, 29.8, 10.6, .5]);
    R(c, '#7fb6c9', [0, 31.4, 42, 9]); R(c, 'rgba(255,255,255,.5)', [4, 34, 7, .6], [30, 36, 8, .6]); R(c, '#e6cf9f', [14, 33.6, 20, 1.8]); c.save(); c.translate(7, 13.2); c.scale(.62, .62); c.fillStyle = '#fbfdfe'; c.beginPath(); c.moveTo(20, 34); c.lineTo(20, 9); c.quadraticCurveTo(33.6, 17, 31.6, 34); c.fill(); S(c, '#9db4c2', .45, ...[14, 18, 22, 26, 30].map(Y => [[20.4, Y], [26 + (Y - 14) * .36, Y + .6]])); S(c, '#6d8496', 1, [[20, 34], [20, 5.6]]); S(c, '#6d8496', .6, [[20, 8], [30, 14, 32.4, 34]]); O(c, '#dbe6ec', [25.6, 9.6, 3, .8]); c.restore();
    R(c, '#4f8ea6', [42, 35.4, 88, 5]); S(c, 'rgba(255,255,255,.85)', .5, ...[49, 53, 75, 79].map((X, i) => [[X, 37.6], [X + 1.2, 29 + i % 2 * 2.4, X + 2.4, 37.6]])); S(c, '#7a5a3a', 1, [[112, 36], [113, 30, 111.6, 24]], [[121, 36], [120.4, 31, 121.6, 27]]); S(c, '#3f8a55', 1, ...[[111.6, 24], [121.6, 27]].flatMap(([X, Y]) => [[[X, Y], [X - 3, Y - 2.6, X - 6, Y + 1.4]], [[X, Y], [X + 3, Y - 2.6, X + 6, Y + 1.4]], [[X, Y], [X - 2, Y - 4, X - 4.4, Y - 2.6]], [[X, Y], [X + 2, Y - 4, X + 4.4, Y - 2.6]]])); }),
  // 양파 지붕마다 무늬가 다른 대성당과 붉은 성벽의 별 탑
  MOW: (c, x, y) => scene(c, x, y, '#8fb0d4', '#f3eadf', c => { R(c, '#a8432f', [0, 27, 48, 8], [92, 27, 38, 8]); for (let i = 0; i < 24; i++) { const X = i * 2.2 + (i > 21 ? 40 : 0); R(c, '#a8432f', [X, 25.2, 1.3, 2]); } for (let i = 0; i < 17; i++) R(c, '#a8432f', [93 + i * 2.2, 25.2, 1.3, 2]);
    R(c, '#b54a34', [17, 15, 10, 20], [18.6, 10.6, 6.8, 5]); O(c, '#fbf3dc', [22, 18.6, 2.5]); S(c, '#2e2a26', .5, [[22, 18.6], [22, 17]], [[22, 18.6], [23.2, 19]]); poly(c, '#2f6f5a', [[18.4, 10.6], [22, 2.8], [25.6, 10.6]]); O(c, '#e8323a', [22, 2, 1.3]); R(c, '#f3e6d0', [17, 23, 10, .8], [17, 14.6, 10, .8]);
    R(c, '#b9523a', [50, 24, 38, 11]); R(c, '#f4ead8', [50, 23.6, 38, 1], [50, 29, 38, .7]); for (const X of [53, 60, 67, 74, 81]) { R(c, '#7c2f22', [X, 30.4, 3, 4.6]); O(c, '#7c2f22', [X + 1.5, 30.4, 1.5]); }
    poly(c, '#c0573c', [[64.4, 24], [67.6, 10], [70.4, 10], [73.6, 24]]); S(c, '#f4ead8', .5, [[66, 20], [72, 20]], [[66.8, 16], [71.2, 16]]); const T = (X, t, r, a, b) => { R(c, '#c0573c', [X - r * .7, t, r * 1.4, 24 - t + 1]); R(c, '#f4ead8', [X - r * .8, t, r * 1.6, .9]); c.save(); dome(c, a, X, t, r); c.clip(); for (let k = -3; k < 4; k++) S(c, b, r * .22, [[X + k * r * .55 - r * .5, t + 1], [X + k * r * .55 + r * .4, t - r * 2]]); c.restore(); S(c, '#e2b84a', .6, [[X, t - r * 2], [X, t - r * 2 - 2.6]], [[X - .9, t - r * 2 - 1.7], [X + .9, t - r * 2 - 1.7]]); };
    T(69, 9.8, 2.5, '#e2b84a', '#f8dd8e'); T(54, 20, 3.4, '#2f7a5a', '#f2d777'); T(84, 20, 3.4, '#2f5aa8', '#f4f4f4'); T(61, 16.6, 3.1, '#c23a3a', '#f4f4f4'); T(77, 16.6, 3.1, '#3a8fa8', '#f2d777');
    R(c, '#eef2f5', [0, 35, 130, 5]); O(c, '#3f6b52', [106, 31, 2.4, 5], [112, 32, 2.2, 4.4], [121, 31, 2.4, 5]); O(c, '#fff', ...[[8, 8], [34, 14], [43, 6], [96, 9], [108, 16], [122, 7], [90, 20], [4, 20], [38, 22]].map(p => [...p, .6])); }),
  // 안개 위로 솟은 붉은 현수교
  SFO: (c, x, y) => scene(c, x, y, '#f0a36c', '#fde6c6', c => { O(c, '#fff2cf', [66, 22, 6]); c.fillStyle = '#8e8f86'; c.beginPath(); c.moveTo(78, 32); c.quadraticCurveTo(100, 14, 130, 18); c.lineTo(130, 34); c.lineTo(78, 34); c.fill(); c.fillStyle = '#6f7f62'; c.beginPath(); c.moveTo(0, 20); c.quadraticCurveTo(14, 20, 26, 33); c.lineTo(0, 34); c.fill(); sea(c, 31, '#4f7f9c');
    const r = '#c2412d', T = [33, 95], top = 3.4, deck = 25; const cab = (x0, x1, y0, y1, sag) => { S(c, r, .9, [[x0, y0], [(x0 + x1) / 2, sag, x1, y1]]); for (let k = 1; k < 14; k++) { const q = k / 14, X = x0 + (x1 - x0) * q, Y = (1 - q) ** 2 * y0 + 2 * q * (1 - q) * sag + q * q * y1; S(c, 'rgba(194,65,45,.75)', .3, [[X, Y], [X, deck]]); } };
    cab(T[0], T[1], top, top, 43); cab(-22, T[0], 26, top, 22); cab(T[1], 152, top, 26, 22); R(c, r, [0, deck, 130, 1.7]); R(c, '#8f2c1e', [0, deck + 1.7, 130, .6]);
    for (const X of T) { R(c, r, [X - 2.6, top - .8, 1.7, 31], [X + .9, top - .8, 1.7, 31], [X - 2.6, 6.6, 5.2, 1.2], [X - 2.6, 12, 5.2, 1.2], [X - 2.6, 18, 5.2, 1.2]); R(c, '#a8967f', [X - 4, 33, 8, 2.6]); }
    O(c, 'rgba(255,255,255,.72)', [14, 29, 17, 2.6], [46, 31, 15, 2], [112, 29.4, 19, 2.8], [80, 31.4, 12, 1.7]); S(c, '#5b4a3a', .4, [[56, 9], [57.6, 8, 58.8, 9.4]], [[58.8, 9.4], [60.2, 8, 61.8, 9]]); poly(c, '#fff', [[66, 36.6], [67, 31.4], [71, 36.2]]); poly(c, '#7a3b2a', [[64, 36.8], [72.6, 36.8], [71, 38.4], [65.6, 38.4]]); }),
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
