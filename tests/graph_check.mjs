// 리포트 그래프 한 줄을 읽고 그리는 검사. 실행: node tests/graph_check.mjs
import assert from 'node:assert/strict';
import fs from 'node:fs';
const t = fs.readFileSync(new URL('../site/js/views.js', import.meta.url), 'utf8');
const { graph, ticks, md } = new Function('esc', t.slice(t.indexOf('function ticks('), t.indexOf('\nexport ', t.indexOf('function md(src'))) + '; return { graph, ticks, md };')(s => String(s));
const has = (line, ...w) => { const h = graph(line); for (const x of w) assert(h.includes(x), `${line} → ${x}`); return h; };
has('::막대 연 매출 (억 달러) | 2023.1 270 | 2026.1 2,159 | 자료: 재무제표', '<span>2023.1</span>', '<b>2,159</b>', 'gr-ax', '자료: 재무제표');
has('::막대 수익률 (%) | S&P 500 -1.8 | AMD 3.2', '<span>S&P 500</span>', '<b>−1.8</b>', 'class="neg"');
has('::선 이익률 (%) | 2023.1 20.7 | 2024.1 54.1', '<polyline', '>20<', '>60<');
has('::막대 섞인 것 | 매출 2,159억 | 확률 66%', '<table'); // 단위가 다르면 그래프로 견주지 않는다
has('::세로막대 연 매출 (억 달러) | 2024.1 609 | 2025.1 1,305', '<rect', '>1,305<', '>1,500<');
has('::도넛 어조 (건) | 밝은 것 8 | 어두운 것 13', 'stroke-dasharray', '(38%)');
has('::범위 예상 가격 (달러) | 1개월 118.38~135.53~155.16 | 12개월 99.89~143.19~205.26 | 자료: 원장', 'class="rg"', '<b>143.19</b>', '자료: 원장');
has('::묶음 실적 (억 달러) | 2025.1: 매출 1,305, 영업이익 815 | 2026.1: 매출 2,159, 영업이익 1,304 | 자료: 재무제표', '<strong>2026.1</strong>', '<b>1,304</b>', '</i>영업이익');
has('::판정 점검 | 매출: 늘었다 | 현금: 부족하다', 'jg up', 'jg dn');
assert.equal(ticks(-420, 0).at(-1), 0); assert(ticks(-420, 0)[0] <= -420); assert(ticks(0, 2159).at(-1) >= 2159);
assert(graph('::막대 이상한 줄').startsWith('<p>'));
{ const h = md('앞 글이다 [1].\n\n| 기간 | 값 |\n| --- | --- |\n| 1주 | 3 |\n\n::막대 매출 (억) | 가 1 | 나 2\n바로 붙은 설명이다.\n\n## 다음\n[도표 2]를 다시 본다.');
  assert(h.includes('id="fig-1"') && h.includes('<span>[도표 1]</span> 기간별 값') && h.includes('id="fig-2"')); // 표와 그래프에 차례로 번호
  assert(/앞.글이다.*data-fig="1"/.test(h)); assert(!/바로 붙은 설명이다\. <a/.test(h)); assert(/data-fig="2"[^>]*>\[도표 2\]<\/a>를 다시.본다/.test(h)); } // 직접 적은 번호가 있으면 더 달지 않는다
{ const r = fs.readFileSync(new URL('../site/js/report.js', import.meta.url), 'utf8').replaceAll('\r', ''), a = r.indexOf('export function sheet('), sheet = new Function(r.slice(a, r.indexOf('\n}\n', a) + 2).replace('export ', '') + '; return sheet;')();
  for (const small of [true, false]) for (const [b, n] of [[0, 2], [2, 9], [4, 14], [4, 40]]) { const q = sheet(z => [b, Math.ceil(n * z / 17)], small), all = Math.ceil(n * q.fs / 17), shown = Math.min(all, q.room(b)); // 보고 녹화의 종이: 글이 종이 밖으로 나가지 않는다
    assert(62 + (b + shown - 1) * q.lh + 8 < q.ph, `종이 밖으로 나간 글 ${small} ${b} ${n}`); assert(q.py > 50 && q.py + q.ph <= (small ? 660 : 560)); if (n < 15) assert.equal(shown, all); } }
{ const n = ' ', h = md('시장은 이미 5.3 billion 달러를 걸었고 3.2억 달러가 남았다 [1].'); // 단위와 출처 번호, 마지막 두 낱말은 함께 다닌다
  for (const x of [`5.3${n}billion${n}달러를`, `3.2억${n}달러가`, `남았다${n}<a class="fn"`]) assert(h.includes(x), h); assert(md('값이 크게 올랐다.').includes(`크게${n}올랐다.`)); }
{ const { heard } = await import('../site/js/sound.js'); // 영어를 소리 나는 대로 쳐도 찾는다
  for (const [w, s] of [['에이엠디', 'AMD'], ['티에스엠씨', 'TSMC ADR'], ['마이크론', 'Micron'], ['구글', 'Google'], ['알파벳', 'Alphabet C'], ['로레알', "L'Oréal"], ['일라이릴리', 'Eli Lilly'], ['앤트로픽', 'Anthropic'], ['팔란티어', 'Palantir'], ['씨아이오', 'CIO']]) assert(heard(s, w), w);
  for (const w of ['회사', '금리', '매출', '유가', '공지', '결재']) for (const s of ['Apple', 'Micron', 'AMD', 'Google', 'Meta Platforms', 'CIO']) assert(!heard(s, w), w + ' ' + s); }
{ globalThis.addEventListener = () => {}; const { seams, breaks, ratio } = await import('../site/js/typeset.js'); // 양쪽 맞춤: 뜻이 나뉘는 곳에서만 나누고, 마지막 줄을 뺀 모든 줄이 맞출 수 있는 폭 안에 든다
  const cut = w => seams(w).map(i => w.slice(0, i)); assert.deepEqual(cut('반도체공급망'), ['반도체']); assert(cut('금융거래등제한대상자').includes('금융거래등')); assert.deepEqual(cut('애널리스트'), []); assert.deepEqual(cut('신종목발굴'), []);
  const W = [3, 4, 2, 5, 3, 4, 3, 2, 4, 5, 3, 3, 4, 2, 3, 5, 4, 3, 2, 4].map(n => n * 16), line = (a, b) => ({ w: W.slice(a, b).reduce((x, y) => x + y, 0) + (b - a - 1) * 5, n: W.slice(a, b).reduce((x, y) => x + y / 16, 0), g: b - a - 1 }), B = breaks(W.length + 1, line, 340, 17.5, () => false);
  assert.equal(B.at(-1), W.length); for (let i = 0; i < B.length - 1; i++) { const r = ratio(line(i ? B[i - 1] : 0, B[i]), 340, 17.5); assert(r >= -1 && r < 1.9, 'r ' + r); } }
console.log('그래프 점검 통과');
