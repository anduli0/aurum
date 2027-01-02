// AURUM 캐릭터: 파츠 조합식 2등신, 캔버스에 직접 그린다. 발끝 중앙이 (0,0), 위쪽이 음수.
// 큰 머리, 낮게 놓인 큰 눈, 폭신한 머리카락, 갈색 외곽선. 전원 금색 A 배지. 상표 로고는 그리지 않는다.

const GOLD = '#dcb65c', GOLD_D = '#9c7a34', INK = '#3a2519', SHIRT = '#fbf8f1', HY = -29.5;

function shade(hex, k) {
  const n = parseInt(hex.slice(1), 16);
  const f = v => Math.max(0, Math.min(255, Math.round(k < 0 ? v * (1 + k) : v + (255 - v) * k)));
  return `rgb(${f(n >> 16)},${f((n >> 8) & 255)},${f(n & 255)})`;
}
function rr(c, x, y, w, h, r) { c.beginPath(); c.roundRect(x, y, w, h, r); }
function ell(c, x, y, rx, ry, rot = 0) { c.beginPath(); c.ellipse(x, y, rx, ry, rot, 0, Math.PI * 2); }
// 칠하고 같은 색의 짙은 선으로 두른다 (부드러운 외곽선)
function ink(c, fill, k = -0.5, w = 0.9) { c.fillStyle = fill; c.fill(); c.strokeStyle = fill[0] === '#' ? shade(fill, k) : INK; c.lineWidth = w; c.lineJoin = 'round'; c.stroke(); }

// opts: {dir:'front'|'back'|'side', flip, walk:phase|null, sit, type, mood, hold(서류), cup, cheer, t(초)}
export function drawChar(c, look, opts = {}) {
  if (look.smiley && (opts.mood === 'sad' || opts.mood === 'stern')) opts = { ...opts, mood: null }; // 웃상: 힘들어도 찡그리지 않는다
  if (opts.hot && !look.dress) look = { ...look, suit: '#f1ede4', vest: false, pattern: 'plain' }; // 더운 날 출퇴근: 재킷을 벗고 셔츠 차림
  const dir = opts.dir || 'front', walking = opts.walk != null, ph = opts.walk || 0, t = opts.t || 0;
  const side = dir === 'side', back = dir === 'back';
  const breathe = walking ? 0 : Math.sin(t * 2.2 + (look.h || 1) * 40) * 0.35;
  const bob = walking ? Math.abs(Math.sin(ph * 2)) * 2 : opts.cheer ? Math.abs(Math.sin(t * 7)) * 3 : 0;
  c.save();
  if (opts.flip) c.scale(-1, 1);
  c.fillStyle = 'rgba(30,18,8,.2)'; ell(c, 0, 0, 10.5, 2.8); c.fill();
  const k = look.h || 1; c.scale(k * (look.slim ? .87 : 1), k * (look.slim ? 1.03 : 1)); // slim: 몸도 얼굴도 가늘게
  c.translate(0, -bob + (opts.sit ? 5 : 0));
  if (!opts.sit) legs(c, look, side, walking, ph);
  c.save(); c.translate(0, breathe);
  const tilt = walking ? Math.sin(ph * 2) * 0.03 : 0;
  c.save(); c.translate(0, -17); c.rotate(tilt); c.translate(0, 17); hairBack(c, look, dir, ph, walking); c.restore();
  const p = pose(opts, walking, ph, t);
  if (!p.front) arms(c, look, side, p);
  torso(c, look, side, back);
  if (opts.coat && !opts.sit) overcoat(c, look, side, back); // 추운 날 바깥: 긴 외투
  if (opts.scarf && !back) { c.fillStyle = look.tie; ell(c, 0, -19.2, 6.6, 2.1); c.fill(); c.fillRect(side ? 2 : 2.6, -19, 2.6, 6); } // 아주 추운 날: 목도리
  if (p.front && back) arms(c, look, side, p);
  c.save(); c.translate(0, -17); c.rotate(tilt); c.translate(0, 17);
  head(c, look, dir, opts.mood, t); c.restore();
  if (p.front && !back) arms(c, look, side, p);
  if (side && !p.front) sideArm(c, look, p);
  c.restore();
  if (opts.bag) bag(c, look, side, back); // 출퇴근 가방 (상표 로고 없이 명품 실루엣만)
  if (opts.umbrella) umbrella(c, look, opts.umbrella); // 비·눈 오는 날 출퇴근: 우산
  c.restore();
}

// 가방: 남성은 주로 가죽 백팩, 여성은 주로 핸드백. 사규에 따라 상표 로고·모노그램은 그리지 않는다
const LEATHER = ['#5a3420', '#1c1a1a', '#8a5a2b', '#c9a27a', '#6b1f2a', '#e8dcc8', '#2f3b33'];
function bagKind(L) {
  if (L.bag === 'eco') return 'tote'; // 에코백 (천 가방)
  const k = Math.round((L.h || 1) * 1000 + L.suit.charCodeAt(3) + L.hair.charCodeAt(2)) % 10;
  return L.g === 'm' ? (k < 7 ? 'backpack' : 'brief') : (k < 5 ? 'top' : k < 8 ? 'chain' : 'tote');
}
// AURUM 하우스 모노그램: 브라운 캔버스에 금색 A 무늬 (회사 자체 패턴. 다른 브랜드 로고는 쓰지 않는다)
const MONO = '#6b4a2a';
function monogram(c, x, y, w, h) {
  c.save(); c.beginPath(); c.rect(x, y, w, h); c.clip(); c.strokeStyle = 'rgba(226,194,122,.85)'; c.lineWidth = .45;
  for (let j = 0; j < h + 2; j += 2.6) for (let i = (j / 2.6) % 2 ? 1.3 : 0; i < w + 2; i += 2.6) { c.beginPath(); c.moveTo(x + i - .7, y + j + .8); c.lineTo(x + i, y + j - .6); c.lineTo(x + i + .7, y + j + .8); c.stroke(); }
  c.restore();
}
function bag(c, L, side, back) {
  const mono = L.bag !== 'eco' && Math.round((L.h || 1) * 500 + L.hair.charCodeAt(3)) % 3 === 0; // 셋 중 하나는 하우스 모노그램 캔버스
  const kind = bagKind(L), col = L.bag === 'eco' ? '#e6dcc6' : mono ? MONO : LEATHER[Math.round((L.h || 1) * 77 + L.skin.charCodeAt(4)) % LEATHER.length], dk = shade(col, -0.4);
  if (kind === 'backpack') { // 등에 멘 가죽 백팩
    if (!back && !side) { c.strokeStyle = dk; c.lineWidth = 1.2; c.beginPath(); c.moveTo(-5.4, -19); c.lineTo(-5.8, -10); c.moveTo(5.4, -19); c.lineTo(5.8, -10); c.stroke(); return; }
    const x = side ? -8.5 : -6.5; rr(c, x, -19.5, side ? 6 : 13, 13, 2.6); ink(c, col, -0.45, .8); if (mono) monogram(c, x, -19.5, side ? 6 : 13, 13);
    c.fillStyle = shade(col, -0.2); rr(c, x + 1, -13, side ? 4 : 11, 5, 1.6); c.fill(); c.fillStyle = '#d6b86f'; c.fillRect(x + (side ? 2 : 5.4), -15.2, 2, 1.2); return;
  }
  const hx = side ? 6.5 : 9.5, hy = -9.5; // 손에 든 가방
  if (kind === 'brief') { rr(c, hx - 4, hy, 10, 7, 1.2); ink(c, col, -0.45, .8); c.strokeStyle = dk; c.lineWidth = .9; c.beginPath(); c.arc(hx + 1, hy, 2, Math.PI, 0); c.stroke(); c.fillStyle = '#d6b86f'; c.fillRect(hx, hy + 2.6, 2, 1); return; }
  if (kind === 'top') { // 탑핸들 백: 사다리꼴 몸판, 덮개, 작은 금속 잠금
    c.beginPath(); c.moveTo(hx - 3.6, hy + 1); c.lineTo(hx + 4.6, hy + 1); c.lineTo(hx + 5.6, hy + 7.6); c.lineTo(hx - 4.6, hy + 7.6); c.closePath(); ink(c, col, -0.45, .8); if (mono) monogram(c, hx - 4.6, hy + 1, 10.2, 6.6);
    c.strokeStyle = dk; c.lineWidth = 1; c.beginPath(); c.arc(hx + .5, hy + 1, 2.6, Math.PI, 0); c.stroke();
    c.fillStyle = shade(col, -0.15); c.beginPath(); c.moveTo(hx - 3.6, hy + 1); c.lineTo(hx + 4.6, hy + 1); c.lineTo(hx + 3.6, hy + 3.6); c.lineTo(hx - 2.6, hy + 3.6); c.closePath(); c.fill();
    c.fillStyle = '#d6b86f'; c.fillRect(hx, hy + 3.2, 1.4, 1.4); return;
  }
  if (kind === 'chain') { // 퀼팅 체인 숄더백: 금색 체인 끈과 마름모 퀼팅
    c.strokeStyle = '#d6b86f'; c.lineWidth = .7; c.beginPath(); c.moveTo(side ? 2 : 5, -19); c.lineTo(hx + 1, hy + 2); c.stroke();
    rr(c, hx - 3.4, hy + 2, 8.6, 5.6, 1); ink(c, col, -0.45, .8);
    c.save(); c.clip(); c.strokeStyle = 'rgba(255,255,255,.28)'; c.lineWidth = .4; c.beginPath(); for (let k = -8; k < 10; k += 2.4) { c.moveTo(hx - 4 + k, hy + 2); c.lineTo(hx + 1.6 + k, hy + 8); c.moveTo(hx + 1.6 + k, hy + 2); c.lineTo(hx - 4 + k, hy + 8); } c.stroke(); c.restore();
    c.fillStyle = '#d6b86f'; c.fillRect(hx + .2, hy + 3.8, 1.6, 1.2); return;
  }
  rr(c, hx - 4, hy + 1, 10, 8, 1.4); ink(c, col, -0.45, .8); if (mono) { monogram(c, hx - 4, hy + 1, 10, 8); c.fillStyle = '#d6b86f'; c.fillRect(hx - 4, hy + 4.4, 10, .8); } c.strokeStyle = dk; c.lineWidth = .8; c.beginPath(); c.moveTo(hx - 2, hy + 1); c.lineTo(hx - 1, hy - 3); c.lineTo(hx + 3, hy - 3); c.lineTo(hx + 4, hy + 1); c.stroke(); // 토트
}

const COATS = ['#2b2f36', '#5a4636', '#b8895a', '#3a3f4a', '#6b2e35'];
function overcoat(c, L, side, back) {
  const col = COATS[Math.round((L.h || 1) * 100) % COATS.length], w = side ? 7 : 9;
  c.beginPath(); c.moveTo(-w + 1.4, -19.6); c.quadraticCurveTo(0, -21, w - 1.4, -19.6); c.lineTo(w + 1, -3.4); c.quadraticCurveTo(0, -2.2, -w - 1, -3.4); c.closePath();
  ink(c, col, -0.45, 0.9);
  if (!back) { c.strokeStyle = shade(col, -0.4); c.lineWidth = .7; c.beginPath(); c.moveTo(0, -18); c.lineTo(0, -3.6); c.moveTo(-4, -19.4); c.lineTo(-0.6, -13); c.moveTo(4, -19.4); c.lineTo(0.6, -13); c.stroke();
    c.fillStyle = shade(col, 0.3); for (const y of [-14, -10, -6]) { ell(c, -1.4, y, .55, .55); c.fill(); } }
}
function umbrella(c, L, kind) {
  const col = kind === 'snow' ? '#2f3b55' : ['#1f2a44', '#7a2a2f', '#2f5a3f', '#17181c'][Math.round((L.h || 1) * 50) % 4];
  c.strokeStyle = '#3a2a1c'; c.lineWidth = 1; c.beginPath(); c.moveTo(4.5, -14); c.lineTo(4.5, -44); c.stroke();
  c.beginPath(); c.moveTo(-13, -40); c.quadraticCurveTo(4.5, -58, 22, -40); c.closePath(); ink(c, col, -0.35, 0.8);
  c.strokeStyle = 'rgba(255,255,255,.25)'; c.lineWidth = .6; c.beginPath(); c.moveTo(4.5, -50); c.lineTo(-5, -40.5); c.moveTo(4.5, -50); c.lineTo(14, -40.5); c.stroke();
}

function legs(c, L, side, walking, ph) {
  const sw = walking ? Math.sin(ph * 2) : 0, pants = L.bottom === 'pants';
  const leg = (x, dy, dx) => {
    rr(c, x - 2.7 + dx, -8.5, 5.4, 7.2 - dy, 2); ink(c, pants ? (L.pants || shadeHex(L.suit, -0.14)) : L.skin, -0.4, 0.7);
    if (side) { rr(c, x - 3 + dx, -3.4 - dy, 7.6, 3.8, 1.9); } else { ell(c, x + dx, -1.6 - dy, 3.7, 2.3); }
    ink(c, L.shoes, -0.5, 0.7);
    if (L.sneaker) { c.fillStyle = '#c9c4b8'; c.fillRect(x + dx - 3, -1.2 - dy, 6, .8); } // 스니커즈 밑창
    else { c.strokeStyle = GOLD; c.lineWidth = 1; c.beginPath(); // 홀스빗 금장
      c.moveTo(x + dx + (side ? 0.6 : -1.5), -2.8 - dy); c.lineTo(x + dx + (side ? 3.4 : 1.5), -2.8 - dy); c.stroke(); }
  };
  if (side) { leg(0, Math.max(0, -sw) * 1.6, -sw * 3.4); leg(0, Math.max(0, sw) * 1.6, sw * 3.4); }
  else { leg(-3.5, Math.max(0, sw) * 2.2, 0); leg(3.5, Math.max(0, -sw) * 2.2, 0); }
  if (!pants) { // 스커트
    c.beginPath(); c.moveTo(-6, -11); c.lineTo(6, -11); c.quadraticCurveTo(8.6, -8, 8.4, -5.2); c.quadraticCurveTo(0, -3.8, -8.4, -5.2); c.quadraticCurveTo(-8.6, -8, -6, -11); c.closePath();
    ink(c, shadeHex(L.suit, -0.08), -0.4, 0.8);
  }
}
const hexCache = new Map();
function shadeHex(hex, k) {
  const key = hex + k; if (hexCache.has(key)) return hexCache.get(key);
  const v = '#' + shade(hex, k).match(/\d+/g).map(n => (+n).toString(16).padStart(2, '0')).join('');
  hexCache.set(key, v); return v;
}

function torso(c, L, side, back) {
  const w = side ? 6.4 : 8;
  c.beginPath(); c.moveTo(-w + 1.6, -19); c.quadraticCurveTo(0, -20.6, w - 1.6, -19); c.quadraticCurveTo(w + 0.8, -14, w, -8.2); c.quadraticCurveTo(0, -6.4, -w, -8.2); c.quadraticCurveTo(-w - 0.8, -14, -w + 1.6, -19); c.closePath();
  ink(c, L.suit, -0.45, 0.9);
  if (L.pattern !== 'plain') { // 핀스트라이프, 체크
    c.save(); c.clip(); c.strokeStyle = 'rgba(255,255,255,.2)'; c.lineWidth = 0.4; c.beginPath();
    for (let x = -7; x <= 7; x += 2.2) { c.moveTo(x, -20); c.lineTo(x, -6); }
    if (L.pattern === 'check') for (let y = -19; y < -6; y += 2.6) { c.moveTo(-9, y); c.lineTo(9, y); }
    c.stroke(); c.restore();
  }
  if (back) return;
  const m = L.g === 'm', o = side ? 2.6 : 0, a = L.acc || [];
  if (L.dress && L.dress !== 'suit') return casualTop(c, L, o, side); // 연구소 복장
  const inner = m ? SHIRT : (parseInt(L.suit.slice(1, 3), 16) > 200 ? '#4a3a34' : SHIRT);
  c.beginPath(); c.moveTo(o - 3.6, -19.6); c.lineTo(o + 3.6, -19.6); c.lineTo(o, -11.8); c.closePath(); c.fillStyle = inner; c.fill();
  if (L.vest) { c.beginPath(); c.moveTo(o - 2.4, -16.4); c.lineTo(o, -13.8); c.lineTo(o + 2.4, -16.4); c.lineTo(o + 1.4, -10.8); c.lineTo(o - 1.4, -10.8); c.closePath(); c.fillStyle = shade(L.suit, 0.22); c.fill(); }
  c.strokeStyle = shade(L.suit, -0.4); c.lineWidth = 0.8; c.beginPath(); c.moveTo(o - 3.9, -19.4); c.lineTo(o - 0.2, -11.6); c.moveTo(o + 3.9, -19.4); c.lineTo(o + 0.2, -11.6); c.stroke();
  if (L.tie_kind === 'bow' || L.tie_kind === 'ribbon') {
    c.fillStyle = L.tie; c.beginPath(); c.moveTo(o, -17.6); c.lineTo(o - 3.4, -19.3); c.lineTo(o - 3.2, -15.9); c.closePath(); c.moveTo(o, -17.6); c.lineTo(o + 3.4, -19.3); c.lineTo(o + 3.2, -15.9); c.closePath(); c.fill();
    c.fillStyle = shade(L.tie, -0.25); ell(c, o, -17.6, 0.9, 0.9); c.fill();
  } else if (m && L.tie_kind !== 'none') { // 더운 도시 지사는 넥타이 없이
    c.fillStyle = L.tie; c.beginPath(); c.moveTo(o - 1.1, -18.4); c.lineTo(o + 1.1, -18.4); c.lineTo(o + 1.6, -13.2); c.lineTo(o, -11.6); c.lineTo(o - 1.6, -13.2); c.closePath(); c.fill();
    c.fillStyle = shade(L.tie, -0.25); rr(c, o - 1.2, -18.8, 2.4, 1.6, 0.6); c.fill();
  }
  if (a.includes('scarf')) { c.fillStyle = L.tie; ell(c, o + 1.8, -17.6, 2.4, 1.6, 0.4); c.fill(); c.beginPath(); c.moveTo(o + 1.6, -17); c.lineTo(o + 4.4, -12.8); c.lineTo(o + 1.8, -13.2); c.closePath(); c.fill(); }
  if (a.includes('pearls')) { c.fillStyle = '#fffaf0'; for (let i = -3; i <= 3; i++) { ell(c, o + i * 1.15, -17.4 - Math.abs(i) * 0.35, 0.66, 0.66); c.fill(); } }
  if (a.includes('square')) { c.fillStyle = SHIRT; c.beginPath(); c.moveTo(-6.4, -14.2); c.lineTo(-3.8, -14.2); c.lineTo(-5.4, -16); c.closePath(); c.fill(); }
  if (a.includes('brooch')) { c.fillStyle = '#e8909c'; ell(c, -5, -15.4, 1.2, 1.2); c.fill(); }
  // 금색 A 배지: 전 직원 패용
  const bx = side ? 5 : 5.1;
  c.fillStyle = GOLD; c.strokeStyle = '#fff3c4'; c.lineWidth = 0.35; ell(c, bx, -15.2, 1.55, 1.55); c.fill(); c.stroke();
  c.strokeStyle = '#6d4d14'; c.lineWidth = 0.42; c.beginPath(); c.moveTo(bx - 0.7, -14.5); c.lineTo(bx, -16.1); c.lineTo(bx + 0.7, -14.5); c.moveTo(bx - 0.4, -15); c.lineTo(bx + 0.4, -15); c.stroke();
}

// 연구소 복장: 니트(라운드넥과 셔츠 깃), 카디건(앞트임과 단추), 셔츠(깃과 단추 줄)
function casualTop(c, L, o, side) {
  const dk = shade(L.suit, -0.35);
  if (L.dress === 'knit') {
    c.fillStyle = SHIRT; c.beginPath(); c.moveTo(o - 2.6, -19.6); c.lineTo(o, -17.2); c.lineTo(o + 2.6, -19.6); c.closePath(); c.fill(); // 셔츠 깃
    c.strokeStyle = dk; c.lineWidth = 0.9; c.beginPath(); c.moveTo(o - 3.4, -19.5); c.quadraticCurveTo(o, -16.6, o + 3.4, -19.5); c.stroke(); // 라운드넥
    c.lineWidth = 0.45; c.beginPath(); for (let x = -6; x <= 6; x += 1.6) { c.moveTo(x, -9.6); c.lineTo(x, -8.2); } c.stroke(); // 밑단 골지
  } else if (L.dress === 'cardigan') {
    c.fillStyle = L.g === 'm' ? '#f1ede4' : '#f7efe9'; c.beginPath(); c.moveTo(o - 2.2, -19.6); c.lineTo(o + 2.2, -19.6); c.lineTo(o + 1.6, -8.6); c.lineTo(o - 1.6, -8.6); c.closePath(); c.fill(); // 안에 입은 티
    c.strokeStyle = dk; c.lineWidth = 0.7; c.beginPath(); c.moveTo(o - 2.2, -19.6); c.lineTo(o - 1.6, -8.6); c.moveTo(o + 2.2, -19.6); c.lineTo(o + 1.6, -8.6); c.stroke();
    c.fillStyle = shade(L.suit, 0.35); for (let y = -16.5; y < -9; y += 2.6) { ell(c, o - 2.4, y, 0.5, 0.5); c.fill(); }
  } else { // 셔츠: 깃과 단추 줄, 넥타이 없음
    c.fillStyle = shade(L.suit, 0.18); c.beginPath(); c.moveTo(o - 3.6, -19.6); c.lineTo(o, -17.4); c.lineTo(o - 1.4, -15.8); c.closePath(); c.moveTo(o + 3.6, -19.6); c.lineTo(o, -17.4); c.lineTo(o + 1.4, -15.8); c.closePath(); c.fill();
    c.strokeStyle = dk; c.lineWidth = 0.5; c.beginPath(); c.moveTo(o, -17.2); c.lineTo(o, -8.6); c.stroke();
    c.fillStyle = dk; for (let y = -15.5; y < -9; y += 2.4) { ell(c, o + 0.6, y, 0.35, 0.35); c.fill(); }
  }
  // 금색 A 배지는 연구소도 단다
  const bx = side ? 5 : 5.1;
  c.fillStyle = GOLD; ell(c, bx, -15.2, 1.4, 1.4); c.fill();
}

// 팔: 어깨에서 손까지 한 번에 굵은 선으로 긋는다 (말랑한 팔)
function pose(o, walking, ph, t) {
  if (o.cheer) { const k = Math.sin(t * 9) * 1.4; return { l: [-12.5, -29 + k], r: [12.5, -29 - k] }; }
  if (o.type) { const k = Math.sin(t * 13); return { front: true, l: [-3.6, -9.6 - Math.max(0, k)], r: [3.6, -9.6 - Math.max(0, -k)] }; }
  if (o.lap) { const k = Math.sin(t * 11); return { front: true, lap: true, l: [-4, -9.4 - Math.max(0, k) * .8], r: [4, -9.4 - Math.max(0, -k) * .8] }; }
  if (o.hold) return { front: true, paper: true, l: [-4.6, -11.4], r: [4.6, -11.4] };
  if (o.cup) { const sip = Math.sin(t * 0.9) > 0.75; return { front: true, cup: true, l: [-8.6, -9], r: sip ? [4.2, -19] : [5.4, -13] }; }
  if (o.point) return { l: [-9, -8.8], r: [13, -20 + Math.sin(t * 3) * 1.2] };
  if (o.talk) { const k = Math.sin(t * 4); return { l: [-9.6, -10 - Math.max(0, k) * 3], r: [9.6, -10 - Math.max(0, -k) * 3] }; }
  const s = walking ? Math.sin(ph * 2) : 0;
  return { l: [-9.4, -8.8 - s * 1.6], r: [9.4, -8.8 + s * 1.6], swing: s };
}
function limb(c, L, x0, y0, [x1, y1], watch) {
  const mx = (x0 + x1) / 2 + Math.sign(x0 || 1) * 1.2, my = (y0 + y1) / 2 + 0.8;
  c.lineCap = 'round';
  for (const [w, col] of [[5.6, shade(L.suit, -0.45)], [4.2, shade(L.suit, -0.05)]]) { c.strokeStyle = col; c.lineWidth = w; c.beginPath(); c.moveTo(x0, y0); c.quadraticCurveTo(mx, my, x1, y1); c.stroke(); }
  if (watch) { c.strokeStyle = GOLD; c.lineWidth = 1.4; c.beginPath(); c.moveTo(x1 - 1.7, y1 - 1.5); c.lineTo(x1 + 1.7, y1 - 1.5); c.stroke(); }
  ell(c, x1, y1 + 0.6, 2.2, 2.2); ink(c, L.skin, -0.35, 0.7);
  c.lineCap = 'butt';
}
function arms(c, L, side, p) {
  const w = (L.acc || []).includes('watch');
  if (side && !p.front) { limb(c, L, -1, -16.4, [(p.swing ?? 0) * -5 - 1, p.l[1]], false); return; }
  if (p.paper) { c.save(); c.translate(0, -13); c.rotate(-0.06); rr(c, -5, -5.4, 10, 8, 0.8); ink(c, '#fffdf7', -0.35, 0.6); c.fillStyle = '#cbbfa8'; for (let i = 0; i < 3; i++) c.fillRect(-3.4, -3.8 + i * 1.9, 6.8 - i * 1.6, 0.7); c.restore(); }
  if (p.cup) { rr(c, p.r[0] - 0.6, p.r[1] - 3.8, 5, 5.4, 1.2); ink(c, '#fffdf7', -0.35, 0.6); c.fillStyle = GOLD; c.fillRect(p.r[0] - 0.2, p.r[1] - 1.6, 4.2, 1); }
  limb(c, L, -6.6, -16.6, p.l, w); limb(c, L, 6.6, -16.6, p.r, false);
}
function sideArm(c, L, p) { limb(c, L, 0.5, -16.4, p.cheerR || (p.swing != null ? [p.swing * 5 + 0.5, p.r[1]] : [p.r[0] * 0.8, p.r[1]]), (L.acc || []).includes('watch')); }

function head(c, L, dir, mood, t) {
  const side = dir === 'side', back = dir === 'back', rx = L.slim ? 12.9 : L.face === 'long' ? 13.2 : 14.2, ry = L.slim ? 12.5 : L.face === 'long' ? 13 : 12.4; // slim: 볼살이 적은 갸름한 얼굴
  if (!back && !L.fore) for (const x of side ? [-rx + 5] : [-rx, rx]) { ell(c, x, HY + 3, 2.4, 2.8); ink(c, L.skin, -0.35, 0.8); }
  // 볼이 아래쪽에서 통통한 얼굴
  c.beginPath(); c.moveTo(-rx, HY + 1); c.bezierCurveTo(-rx, HY - ry * 1.3, rx, HY - ry * 1.3, rx, HY + 1);
  c.bezierCurveTo(rx + 0.4, HY + ry * 0.78, rx * 0.5, HY + ry, 0, HY + ry); c.bezierCurveTo(-rx * 0.5, HY + ry, -rx - 0.4, HY + ry * 0.78, -rx, HY + 1); c.closePath();
  ink(c, L.skin, -0.4, 1);
  if (!back) face(c, L, side ? 4 : 0, side, mood, t);
  hairFront(c, L, dir);
  if (!back) extras(c, L, side ? 4 : 0, side);
}

// 눈은 사람마다 다르다: 크기, 폭, 눈꺼풀(쌍꺼풀·홑꺼풀·처진 눈꺼풀), 눈 사이, 빛 반사. 초롱초롱한 반사는 일부만
const EV = new Map();
function eyeVar(L) {
  const key = L.hair + L.suit + L.skin + (L.h || 1) + L.eye + L.style;
  if (EV.has(key)) return EV.get(key);
  let n = 0; for (let i = 0; i < key.length; i++) n = (n * 31 + key.charCodeAt(i)) >>> 0;
  const f = k => ((n >>> k) % 1000) / 1000;
  const v = { h: 2.3 + f(0) * 1.5, w: 2.2 + f(3) * 0.8, gap: 5.0 + f(6) * 1.1, lid: ['double', 'single', 'single', 'heavy', 'double'][n % 5],
    hi: L.eye === 'sparkle' ? 2 : f(9) < 0.45 ? 0 : f(9) < 0.85 ? 1 : 2, iris: 0.55 + f(12) * 0.35 };
  if (L.eye === 'sharp') { v.h = Math.min(v.h, 2.7); v.lid = 'single'; }
  if (L.eye === 'droopy') v.lid = 'heavy';
  EV.set(key, v); return v;
}

function face(c, L, o, side, mood, t) {
  const E = eyeVar(L), y = HY + 3.4, xs = [o - E.gap, o + E.gap], col = L.eyes || '#3a2a20';
  // 볼터치
  c.globalAlpha = 0.55; c.fillStyle = L.blush || '#f4a39a'; xs.forEach((x, i) => { ell(c, x + (i ? 2.6 : -2.6) * (side && i ? 0.4 : 1), y + 4.3, 2.6, 1.5); c.fill(); }); c.globalAlpha = 1;
  if (L.freckles) { c.fillStyle = shade(L.skin, -0.28); for (const x of xs) for (const [dx, dy] of [[-1.4, 4], [0, 4.7], [1.4, 4]]) { ell(c, x + dx, y + dy, 0.35, 0.35); c.fill(); } }
  const blink = Math.sin(t * 0.9 + (L.h || 1) * 91) > 0.985;
  xs.forEach((x, i) => {
    const sq = side && i ? 0.82 : 1, out = i ? 1 : -1;
    if (blink || mood === 'smile' || (L.eye === 'smile' && !mood)) { // 웃는 눈
      c.strokeStyle = INK; c.lineWidth = 1.3; c.lineCap = 'round'; c.beginPath(); c.arc(x, y + 1.6, 2.5 * sq, Math.PI * 1.12, Math.PI * 1.88); c.stroke(); c.lineCap = 'butt'; return;
    }
    const h = E.h, w = E.w * sq;
    c.fillStyle = INK; ell(c, x, y, w, h); c.fill();
    c.save(); ell(c, x, y, w * 0.86, h * 0.88); c.clip();
    c.fillStyle = col; c.fillRect(x - 4, y + h * (0.7 - E.iris), 8, 5); c.fillStyle = shade(col, 0.4); ell(c, x, y + h * 0.75, w * 0.8, h * 0.45); c.fill(); c.restore();
    c.fillStyle = '#fff';
    if (E.hi >= 1) { ell(c, x - 0.8 * sq, y - h * 0.38, 0.75 * sq * (E.hi === 2 ? 1.45 : 1), 0.85 * (E.hi === 2 ? 1.5 : 1)); c.fill(); }
    if (E.hi === 2) { ell(c, x + 1 * sq, y + h * 0.35, 0.5, 0.55); c.fill(); }
    if (E.lid === 'heavy') { c.fillStyle = shade(L.skin, -0.06); c.beginPath(); c.ellipse(x, y - h * 0.55, w * 1.08, h * 0.55, 0, Math.PI, 0); c.fill(); } // 처진 눈꺼풀이 위를 덮는다
    c.strokeStyle = INK; c.lineWidth = 1.1; c.beginPath(); // 윗눈꺼풀
    const tilt = L.eye === 'droopy' ? 0.9 : L.eye === 'sharp' ? -0.9 : 0;
    c.moveTo(x - out * w, y - h * 0.62 - tilt * 0.4); c.quadraticCurveTo(x, y - h - 0.7, x + out * (w + 0.4), y - h * 0.5 + tilt); c.stroke();
    if (E.lid === 'double') { c.lineWidth = 0.45; c.strokeStyle = shade(L.skin, -0.35); c.beginPath(); c.moveTo(x - out * w * 0.7, y - h - 0.6); c.quadraticCurveTo(x, y - h - 1.6, x + out * w * 0.9, y - h - 0.4); c.stroke(); c.strokeStyle = INK; } // 쌍꺼풀 주름
    if (L.g === 'f' && E.lid !== 'single') { c.lineWidth = 0.9; c.beginPath(); c.moveTo(x + out * w * 0.95, y - h * 0.55 + tilt); c.lineTo(x + out * (w + 1.5), y - h * 0.8 + tilt); c.stroke(); }
  });
  // 눈썹
  c.strokeStyle = shade(L.hair, -0.15); c.lineWidth = L.brow === 'thick' ? 1.5 : 0.95; c.lineCap = 'round';
  xs.forEach((x, i) => {
    const out = i ? 1 : -1, inn = mood === 'stern' ? 1.4 : mood === 'sad' || L.brow === 'worried' ? -0.9 : 0.1;
    c.beginPath(); c.moveTo(x - out * 1.9, y - 5.6 + inn); c.quadraticCurveTo(x, y - 6.4 - (L.brow === 'arched' ? 0.8 : 0), x + out * 1.9, y - 5.5 - inn * 0.5); c.stroke();
  });
  // 입
  const my = y + 5.2; c.strokeStyle = '#8a4034'; c.lineWidth = 1; c.beginPath();
  if (mood === 'sad') { c.arc(o, my + 2.2, 1.7, 1.2 * Math.PI, 1.8 * Math.PI); c.stroke(); }
  else if (mood === 'stern') { c.moveTo(o - 1.5, my + 0.7); c.lineTo(o + 1.5, my + 0.4); c.stroke(); }
  else if (mood === 'talk') { const k = Math.abs(Math.sin(t * 9)); ell(c, o, my + 0.6, 1.5, 0.6 + k * 1.3); c.fillStyle = '#8a3530'; c.fill(); }
  else if (mood === 'smile' || L.mouth === 'open') { c.moveTo(o - 2.2, my - 0.4); c.quadraticCurveTo(o, my + 3.6, o + 2.2, my - 0.4); c.closePath(); c.fillStyle = '#9c3f3a'; c.fill(); c.fillStyle = '#f08c8c'; ell(c, o, my + 1.1, 1, 0.5); c.fill(); }
  else if (L.mouth === 'cat') { c.moveTo(o - 2.2, my); c.quadraticCurveTo(o - 1.1, my + 1.5, o, my); c.quadraticCurveTo(o + 1.1, my + 1.5, o + 2.2, my); c.stroke(); }
  else if (L.mouth === 'small') { c.moveTo(o - 0.8, my + 0.4); c.lineTo(o + 0.8, my + 0.4); c.stroke(); }
  else { c.arc(o, my - 0.6, 1.9, 0.18 * Math.PI, 0.82 * Math.PI); c.stroke(); }
  c.lineCap = 'butt';
  if (L.mole) { c.fillStyle = '#5a3426'; ell(c, o + 7.4, y + 5.6, 0.5, 0.5); c.fill(); }
  // 수염
  if (L.beard === 'mustache') { c.strokeStyle = L.hair; c.lineWidth = 1.7; c.lineCap = 'round'; c.beginPath(); c.moveTo(o - 3, y + 4.6); c.quadraticCurveTo(o - 1.4, y + 3.2, o, y + 4); c.quadraticCurveTo(o + 1.4, y + 3.2, o + 3, y + 4.6); c.stroke(); c.lineCap = 'butt'; }
  if (L.beard === 'goatee') { c.fillStyle = L.hair; ell(c, o, HY + 11.4, 2.4, 1.5); c.fill(); }
  if (L.beard === 'stubble') { c.globalAlpha = 0.16; c.fillStyle = L.hair; ell(c, o, HY + 9, 8.6, 3.4); c.fill(); c.globalAlpha = 1; }
}

// 머리 앞쪽: 정수리 곡선 + 앞머리 뭉치 점들. [x, 끝점 y] 를 오른쪽에서 왼쪽으로
const BANGS = {
  short: [[10, -1], [4, -3], [-2, -1.5], [-8, -3]], side: [[11, -2], [5, -5], [-3, -1], [-9, 1]], slick: [[9, -8], [0, -9], [-9, -8]],
  crop: [[11, -4], [5, -4.5], [0, -4], [-5, -4.5], [-11, -4]], comma: [[10, 0], [5, -6], [0, -7], [-5, 0.5], [-9, -1]], quiff: [[10, -6], [3, -9], [-4, -8], [-10, -5]],
  mop: [[11, 0.5], [6, -0.5], [1, 0.8], [-4, -0.4], [-9, 0.8]], wavy: [[10, -2], [5, -0.5], [0, -3], [-5, -0.8], [-10, -2.5]], curly: [[11, -3], [6, -2], [1, -3], [-4, -2], [-9, -3]],
  pixie: [[11, -1], [6, -4], [0, -1.5], [-6, 0], [-10, 1.5]], bob: [[10, -0.5], [5, -0.6], [0, -0.5], [-5, -0.6], [-10, -0.5]], long: [[11, 1], [6, -4], [1, -7], [-4, -4], [-10, 1]],
  hime: [[10, -0.8], [5, -0.8], [0, -0.8], [-5, -0.8], [-10, -0.8]], pony: [[11, 0.5], [6, -3], [1, -1], [-4, -3], [-10, 0.5]], bun: [[11, -2], [5, -6], [0, -7.5], [-5, -6], [-11, -2]],
  wave: [[11, 1.5], [6, -3], [0, -6], [-5, -1], [-10, 1.5]], twin: [[11, 0], [6, -1.6], [1, 0], [-4, -1.6], [-10, 0]], half: [[11, 0.5], [6, -4], [0, -1.8], [-6, -4], [-10, 0.5]], curl: [[10, -1], [5, 0.4], [0, -1.4], [-5, 0.4], [-10, -1]],
};
const LONG = ['long', 'wave', 'hime', 'half', 'curl'];

// 중단발(fore): 가르마에서 양쪽으로 부드럽게 넘긴 앞머리로 이마가 보이고, 옆머리가 귀를 덮고 턱 아래에서 안으로 살짝 말린다
function lobBack(c, L, side) {
  const r = side ? 7 : 15.6;
  c.beginPath(); c.moveTo(-15.2, HY - 2); c.bezierCurveTo(-15.8, HY + 5, -15, HY + 11, -11, HY + 12.6);
  c.quadraticCurveTo((r - 11.5) / 2, HY + 13.4, side ? 3 : 11, HY + 12.6); c.bezierCurveTo(side ? 7 : 15, HY + 11, side ? 8 : 15.8, HY + 5, side ? 8 : 15.2, HY - 2); c.closePath(); ink(c, L.hair, -0.5, 1);
}
function lobFront(c, L, dir) {
  const H = L.hair, top = HY - 17.6;
  c.beginPath();
  if (dir === 'back') { c.moveTo(-14.6, HY + 9); c.bezierCurveTo(-15.8, HY - 4, -15.6, top, 0, top + .4); c.bezierCurveTo(15.6, top, 15.8, HY - 4, 14.6, HY + 9); c.quadraticCurveTo(12.6, HY + 12.8, 0, HY + 13); c.quadraticCurveTo(-12.6, HY + 12.8, -14.6, HY + 9); }
  else if (dir === 'side') { c.moveTo(-12, HY + 12.2); c.bezierCurveTo(-16, HY + 7, -16, top, 0, top + .4); c.bezierCurveTo(11, top + .4, 16.4, HY - 10, 14.6, HY - 1.4); c.quadraticCurveTo(12.6, HY - 7.4, 7.4, HY - 9);
    c.quadraticCurveTo(3, HY - 5, 1.6, HY + 1); c.bezierCurveTo(.6, HY + 5, 1.8, HY + 9.4, -1.4, HY + 13); c.quadraticCurveTo(-7, HY + 13.2, -12, HY + 12.2); }
  else { c.moveTo(-13, HY + 12.4); c.bezierCurveTo(-16.6, HY + 6, -16.2, top, 0, top + .4); c.bezierCurveTo(16.2, top, 16.6, HY + 6, 13, HY + 12.4);
    c.bezierCurveTo(12, HY + 9, 13, HY + 4, 12.5, HY + .2); c.bezierCurveTo(11.2, HY - 4.6, 7.6, HY - 7.6, 3.4, HY - 10.6);
    c.bezierCurveTo(-.6, HY - 6.2, -8.6, HY - 5.4, -12, HY + 1); c.bezierCurveTo(-13, HY + 4, -12, HY + 9, -13, HY + 12.4); }
  c.closePath(); ink(c, H, -0.45, 1);
  c.strokeStyle = shade(H, 0.28); c.lineWidth = .55; c.lineCap = 'round'; c.beginPath(); // 머릿결
  if (dir === 'front') { c.moveTo(3.2, HY - 11.6); c.quadraticCurveTo(5, HY - 14.6, 4.2, HY - 15.4); c.moveTo(1.4, HY - 11); c.quadraticCurveTo(-7, HY - 9.4, -13.4, HY - 1); c.moveTo(5.4, HY - 11); c.quadraticCurveTo(11.6, HY - 7.4, 14, HY - .4); c.moveTo(-14.4, HY + 2); c.quadraticCurveTo(-14.8, HY + 8, -13.6, HY + 11); c.moveTo(14.4, HY + 2); c.quadraticCurveTo(14.8, HY + 8, 13.6, HY + 11); }
  else if (dir === 'side') { c.moveTo(6, HY - 10); c.quadraticCurveTo(-2, HY - 6, -3, HY + 9); c.moveTo(3, HY - 13); c.quadraticCurveTo(-8, HY - 9, -8.6, HY + 9); }
  else { c.moveTo(-6, HY - 13); c.quadraticCurveTo(-9, HY, -7, HY + 11); c.moveTo(6, HY - 13); c.quadraticCurveTo(9, HY, 7, HY + 11); }
  c.stroke(); c.lineCap = 'butt'; gloss(c);
}
function hairFront(c, L, dir) {
  if (L.fore) return lobFront(c, L, dir);
  const s = L.style, side = dir === 'side', back = dir === 'back', H = L.hair, R = 15.2, top = HY - 15.6;
  if (s === 'bald') {
    c.strokeStyle = 'rgba(255,255,255,.6)'; c.lineWidth = 1.8; c.lineCap = 'round'; c.beginPath(); c.arc(-1, HY - 1, 10.4, Math.PI * 1.25, Math.PI * 1.42); c.stroke(); c.lineCap = 'butt';
    for (const x of back ? [-13, 13] : side ? [-11] : [-14, 14]) { ell(c, x, HY + 1.5, 2.2, 4); ink(c, H, -0.4, 0.7); }
    return;
  }
  if (s === 'bun') { ell(c, side ? -3 : 0, top - 1.6, 5.6, 5); ink(c, H, -0.45, 0.9); }
  if (back) { // 뒤통수
    c.beginPath(); c.moveTo(-R, HY + 4); c.bezierCurveTo(-R - 1.4, top - 5.4, R + 1.4, top - 5.4, R, HY + 4); c.quadraticCurveTo(8, HY + 12, 0, HY + 11); c.quadraticCurveTo(-8, HY + 12, -R, HY + 4); c.closePath(); ink(c, H, -0.45, 1);
    if (s === 'pony') tail(c, H, 0, HY + 4, 0); gloss(c); return;
  }
  const b = (BANGS[s] || BANGS.short).map(([x, y]) => [x + (side ? 2.5 : 0), y]);
  const vol = s === 'quiff' ? 4 : ['curly', 'mop', 'curl'].includes(s) ? 2 : 0;
  c.beginPath(); c.moveTo(-R, HY + 4); c.bezierCurveTo(-R - 1.4, top - 5.4 - vol, R + 1.4, top - 5.4 - vol, R, HY + (side ? -1 : 4));
  c.quadraticCurveTo(R - 1.4, HY + 0.5, b[0][0] + 1.6, HY - 5);
  for (const [x, y] of b) { c.quadraticCurveTo(x + 1.8, HY + y - 1, x, HY + y); c.quadraticCurveTo(x - 0.6, HY + y - 2.4, x - 2.4, HY + Math.min(y - 3, -4)); }
  c.quadraticCurveTo(-R + 1.6, HY - 1, -R, HY + 4); c.closePath(); ink(c, H, -0.45, 1);
  if (s === 'curly' || s === 'curl') for (let i = 0; i < 7; i++) { const a = Math.PI * (1.05 + i * 0.15); ell(c, Math.cos(a) * 12.6, HY - 2 + Math.sin(a) * 11.6, 4, 3.8); ink(c, H, -0.3, 0.6); }
  if (side) { c.beginPath(); c.moveTo(-3, HY - 9); c.quadraticCurveTo(-1, HY + 2, -5, HY + (L.g === 'f' ? 9 : 5)); c.quadraticCurveTo(-13, HY + 10, -R, HY + 2); c.quadraticCurveTo(-13, HY - 9, -3, HY - 9); c.closePath(); c.fillStyle = H; c.fill(); }
  if (['bob', ...LONG].includes(s) && !side) for (const k of [-1, 1]) { // 옆머리
    c.beginPath(); c.moveTo(k * 15.2, HY); c.quadraticCurveTo(k * 17, HY + 7, k * 14.6, HY + (s === 'bob' ? 11.5 : 13)); c.quadraticCurveTo(k * 11.6, HY + 10, k * 12, HY + 1); c.closePath(); ink(c, H, -0.45, 0.8);
  }
  if (s === 'mop' || s === 'quiff' || s === 'comma') { c.strokeStyle = shade(H, -0.45); c.lineWidth = 1.2; c.beginPath(); c.moveTo(1, top - vol * 0.6 + 1); c.quadraticCurveTo(3, top - 4 - vol * 0.6, 6, top - 2.6 - vol * 0.4); c.stroke(); } // 삐친 머리
  gloss(c);
  if (L.hairpin === 'band') { c.strokeStyle = L.tie; c.lineWidth = 2; c.beginPath(); c.arc(0, HY - 1, 13.6, Math.PI * 1.16, Math.PI * 1.84); c.stroke(); }
  if (L.hairpin === 'pin') { c.strokeStyle = GOLD; c.lineWidth = 1.5; c.beginPath(); c.moveTo(8, HY - 6.6); c.lineTo(11.8, HY - 4); c.stroke(); }
  if (L.hairpin === 'ribbon') { const x = 9.5, y = HY - 10.5; c.beginPath(); c.moveTo(x, y); c.lineTo(x - 4.4, y - 2.8); c.lineTo(x - 3.6, y + 2.6); c.closePath(); ink(c, L.tie, -0.4, 0.6); c.beginPath(); c.moveTo(x, y); c.lineTo(x + 4.4, y - 1.6); c.lineTo(x + 3.2, y + 3.2); c.closePath(); ink(c, L.tie, -0.4, 0.6); }
}
function tail(c, H, x, y, rot) { c.save(); c.translate(x, y); c.rotate(rot); c.beginPath(); c.moveTo(-2, -2); c.bezierCurveTo(-7, 4, -5, 12, 0, 15); c.bezierCurveTo(5, 12, 7, 4, 2, -2); c.closePath(); ink(c, H, -0.45, 0.9); c.fillStyle = GOLD; rr(c, -2.6, -2.4, 5.2, 2, 1); c.fill(); c.restore(); }
function hairBack(c, L, dir, ph, walking) {
  const s = L.style, side = dir === 'side', sw = walking ? Math.sin(ph * 2) * 0.1 : 0;
  if (L.fore) return lobBack(c, L, side);
  if (LONG.includes(s)) {
    const len = s === 'half' ? 15 : 18;
    c.beginPath(); c.moveTo(-14.6, HY - 2); c.bezierCurveTo(-18.4, HY + 6, s === 'wave' || s === 'curl' ? -19 : -15.6, HY + len - 4, -12 + sw * 10, HY + len);
    c.quadraticCurveTo(0, HY + len + 2.6, (side ? 4 : 12) + sw * 10, HY + len); c.bezierCurveTo(side ? 8 : s === 'wave' || s === 'curl' ? 19 : 15.6, HY + len - 4, side ? 8 : 18.4, HY + 6, side ? 8 : 14.6, HY - 2); c.closePath(); ink(c, L.hair, -0.5, 1);
  } else if (s === 'bob') { c.beginPath(); c.moveTo(-15, HY); c.quadraticCurveTo(-17.6, HY + 11, -11, HY + 13); c.lineTo(side ? 4 : 11, HY + 13); c.quadraticCurveTo(side ? 8 : 17.6, HY + 11, side ? 8 : 15, HY); c.closePath(); ink(c, L.hair, -0.5, 1); }
  else if (s === 'pony' && dir !== 'back') tail(c, L.hair, side ? -12.5 : 12.5, HY - 6, (side ? 0.7 : -0.7) + sw);
  else if (s === 'twin') for (const k of side ? [-1] : [-1, 1]) tail(c, L.hair, k * 14, HY - 3, -k * 0.5 + sw);
}
function gloss(c) { // 머릿결 광택
  c.strokeStyle = 'rgba(255,255,255,.3)'; c.lineWidth = 1.7; c.lineCap = 'round'; c.beginPath(); c.arc(0, HY - 1, 11.6, Math.PI * 1.17, Math.PI * 1.34); c.stroke();
  c.beginPath(); c.arc(0, HY - 1, 11.6, Math.PI * 1.4, Math.PI * 1.43); c.stroke(); c.lineCap = 'butt';
}
function extras(c, L, o, side) {
  const y = HY + 3.4, a = L.acc || [];
  if (L.glasses) {
    c.strokeStyle = L.glasses === 'square' ? '#2c2420' : GOLD_D; c.lineWidth = 0.95;
    for (const x of [o - 5.6, o + 5.6]) {
      if (L.glasses === 'square') rr(c, x - 4, y - 3.4, 8, 6.8, 1.8); else if (L.glasses === 'half') { c.beginPath(); c.arc(x, y - 0.4, 4, 0, Math.PI); c.closePath(); } else ell(c, x, y, 4.3, 4.3);
      c.fillStyle = 'rgba(255,255,255,.12)'; c.fill(); c.stroke();
    }
    c.beginPath(); c.moveTo(o - 1.5, y - 0.4); c.quadraticCurveTo(o, y - 1.2, o + 1.5, y - 0.4); c.stroke();
  }
  if (a.includes('earrings') && !L.fore) { c.fillStyle = GOLD; for (const x of side ? [-9] : [-14, 14]) { ell(c, x, HY + 7, 1.1, 1.1); c.fill(); } }
}

// ---------- 감정·도장 표시 ----------
export function drawEmote(c, kind, t) {
  c.save(); c.translate(0, -56);
  if (kind === 'star') {
    c.save(); const s = 1 + Math.sin(t * 6) * 0.12; c.scale(s, s); c.fillStyle = GOLD; c.strokeStyle = '#fff3c4'; c.lineWidth = 0.7;
    c.beginPath(); for (let i = 0; i < 10; i++) { const r = i % 2 ? 2.8 : 6.4, a = -Math.PI / 2 + i * Math.PI / 5; c.lineTo(Math.cos(a) * r, Math.sin(a) * r); }
    c.closePath(); c.fill(); c.stroke(); c.restore();
    c.fillStyle = '#fff6d0'; [[-9, 3], [9, -3], [12, 6]].forEach(([x, y]) => { ell(c, x, y + Math.sin(t * 8 + x), 1, 1); c.fill(); });
  } else if (kind === 'sweat') {
    c.translate(14, 16 + (t * 8 % 4)); c.fillStyle = '#9cc9ef'; c.strokeStyle = '#5f97c7'; c.lineWidth = 0.6;
    c.beginPath(); c.moveTo(0, -4.4); c.quadraticCurveTo(3.8, 1.2, 0, 3.4); c.quadraticCurveTo(-3.8, 1.2, 0, -4.4); c.fill(); c.stroke();
  } else if (kind === 'approve' || kind === 'reject') {
    const col = kind === 'approve' ? '#3ba272' : '#d05555';
    c.rotate(-0.18); c.fillStyle = 'rgba(255,253,247,.94)'; ell(c, 0, 0, 10, 10); c.fill(); c.strokeStyle = col; c.lineWidth = 1.4; c.stroke(); c.lineWidth = 0.6; ell(c, 0, 0, 7.8, 7.8); c.stroke();
    c.fillStyle = col; c.font = '700 6.5px "Pretendard Variable", sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(kind === 'approve' ? '승인' : '반려', 0, 0.4); c.textBaseline = 'alphabetic';
  } else if (kind === 'dots') {
    c.fillStyle = 'rgba(255,255,255,.9)'; rr(c, -9, -5, 18, 10, 5); c.fill();
    c.fillStyle = '#6d6252'; for (let i = 0; i < 3; i++) { ell(c, -4 + i * 4, 0 - (Math.floor(t * 3) % 3 === i ? 1 : 0), 1.1, 1.1); c.fill(); }
  } else if (kind === 'note') { c.fillStyle = GOLD; c.font = '10px serif'; c.fillText('♪', 8, -Math.sin(t * 4) * 2); }
  c.restore();
}

// ---------- 초상 (DOM용 이미지) ----------
const cache = new Map();
export function portrait(look, key, opts = {}) {
  const k = key + JSON.stringify(opts);
  if (cache.has(k)) return cache.get(k);
  const full = opts.full, sc = opts.scale || (full ? 4 : 3);
  const w = 40 * sc, h = (full ? 58 : 36) * sc;
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
  const c = cv.getContext('2d');
  c.translate(w / 2, full ? h - 4 * sc : h + 12 * sc); c.scale(sc, sc);
  drawChar(c, { ...look, h: full ? Math.min(look.h || 1, 1.02) : 1 }, { dir: opts.dir || 'front', mood: opts.mood ?? null, flip: opts.flip, walk: opts.walk });
  const url = cv.toDataURL();
  cache.set(k, url);
  return url;
}
