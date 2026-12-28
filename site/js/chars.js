// 2등신 캐릭터: 파츠 조합식, 캔버스에 직접 그린다. 발끝 중앙이 (0,0), 위쪽이 음수.
// 남성은 풀정장, 여성은 비즈니스 차림. 상표 로고와 모노그램은 그리지 않는다.

const GOLD = '#d8b25a', GOLD_D = '#9c7a34', INK = '#2a201a', SHIRT = '#f6f2ea';

function shade(hex, k) {
  const n = parseInt(hex.slice(1), 16);
  let r = n >> 16, g = (n >> 8) & 255, b = n & 255;
  const f = v => Math.max(0, Math.min(255, Math.round(k < 0 ? v * (1 + k) : v + (255 - v) * k)));
  return `rgb(${f(r)},${f(g)},${f(b)})`;
}
function rr(c, x, y, w, h, r) { c.beginPath(); c.roundRect(x, y, w, h, r); }
function ell(c, x, y, rx, ry) { c.beginPath(); c.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2); }

// opts: {dir:'front'|'back'|'side', flip, walk:phase|null, sit, type(타이핑), mood:'smile'|'sad'|'stern'|null, hold(서류), clap}
export function drawChar(c, look, opts = {}) {
  const dir = opts.dir || 'front', walking = opts.walk != null, ph = opts.walk || 0;
  const bob = walking ? Math.abs(Math.sin(ph * 2)) * 1.2 : (opts.type ? Math.abs(Math.sin(ph * 6)) * 0.4 : 0);
  c.save();
  if (opts.flip) c.scale(-1, 1);
  const side = dir === 'side', back = dir === 'back';
  // 그림자
  c.fillStyle = 'rgba(20,14,8,.22)'; ell(c, 0, 0, 10, 2.6); c.fill();
  const lift = opts.sit ? 6 : 0;
  c.translate(0, -bob + lift);

  if (!opts.sit) legs(c, look, side, walking, ph);
  // 뒷머리(긴 머리)는 몸 뒤에
  hairBack(c, look, dir);
  arms(c, look, side, back, walking, ph, opts, 'behind');
  torso(c, look, side, back);
  head(c, look, dir, opts.mood);
  arms(c, look, side, back, walking, ph, opts, 'front');
  c.restore();
}

function legs(c, L, side, walking, ph) {
  const swing = walking ? Math.sin(ph * 2) : 0;
  const pants = L.bottom === 'pants' ? shade(L.suit, -0.12) : null;
  const stock = shade(L.skin, -0.08);
  const shoe = (x, y, fwd) => {
    c.fillStyle = L.shoes;
    if (side) { rr(c, x - 2.5, y - 2.8, 6.8, 3.2, 1.6); c.fill(); }
    else { ell(c, x, y - 1.6, 3.4, 2); c.fill(); }
    c.fillStyle = 'rgba(255,255,255,.18)';
    if (!side) { ell(c, x - 0.8, y - 2.4, 1.2, 0.5); c.fill(); }
    // 홀스빗 장식(금색 가로 막대)
    c.strokeStyle = GOLD; c.lineWidth = 0.9; c.beginPath();
    if (side) { c.moveTo(x + 0.6, y - 2.7); c.lineTo(x + 3.2, y - 2.7); } else { c.moveTo(x - 1.5, y - 2.7); c.lineTo(x + 1.5, y - 2.7); }
    c.stroke();
  };
  const leg = (x, dy, dx) => {
    if (pants) { c.fillStyle = pants; rr(c, x - 2.8 + dx, -10, 5.6, 8.2 - dy, 1.5); c.fill(); }
    else { c.fillStyle = stock; rr(c, x - 1.6 + dx, -8, 3.2, 6.4 - dy, 1.2); c.fill(); }
    shoe(x + dx, -dy, true);
  };
  if (side) {
    leg(0, Math.max(0, swing) * 1.6, swing * 3);
    leg(0, Math.max(0, -swing) * 1.6, -swing * 3);
  } else {
    leg(-3.4, Math.max(0, swing) * 1.8, 0);
    leg(3.4, Math.max(0, -swing) * 1.8, 0);
  }
  if (!pants) { // 스커트
    c.fillStyle = shade(L.suit, -0.1);
    c.beginPath(); c.moveTo(-6.6, -12); c.lineTo(6.6, -12); c.lineTo(side ? 6 : 8, -6.2); c.lineTo(side ? -6 : -8, -6.2); c.closePath(); c.fill();
  }
}

function torso(c, L, side, back) {
  const w = side ? 12 : 16, x = -w / 2;
  c.fillStyle = L.suit; rr(c, x, -22.5, w, 13.5, 4.5); c.fill();
  c.fillStyle = 'rgba(0,0,0,.12)'; rr(c, x, -12, w, 3, 2); c.fill();
  if (back || side) {
    if (side) { c.fillStyle = SHIRT; c.beginPath(); c.moveTo(3, -22.4); c.lineTo(6, -22.4); c.lineTo(5, -18); c.fill(); }
    return;
  }
  const m = L.g === 'm';
  // 셔츠 V
  c.fillStyle = m ? SHIRT : (L.suit === '#ece4d4' ? '#2a2622' : SHIRT);
  c.beginPath(); c.moveTo(-3.6, -22.4); c.lineTo(3.6, -22.4); c.lineTo(0, m ? -14.5 : -16); c.closePath(); c.fill();
  // 라펠
  c.strokeStyle = shade(L.suit, -0.35); c.lineWidth = 0.8; c.beginPath();
  c.moveTo(-4.2, -22.2); c.lineTo(-0.6, m ? -14.5 : -15.8); c.moveTo(4.2, -22.2); c.lineTo(0.6, m ? -14.5 : -15.8); c.stroke();
  if (m) { // 넥타이
    c.fillStyle = L.tie; c.beginPath(); c.moveTo(-1, -21.6); c.lineTo(1, -21.6); c.lineTo(1.4, -16.4); c.lineTo(0, -15); c.lineTo(-1.4, -16.4); c.closePath(); c.fill();
    c.fillStyle = shade(L.tie, -0.2); rr(c, -1.1, -22.2, 2.2, 1.6, 0.6); c.fill();
  }
  c.fillStyle = GOLD; ell(c, 0, -11.8, 0.7, 0.7); c.fill();
  const a = L.acc || [];
  if (a.includes('square')) { c.fillStyle = m ? '#f3ead8' : GOLD; c.beginPath(); c.moveTo(-6.6, -17.6); c.lineTo(-3.6, -17.6); c.lineTo(-5.4, -19.6); c.closePath(); c.fill(); }
  if (a.includes('pin') || a.includes('brooch')) { c.fillStyle = GOLD; ell(c, 5, -18.4, 1.1, 1.1); c.fill(); c.fillStyle = '#fff7d6'; ell(c, 4.7, -18.7, 0.35, 0.35); c.fill(); }
  if (a.includes('pearls')) { c.fillStyle = '#fbf7ee'; for (let i = -3; i <= 3; i++) { ell(c, i * 1.15, -21.4 + Math.abs(i) * -0.25 + 1.2, 0.62, 0.62); c.fill(); } }
  if (a.includes('scarf')) {
    c.fillStyle = L.tie; ell(c, 1.6, -21.6, 2.2, 1.5); c.fill();
    c.beginPath(); c.moveTo(1.4, -21); c.lineTo(3.8, -16.8); c.lineTo(1.6, -17.4); c.closePath(); c.fill();
    c.fillStyle = 'rgba(255,240,200,.45)'; ell(c, 1.2, -21.9, 0.6, 0.4); c.fill();
  }
}

function arms(c, L, side, back, walking, ph, o, layer) {
  const sleeve = shade(L.suit, -0.06), skin = L.skin;
  const hand = (x, y, watch) => {
    c.fillStyle = skin; ell(c, x, y, 1.9, 1.9); c.fill();
    if (watch) { c.fillStyle = GOLD; rr(c, x - 1.7, y - 2.9, 3.4, 1.3, 0.5); c.fill(); }
  };
  const a = L.acc || [], watch = a.includes('watch'), cuff = a.includes('cuff');
  if (o.type || o.hold || o.clap) {
    if (layer !== 'front' || back) return;
    // 앞으로 모은 팔
    c.fillStyle = sleeve;
    if (o.clap) {
      const k = Math.sin(ph * 14) * 1.5;
      rr(c, -8.6, -20, 4, 7, 2); c.fill(); rr(c, 4.6, -20, 4, 7, 2); c.fill();
      hand(-2 - k, -15, watch); hand(2 + k, -15, false); return;
    }
    rr(c, -9, -20.5, 4.2, 8, 2); c.fill(); rr(c, 4.8, -20.5, 4.2, 8, 2); c.fill();
    if (o.hold) { c.fillStyle = '#fbfaf6'; c.save(); c.translate(0, -15); c.rotate(-0.08); rr(c, -4.5, -5, 9, 7, 0.8); c.fill(); c.fillStyle = '#c9c2b2'; for (let i = 0; i < 3; i++) c.fillRect(-3, -3.6 + i * 1.8, 6 - i * 1.4, 0.6); c.restore(); }
    const t = o.type ? Math.sin(ph * 12) : 0;
    hand(-4.6, -12.6 - Math.max(0, t) * 0.8, watch); hand(4.6, -12.6 - Math.max(0, -t) * 0.8, false);
    return;
  }
  const sw = walking ? Math.sin(ph * 2) * 0.55 : 0;
  const one = (sx, ang, w) => {
    c.save(); c.translate(sx, -20.5); c.rotate(ang);
    c.fillStyle = sleeve; rr(c, -2.1, 0, 4.2, 10, 2); c.fill();
    if (cuff) { c.fillStyle = SHIRT; c.fillRect(-2, 8.6, 4, 1.2); }
    hand(0, 11, w); c.restore();
  };
  if (side) { if (layer === 'front') one(0, -sw, watch); else one(0, sw, false); return; }
  if (layer !== 'behind') return;
  one(-8.6, 0.12 + sw, watch); one(8.6, -0.12 - sw, false);
}

function head(c, L, dir, mood) {
  const hy = -33.5, side = dir === 'side', back = dir === 'back';
  c.fillStyle = L.skin;
  ell(c, 0, -22.6, 2.6, 1.8); c.fill(); // 목
  if (!back) { ell(c, side ? -1 : -11.2, hy + 1, 2, 2.4); c.fill(); if (!side) { ell(c, 11.2, hy + 1, 2, 2.4); c.fill(); } }
  ell(c, 0, hy, 11.6, 10.6); c.fill();
  c.fillStyle = 'rgba(0,0,0,.05)'; ell(c, 0, hy + 5, 9.5, 4); c.fill();
  if (!back) face(c, L, side, mood, hy);
  hairFront(c, L, dir, hy);
  const a = L.acc || [];
  if (!back && a.includes('glasses')) {
    c.strokeStyle = GOLD_D; c.lineWidth = 0.7;
    if (side) { ell(c, 5.6, hy + 2, 2.6, 2.3); c.stroke(); c.beginPath(); c.moveTo(3, hy + 1.6); c.lineTo(-3, hy + 0.8); c.stroke(); }
    else { ell(c, -4.4, hy + 2, 2.7, 2.4); c.stroke(); ell(c, 4.4, hy + 2, 2.7, 2.4); c.stroke(); c.beginPath(); c.moveTo(-1.7, hy + 1.8); c.lineTo(1.7, hy + 1.8); c.stroke(); }
  }
  if (!back && a.includes('earrings')) { c.fillStyle = GOLD; ell(c, side ? -1 : -11, hy + 4.6, 0.9, 0.9); c.fill(); if (!side) { ell(c, 11, hy + 4.6, 0.9, 0.9); c.fill(); } }
}

function face(c, L, side, mood, hy) {
  const eye = (x) => {
    c.fillStyle = INK;
    if (mood === 'smile') { c.strokeStyle = INK; c.lineWidth = 1.1; c.beginPath(); c.arc(x, hy + 2.6, 1.6, Math.PI * 1.1, Math.PI * 1.9); c.stroke(); return; }
    ell(c, x, hy + 2, 1.45, 1.95); c.fill();
    c.fillStyle = '#fff'; ell(c, x + 0.45, hy + 1.3, 0.5, 0.5); c.fill();
  };
  const xs = side ? [5.4] : [-4.4, 4.4];
  xs.forEach(eye);
  // 눈썹
  c.strokeStyle = shade(L.hair, -0.1); c.lineWidth = 0.8;
  xs.forEach(x => { c.beginPath(); const tilt = mood === 'stern' ? (x < 0 ? 0.7 : -0.7) : mood === 'sad' ? (x < 0 ? -0.6 : 0.6) : 0; c.moveTo(x - 1.6, hy - 1.6 - tilt); c.lineTo(x + 1.6, hy - 1.6 + tilt); c.stroke(); });
  // 볼
  c.fillStyle = 'rgba(236,120,110,.28)';
  (side ? [4] : [-7, 7]).forEach(x => { ell(c, x, hy + 5.2, 2.1, 1.1); c.fill(); });
  // 입
  c.strokeStyle = '#8a4a3a'; c.lineWidth = 0.85; c.beginPath();
  const mx = side ? 4.2 : 0;
  if (mood === 'smile') c.arc(mx, hy + 5.6, 1.9, 0.15 * Math.PI, 0.85 * Math.PI);
  else if (mood === 'sad') c.arc(mx, hy + 8.2, 1.4, 1.2 * Math.PI, 1.8 * Math.PI);
  else if (mood === 'stern') { c.moveTo(mx - 1.3, hy + 6.8); c.lineTo(mx + 1.3, hy + 6.8); }
  else c.arc(mx, hy + 5.8, 1.2, 0.2 * Math.PI, 0.8 * Math.PI);
  c.stroke();
  if (side) { c.strokeStyle = shade(L.skin, -0.2); c.lineWidth = 0.6; c.beginPath(); c.moveTo(10.8, hy + 2.6); c.lineTo(11.6, hy + 3.8); c.stroke(); }
}

function hairBack(c, L, dir) {
  const hy = -33.5, s = L.style;
  c.fillStyle = L.hair;
  if (s === 'long' || s === 'wave') {
    c.beginPath(); c.moveTo(-12, hy - 2);
    if (s === 'wave') { for (let i = 0; i <= 6; i++) c.lineTo(-12.6 + (i % 2) * 1.2, hy + 2 + i * 2.6); }
    else c.lineTo(-12.2, hy + 15);
    c.quadraticCurveTo(0, hy + 19, 12.2, hy + 15);
    if (s === 'wave') { for (let i = 6; i >= 0; i--) c.lineTo(12.6 - (i % 2) * 1.2, hy + 2 + i * 2.6); }
    c.lineTo(12, hy - 2); c.closePath(); c.fill();
  } else if (s === 'bob') {
    rr(c, -12.8, hy - 4, 25.6, 13.5, 5); c.fill();
  } else if (s === 'pony' && dir !== 'front') {
    c.beginPath(); c.ellipse(dir === 'side' ? -11 : 0, hy + 4, 3, 7, dir === 'side' ? -0.4 : 0, 0, Math.PI * 2); c.fill();
  }
}

function hairFront(c, L, dir, hy) {
  const s = L.style, side = dir === 'side', back = dir === 'back';
  c.fillStyle = L.hair;
  if (back) {
    ell(c, 0, hy - 0.6, 12.1, 10.8); c.fill();
    if (s === 'bun') { ell(c, 0, hy - 10, 4.4, 4); c.fill(); }
    if (s === 'pony') { ell(c, 0, hy + 7, 2.6, 6); c.fill(); }
    gloss(c, hy); return;
  }
  // 정수리 캡
  c.beginPath();
  c.ellipse(side ? -1.2 : 0, hy - 2.2, 12.2, 9.2, 0, Math.PI, Math.PI * 2);
  c.lineTo(side ? 11 : 12.2, hy - 1);
  c.fill();
  if (side) { c.beginPath(); c.ellipse(-4.5, hy, 8, 9.6, 0, 0, Math.PI * 2); c.fill(); }
  // 앞머리
  c.beginPath();
  switch (s) {
    case 'side': case 'pixie':
      c.moveTo(-12, hy - 1); c.quadraticCurveTo(-4, hy - 9, 10, hy - 3.6); c.quadraticCurveTo(2, hy - 2.8, -6, hy + 0.5); c.closePath(); break;
    case 'slick':
      c.moveTo(-12, hy - 2); c.quadraticCurveTo(0, hy - 7.5, 12, hy - 2); c.quadraticCurveTo(0, hy - 4.8, -12, hy - 2); break;
    case 'curly':
      for (let i = -4; i <= 4; i++) { c.moveTo(i * 2.7 + 2.4, hy - 3); c.arc(i * 2.7, hy - 3.6 + Math.abs(i) * 0.5, 2.4, 0, Math.PI * 2); } break;
    case 'wavy': case 'wave':
      c.moveTo(-12, hy - 1); for (let i = 0; i <= 6; i++) c.quadraticCurveTo(-10 + i * 3.6, hy + (i % 2 ? -1 : -5.2), -8.2 + i * 3.6, hy - 2.6); c.lineTo(12, hy - 2); c.lineTo(-12, hy - 2); break;
    case 'bob': case 'long':
      c.moveTo(-12.4, hy + 1); c.quadraticCurveTo(-8, hy - 9, 0, hy - 8); c.quadraticCurveTo(8, hy - 9, 12.4, hy + 1);
      c.quadraticCurveTo(6, hy - 2.4, 1, hy - 1.6); c.quadraticCurveTo(-5, hy - 3, -12.4, hy + 1); break;
    case 'bun': case 'pony':
      c.moveTo(-12, hy - 1); c.quadraticCurveTo(0, hy - 8.6, 12, hy - 1); c.quadraticCurveTo(6, hy - 4.6, 0, hy - 4.2); c.quadraticCurveTo(-6, hy - 4.6, -12, hy - 1); break;
    default: // short, crop
      c.moveTo(-12, hy - 1.4); c.quadraticCurveTo(-6, hy - 6.4, 3, hy - 5.2); c.quadraticCurveTo(9, hy - 5, 12, hy - 1.4); c.lineTo(12, hy - 3); c.lineTo(-12, hy - 3);
  }
  c.fill();
  if (s === 'bun') { ell(c, 0, hy - 10.6, 4.4, 4); c.fill(); c.fillStyle = GOLD; rr(c, -2.4, hy - 7.6, 4.8, 1, 0.5); c.fill(); }
  if (s === 'pony' && dir === 'front') { c.fillStyle = L.hair; ell(c, 11.4, hy + 5, 2.4, 5.4); c.fill(); }
  if ((s === 'bob' || s === 'long' || s === 'wave') && !side) { // 옆머리
    c.fillStyle = L.hair; rr(c, -12.8, hy - 2, 3.4, s === 'bob' ? 11 : 14, 1.7); c.fill(); rr(c, 9.4, hy - 2, 3.4, s === 'bob' ? 11 : 14, 1.7); c.fill();
  }
  gloss(c, hy);
}

function gloss(c, hy) {
  c.strokeStyle = 'rgba(255,255,255,.16)'; c.lineWidth = 1.2; c.beginPath();
  c.arc(0, hy - 1, 9, Math.PI * 1.18, Math.PI * 1.42); c.stroke();
}

// ---------- 감정·도장 표시 ----------
export function drawEmote(c, kind, t) {
  c.save(); c.translate(0, -50);
  if (kind === 'star') {
    const s = 1 + Math.sin(t * 6) * 0.12;
    c.scale(s, s); c.fillStyle = GOLD; c.strokeStyle = '#fff3c4'; c.lineWidth = 0.7;
    c.beginPath(); for (let i = 0; i < 10; i++) { const r = i % 2 ? 2.6 : 6, a = -Math.PI / 2 + i * Math.PI / 5; c.lineTo(Math.cos(a) * r, Math.sin(a) * r); }
    c.closePath(); c.fill(); c.stroke();
    c.fillStyle = '#fff6d0'; [[-8, 2], [8, -3]].forEach(([x, y]) => { ell(c, x, y + Math.sin(t * 8 + x) * 1, 1, 1); c.fill(); });
  } else if (kind === 'sweat') {
    c.translate(12, 12 + (t * 8 % 4)); c.fillStyle = '#9cc9ef'; c.strokeStyle = '#5f97c7'; c.lineWidth = 0.6;
    c.beginPath(); c.moveTo(0, -4); c.quadraticCurveTo(3.4, 1, 0, 3); c.quadraticCurveTo(-3.4, 1, 0, -4); c.fill(); c.stroke();
  } else if (kind === 'approve' || kind === 'reject') {
    const col = kind === 'approve' ? '#3ba272' : '#d05555';
    c.rotate(-0.18); c.strokeStyle = col; c.lineWidth = 1.4; ell(c, 0, 0, 9, 9); c.stroke(); c.lineWidth = 0.6; ell(c, 0, 0, 7, 7); c.stroke();
    c.fillStyle = col; c.font = '700 6px "Noto Serif KR", serif'; c.textAlign = 'center'; c.textBaseline = 'middle';
    c.fillText(kind === 'approve' ? '승인' : '반려', 0, 0.4);
  } else if (kind === 'dots') {
    c.fillStyle = 'rgba(255,255,255,.85)'; rr(c, -9, -5, 18, 10, 5); c.fill();
    c.fillStyle = '#6d6252'; for (let i = 0; i < 3; i++) { ell(c, -4 + i * 4, 0 - (Math.floor(t * 3) % 3 === i ? 1 : 0), 1.1, 1.1); c.fill(); }
  } else if (kind === 'note') {
    c.fillStyle = GOLD; c.font = '9px serif'; c.fillText('♪', 4, -2 - Math.sin(t * 4) * 2);
  }
  c.restore();
}

// ---------- 초상 (DOM용 이미지) ----------
const cache = new Map();
export function portrait(look, key, opts = {}) {
  const k = key + JSON.stringify(opts);
  if (cache.has(k)) return cache.get(k);
  const full = opts.full, sc = opts.scale || (full ? 4 : 3);
  const w = 34 * sc, h = (full ? 60 : 30) * sc;
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
  const c = cv.getContext('2d');
  c.translate(w / 2, full ? h - 4 * sc : h + 8 * sc); c.scale(sc, sc);
  drawChar(c, look, { dir: 'front', mood: opts.mood || 'smile' });
  const url = cv.toDataURL();
  cache.set(k, url);
  return url;
}
