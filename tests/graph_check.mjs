// 리포트 그래프 한 줄을 읽고 그리는 검사. 실행: node tests/graph_check.mjs
import assert from 'node:assert/strict';
import fs from 'node:fs';
const t = fs.readFileSync(new URL('../site/js/views.js', import.meta.url), 'utf8');
const { graph, ticks } = new Function('esc', t.slice(t.indexOf('function ticks('), t.indexOf('function md(src')) + '; return { graph, ticks };')(s => String(s));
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
console.log('그래프 점검 통과');
