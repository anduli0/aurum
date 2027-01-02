// 보고 영상의 말끝: 글말을 존댓말로 바꾸되, 이미 존댓말인 것은 건드리지 않는다. 실행: node tests/speech_check.mjs
import assert from 'node:assert/strict';
import fs from 'node:fs';
const t = fs.readFileSync(new URL('../site/js/report.js', import.meta.url), 'utf8');
const spoken = new Function(t.slice(t.indexOf('const polite = s =>'), t.indexOf('const gist = d =>')) + '; return spoken;')();
for (const [a, b] of [
 [
  "이 논지는 그대로 가져갑시다.",
  "이 논지는 그대로 가져갑시다."
 ],
 [
  "하단은 스페이스X 52%.",
  "하단은 스페이스X 52%입니다."
 ],
 [
  "가장 낮은 종목은 52%다.",
  "가장 낮은 종목은 52%입니다."
 ],
 [
  "지금은 200일선 위다.",
  "지금은 200일선 위입니다."
 ],
 [
  "차이가 크다. 그래도 유지한다.",
  "차이가 큽니다. 그래도 유지합니다."
 ],
 [
  "의견을 냈습니다. 확인 부탁드립니다.",
  "의견을 냈습니다. 확인 부탁드립니다."
 ],
 [
  "0.12%p 움직였다.",
  "0.12%p 움직였습니다."
 ]
]) assert.equal(spoken(a), b);
console.log('말끝 점검 통과');
