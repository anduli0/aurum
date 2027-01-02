// 리포트 문단의 양쪽 맞춤. 브라우저의 양쪽 맞춤은 낱말 사이만 벌려 구멍이 생기므로, 문단 전체를 보고 줄 나눌 곳을 고른 뒤
// 줄마다 자간과 낱말 간격을 조금씩 나눠 맞춘다. 도저히 맞지 않는 줄만 그대로 둔다 (업무지침 제23조, 2027-01-02 오너 지시)
const LS = [-.018, .05], WS = [-.035, .3], MAX = 1.9; // 글자 하나와 빈칸 하나가 줄고 늘 수 있는 폭(글자 크기의 몇 배), 이 배수를 넘는 줄은 억지로 맞추지 않는다
// 긴 합성어를 나눌 수 있는 자리. 뜻이 끊기는 곳에서만 나눈다: '금융거래등제한대상자' → 금융거래등 / 제한대상자
const PART = '거래|제한|대상자|대상|투자자|투자|위원회|위원|보고서|보고|실적|발표|예정|전망|전망치|영업|이익|이익률|매출|매출액|시장|점유율|공급|공급망|수요|반도체|데이터|센터|클라우드|임상|시험|승인|허가|금리|채권|국채|수익률|변동성|기대|비중|계약|협상|규제|당국|정책|소비자|소비재|브랜드|경영진|최고|책임자|분석|애널리스트|기준|예측|목표가|확률|범위|기간|거래일|종가|산식|원장|성적|회사|기업|산업|동향|연구소|연구|개발|생산|설비|능력|가동률|재고|현금|흐름|부채|자본|지출|배당|주주|환원|사업|부문|서비스|구독|광고|플랫폼'.split('|').sort((a, b) => b.length - a.length);
export function seams(w) { // 낱말 w 안에서 나눠도 되는 자리들
  const out = []; for (const m of w.matchAll(/[·/~](?=[^\s])|[)\]](?=[가-힣(])/g)) if (m.index > 1 && w.length - m.index > 3) out.push(m.index + 1);
  const r = w.match(/^[가-힣]{6,}/)?.[0]; if (r) for (let i = 2; i <= r.length - 2; i++) { const a = r.slice(0, i).replace(/등$/, ''), b = r.slice(i); if (PART.some(p => a.endsWith(p)) && PART.some(p => b.startsWith(p)) && !PART.some(p => p.length > 2 && r.indexOf(p) >= 0 && r.indexOf(p) < i && r.indexOf(p) + p.length > i)) out.push(i); }
  return [...new Set(out)].sort((a, b) => a - b); }
// 줄 나누기. at: [{i, w, soft}] 나눌 수 있는 자리까지의 폭, line(a, b) → {w: 폭, n: 글자 수, g: 빈칸 수}. 비용이 가장 작은 나눔을 고른다
export function breaks(k, line, W, fs, soft) {
  const best = Array(k).fill(null); best[0] = { c: 0, p: -1 };
  for (let b = 1; b < k; b++) for (let a = b - 1; a >= 0; a--) { if (!best[a]) continue; const L = line(a, b), r = ratio(L, W, fs), last = b === k - 1; if (r < -1 && a < b - 1) break; // 더 앞에서 시작하면 더 넘친다
    let c = last ? (r < 0 ? Math.abs(r) ** 3 : L.g < 1 && a ? 6 : L.w < W * .22 && a ? 2.5 : 0) : r < -1 ? 400 : Math.abs(r) ** 3 + (r > MAX ? 12 : 0); if (!last && soft(b)) c += 1.2;
    if (!best[b] || best[a].c + c + .04 < best[b].c) best[b] = { c: best[a].c + c + .04, p: a }; }
  const out = []; for (let b = k - 1; b > 0; b = best[b].p) { if (!best[b]) return null; out.unshift(b); } return out; }
export const ratio = (L, W, fs) => { const s = W - L.w, k = s < 0 ? 0 : 1; return s / (fs * (L.n * Math.abs(LS[k]) + L.g * Math.abs(WS[k])) || 1); };

const undo = p => { p.querySelectorAll('br.tl').forEach(x => x.remove()); p.querySelectorAll('span.ts').forEach(x => x.replaceWith(...x.childNodes)); p.normalize(); p.style.whiteSpace = ''; };
function set(p) {
  undo(p); const W = p.clientWidth - parseFloat(getComputedStyle(p).paddingLeft) - parseFloat(getComputedStyle(p).paddingRight), fs = parseFloat(getComputedStyle(p).fontSize); if (!W || p.querySelector('br')) return;
  const N = [], it = document.createTreeWalker(p, 4); let T = ''; for (let t; t = it.nextNode();) { N.push([T.length, t]); T += t.data; } if (T.length < 24) return;
  const spot = i => { let j = N.length - 1; while (N[j][0] > i) j--; return [N[j][1], i - N[j][0]]; }, rg = document.createRange(), edge = (i, right) => { const [n, o] = spot(i); rg.setStart(n, o); rg.setEnd(n, o + 1); const q = rg.getBoundingClientRect(); return right ? q.right : q.left; };
  const B = [{ i: 0 }]; for (const m of T.matchAll(/[^ \n]+/g)) { if (m.index) B.push({ i: m.index }); for (const s of seams(m[0])) B.push({ i: m.index + s, soft: 1 }); } B.push({ i: T.length });
  p.style.whiteSpace = 'nowrap'; const end = B.map(b => T[b.i - 1] === ' ' ? b.i - 1 : b.i), L = B.map(b => b.i < T.length ? edge(b.i) : 0), R = end.map(e => e ? edge(e - 1, true) : 0), sp = [0]; for (const ch of T) sp.push(sp.at(-1) + (ch === ' ' || ch === '\u00a0'));
  const line = (a, b) => ({ w: R[b] - L[a], n: end[b] - B[a].i, g: sp[end[b]] - sp[B[a].i] }), cut = breaks(B.length, line, W, fs, b => B[b].soft); if (!cut) { p.style.whiteSpace = ''; return; }
  const plan = cut.map((b, k) => { const a = k ? cut[k - 1] : 0, r = ratio(line(a, b), W, fs), last = k === cut.length - 1, s = last && r >= 0 || r > MAX ? 0 : Math.max(-1, r); return { from: B[a].i, to: B[b].i, ls: s < 0 ? -s * LS[0] : s * LS[1], ws: s < 0 ? -s * WS[0] : s * WS[1], last }; });
  const base = parseFloat(getComputedStyle(p).letterSpacing) || 0;
  for (const [s, t] of N.slice().reverse()) for (const q of plan.slice().reverse()) { const a = Math.max(q.from, s) - s, b = Math.min(q.to, s + t.data.length) - s; if (a >= b) continue; // 뒤에서부터 잘라야 앞의 자리가 그대로다
    let n = t; if (b < n.data.length) n.splitText(b); if (a > 0) n = n.splitText(a); const e = document.createElement('span'); e.className = 'ts'; e.style.letterSpacing = (base + q.ls * fs).toFixed(3) + 'px'; e.style.wordSpacing = (q.ws * fs).toFixed(3) + 'px'; n.replaceWith(e); e.append(n); if (!q.last && q.to === s + b) { const br = document.createElement('br'); br.className = 'tl'; e.after(br); } }
}
const SEL = '.prose > p:not(.route):not(.small), .prose li, .easy p';
let roots = new Set(), w0 = 0;
export async function justify(root) { await document.fonts?.ready; if (!root.isConnected) return; root.querySelectorAll(SEL).forEach(p => p.offsetParent && set(p)); roots = new Set([...roots].filter(r => r.isConnected)).add(root); w0 = innerWidth; }
addEventListener('resize', () => { if (innerWidth !== w0) for (const r of roots) justify(r); }); // 휴대폰을 돌리거나 창을 바꾸면 다시 맞춘다
