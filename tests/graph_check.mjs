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
  assert(/앞 글이다.*data-fig="1"/.test(h)); assert(!/바로 붙은 설명이다\. <a/.test(h)); assert(/data-fig="2"[^>]*>\[도표 2\]<\/a>를 다시 본다/.test(h)); } // 직접 적은 번호가 있으면 더 달지 않는다
console.log('그래프 점검 통과');
