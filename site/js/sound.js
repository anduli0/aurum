// 영어를 소리 나는 대로 한글로 쳐도 찾는다. '에이엠디'는 글자 이름으로(AMD), '마이크론'은 자음의 뼈대로(Micron) 견준다
const LETTER = Object.entries({ 더블유: 'w', 에이치: 'h', 에이: 'a', 에프: 'f', 에치: 'h', 아이: 'i', 제이: 'j', 케이: 'k', 아르: 'r', 에스: 's', 브이: 'v', 엑스: 'x', 와이: 'y', 제트: 'z', 비: 'b', 씨: 'c', 시: 'c', 디: 'd', 이: 'e', 지: 'g', 엘: 'l', 엠: 'm', 엔: 'n', 오: 'o', 피: 'p', 큐: 'q', 알: 'r', 티: 't', 유: 'u' });
const spell = w => { let o = ''; while (w) { const h = LETTER.find(([k]) => w.startsWith(k)); if (!h) return ''; o += h[1]; w = w.slice(h[0].length); } return o.length > 1 ? o : ''; };
const squeeze = s => s.replace(/(.)\1+/g, '$1').replace(/_/g, '');
// 한글과 영어를 같은 자음 글자(k n t l m p s j)로 옮긴다. _ 는 모음 자리
const HEAD = 'kknttlmppss_jjjktp_', TAIL = ['', 'k', 'k', 'k', 'n', 'n', 'n', 't', 'l', 'l', 'l', 'l', 'l', 'l', 'l', 'l', 'm', 'p', 'p', 't', 't', 'n', 't', 't', 'k', 't', 'p', ''];
const ko = w => squeeze([...w].map(c => { const n = c.charCodeAt(0) - 0xAC00; return HEAD[Math.floor(n / 588)] + '_' + TAIL[n % 28]; }).join(''));
const en = w => squeeze(w.toLowerCase().replace(/tech/g, 'tek').replace(/tion/g, 'son').replace(/ph/g, 'p').replace(/sh/g, 's').replace(/ch/g, 'j').replace(/th/g, 't').replace(/ck|qu/g, 'k').replace(/dge?/g, m => m === 'd' ? 't' : 'j').replace(/ng(?![aeiou])/g, 'n').replace(/x/g, 'ks').replace(/c(?=[eiy])/g, 's').replace(/[cgq]/g, 'k').replace(/r(?![aeiouy])/g, '_').replace(/r/g, 'l').replace(/[bvf]/g, 'p').replace(/d/g, 't').replace(/z/g, 'j').replace(/[aeiouywh]/g, '_').replace(/[^a-z_]/g, ''));
const memo = new Map(), words = s => { let w = memo.get(s); if (!w) { const L = s.normalize('NFD').replace(/[\u0300-\u036f'’]/g, '').match(/[A-Za-z]+/g) || []; w = { caps: L.filter(x => x.length > 1 && x === x.toUpperCase()).map(x => x.toLowerCase()), snd: L.map((x, i) => x.length < 3 ? null : { one: en(x), run: en(L.slice(i, i + 3).join('_')), v: /^[aeiou]/i.test(x) }).filter(Boolean) }; if (memo.size > 4000) memo.clear(); memo.set(s, w); } return w; };
// 글(s, 영어가 든 원문) 안에 한글로 친 w 와 소리가 같은 영어가 있는가
export function heard(s, w) {
  if (!/^[가-힣]{2,}$/.test(w)) return false;
  const W = words(String(s)), c = spell(w); if (c && W.caps.some(x => x.startsWith(c))) return true;
  const q = ko(w), v = (w.charCodeAt(0) - 0xAC00) / 588 >> 0 === 11; if (q.length < 2) return false;
  return W.snd.some(x => q.length === 2 ? x.v === v && x.one === q : x.run.startsWith(q)); // 자음이 둘뿐이면 낱말 하나가 통째로 같아야 한다
}
