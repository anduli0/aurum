// 실제 날씨(Open-Meteo 관측·분석값). 지나간 시각만 들어 있다. 화면의 하늘, 비·눈, 출퇴근 옷차림과 우산이 여기서 나온다.
import { api } from './util.js';

let W = null;
export async function loadWeather() { if (!W) W = await api('weather.json').catch(() => null); return W; }

const KIND = c => c == null ? null : c >= 71 && c <= 77 || c === 85 || c === 86 ? 'snow' : c >= 51 && c <= 67 || c >= 80 && c <= 82 || c >= 95 ? 'rain' : c === 45 || c === 48 ? 'fog' : c >= 3 ? 'cloudy' : c >= 1 ? 'partly' : 'clear';
const NAME = { snow: '눈', rain: '비', fog: '안개', cloudy: '흐림', partly: '구름 조금', clear: '맑음' };

// city: SEL(본사) 또는 지사 층 id. day: KST 날짜, T: 분. 그 시각 이전의 가장 가까운 관측값
export function wx(city, day, T) {
  const c = W?.cities?.[city]; if (!c) return null;
  const key = `${day}T${String(Math.floor(T / 60)).padStart(2, '0')}:00`;
  let i = -1; for (let k = 0; k < c.time.length; k++) if (c.time[k] <= key) i = k;
  if (i < 0) return null;
  const temp = c.temperature_2m[i], k0 = KIND(c.weather_code[i]), kind = k0 === 'rain' && temp <= 1 ? 'snow' : k0; // 제공처가 비로 알려도 기온이 1도 이하면 눈으로 내린다
  return { kind, name: NAME[kind], temp, cloud: c.cloud_cover[i], wind: c.wind_speed_10m?.[i] ?? 8, /* km/h */ precip: c.precipitation[i], wet: kind === 'rain' || kind === 'snow',
    coat: temp < 8, scarf: temp < 0, hot: temp >= 27, at: c.time[i] };
}

// 출퇴근하는 사람의 옷차림: 비·눈이면 우산, 추우면 외투(영하면 목도리까지), 더우면 재킷을 벗는다
export function outfit(w) {
  if (!w) return {};
  return { umbrella: w.wet ? w.kind : null, coat: w.coat, scarf: w.scarf, hot: w.hot };
}

// SVG 하늘 위 날씨 층: 구름, 비, 눈, 안개. 무늬 하나를 통째로 흘려 보내 가볍게 움직인다
export function skySvg(w, W_ = 900, H = 900, tint = '#d7dbe0', light = '#e4e7ea') { // tint, light: 그 시각의 빛을 받은 구름의 아래와 위
  if (!w) return '';
  let s = '';
  if (w.cloud > 40) s += `<g class="clouds" opacity="${Math.min(.85, w.cloud / 110)}">${[[90, 70], [300, 40], [520, 100], [700, 60], [180, 190], [620, 210]].map(([x, y], i) => `<g ${drift(w, i)}><ellipse cx="${x}" cy="${y}" rx="80" ry="20" fill="${tint}"/><ellipse cx="${x + 40}" cy="${y - 12}" rx="46" ry="18" fill="${light}"/></g>`).join('')}</g>`;
  if (w.kind === 'rain') s += `<g class="wx-fall" opacity=".55">${Array.from({ length: 120 }, (_, i) => { const x = (i * 97) % W_, y = (i * 53) % H; return `<line x1="${x}" y1="${y}" x2="${x - 3 - (w.wind * .45).toFixed(0)}" y2="${y + 16}" stroke="#cfe0ee" stroke-width="1.1"/>`; }).join('')}</g>`;
  if (w.kind === 'snow') { // 눈: 먼 곳의 작은 눈송이와 가까운 곳의 여섯 갈래 결정이 흔들리며 내린다. 다시 그려도 끊기지 않게 지금 시각에 맞춰 이어 간다
    const now = Date.now() / 1000, arm = '<line y1="-9" y2="9"/><path d="M-2.7 -6.3 L0 -4 L2.7 -6.3 M-2.7 6.3 L0 4 L2.7 6.3 M-1.9 -2.3 L0 -.8 L1.9 -2.3 M-1.9 2.3 L0 .8 L1.9 2.3"/>';
    const fall = (i, n, d0, d1, body) => { const x = (i * 97 + 31) % W_, d = d0 + (i * 37 % 100) / 100 * (d1 - d0), sw = (10 + i * 13 % 26) * (.7 + w.wind / 25); // 바람이 셀수록 크게 흔들린다
      return `<g class="snow" style="--x:${x}px;--h:${H + 50}px;--sw:${i % 2 ? sw : -sw}px;animation-duration:${d.toFixed(1)}s;animation-delay:-${((now + i * d / n * 7.3) % d).toFixed(2)}s">${body}</g>`; };
    s += `<defs><g id="flk" stroke="#fff" stroke-width="1.05" stroke-linecap="round" fill="none">${[0, 60, 120].map(r => `<g transform="rotate(${r})">${arm}</g>`).join('')}<circle r="1.1" fill="#fff" stroke="none"/></g></defs>
      <g opacity=".7">${Array.from({ length: 70 }, (_, i) => fall(i, 70, 17, 26, `<circle r="${(1 + i % 3 * .5).toFixed(1)}" fill="#fff"/>`)).join('')}</g>
      <g opacity=".9">${Array.from({ length: 30 }, (_, i) => fall(i + 7, 30, 12, 17, `<g transform="scale(${(.5 + i % 4 * .12).toFixed(2)})"><use href="#flk" class="snow-spin" style="animation-duration:${9 + i % 5 * 3}s"/></g>`)).join('')}</g>
      ${Array.from({ length: 12 }, (_, i) => fall(i * 5 + 3, 12, 8.5, 12, `<g transform="scale(${(1.05 + i % 3 * .22).toFixed(2)})"><use href="#flk" class="snow-spin" style="animation-duration:${7 + i % 4 * 2}s;animation-direction:${i % 2 ? 'reverse' : 'normal'}"/></g>`)).join('')}`;
  }
  return s;
}

// ---------- 해와 달, 노을 ----------
// 서울의 실제 해 높이를 셈해 그 시각의 하늘빛과 해·달의 자리를 낸다. 노을빛은 계절과 그날의 날씨, 날마다의 결이 정한다
const RAD = Math.PI / 180, LAT = 37.57;
export const mix = (a, b, k) => '#' + [1, 3, 5].map(i => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - k) + parseInt(b.slice(i, i + 2), 16) * k).toString(16).padStart(2, '0')).join('');
const mix3 = (A, B, k) => A.map((a, i) => mix(a, B[i], k)), clamp = x => Math.max(0, Math.min(1, x));
const DUSK = { spring: [['#5a5a95', '#d98fae', '#ffc9a3'], ['#6a6fae', '#f0a8b4', '#ffe0b0']], summer: [['#3f3f86', '#e0607a', '#ffab5c'], ['#2f3a7a', '#b0508f', '#ff8a5c']],
  autumn: [['#43386b', '#d9623f', '#ffc05e'], ['#54406f', '#c4574f', '#ffab4d']], winter: [['#46588f', '#b58bb0', '#ffcfae'], ['#3c4a80', '#e0899a', '#ffd9a0']] };
const DAY = { spring: ['#69a7da', '#a5cde6', '#e3edf0'], summer: ['#3f8fd6', '#86bde6', '#d3e9f5'], autumn: ['#3b82c9', '#8dbbe0', '#e2ebee'], winter: ['#6a9cc9', '#a9c8dd', '#e2e9ee'] };
const NIGHT = ['#060a17', '#111a33', '#22304f'], BLUE = ['#151d42', '#3b3d6e', '#8a6a86'];
const GREY = [[-14, ['#0b0f1b', '#171c2a', '#272d3b']], [-5, ['#222838', '#3c4254', '#5f5e6c']], [1, ['#565e70', '#82808e', '#bda396']], [12, ['#8a98a6', '#a9b7c4', '#d6dde2']]];
const track = (K, a) => { let i = 0; while (i < K.length - 1 && a >= K[i + 1][0]) i++; return i === K.length - 1 ? K[i][1] : mix3(K[i][1], K[i + 1][1], clamp((a - K[i][0]) / (K[i + 1][0] - K[i][0]))); };

export function heavens(day, hour, w) { // day: YYYY-MM-DD, hour: 소수까지 있는 KST 시각
  const at = Date.parse(`${day}T00:00:00Z`), n = (at - Date.UTC(+day.slice(0, 4), 0, 0)) / 864e5, B = 2 * Math.PI * (n - 81) / 364;
  const decl = k => -23.44 * RAD * Math.cos(2 * Math.PI * (k + 10) / 365), noon = 12.535 - (9.87 * Math.sin(2 * B) - 7.53 * Math.cos(B) - 1.5 * Math.sin(B)) / 60;
  const place = (d, top) => { const half = Math.acos(-Math.tan(LAT * RAD) * Math.tan(d)) * 12 / Math.PI, t = ((hour - top + 36) % 24) - 12; // t: 남중한 뒤로 흐른 시간
    return { alt: Math.asin(Math.sin(LAT * RAD) * Math.sin(d) + Math.cos(LAT * RAD) * Math.cos(d) * Math.cos(t * 15 * RAD)) / RAD, f: .5 + t / half / 2 }; }; // f: 0 은 뜨는 자리(왼쪽), 1 은 지는 자리(오른쪽)
  const sun = place(decl(n), noon), phase = ((at + (hour - 9) * 36e5 - Date.UTC(2000, 0, 6, 18, 14)) / 864e5 / 29.530588 % 1 + 1) % 1, moon = { ...place(decl(n + phase * 365), noon + phase * 24), phase };
  const m = +day.slice(5, 7), s = m >= 3 && m <= 5 ? 'spring' : m >= 6 && m <= 8 ? 'summer' : m >= 9 && m <= 11 ? 'autumn' : 'winter', h = [...day].reduce((x, c) => Math.imul(x ^ c.charCodeAt(0), 16777619) >>> 0, 2166136261) >>> 7;
  const am = sun.f < .5, pal = mix3(mix3(...DUSK[s], h % 11 / 10), ['#8fa6d6', '#e8c3cf', '#ffe6c4'], am ? .4 : 0); // 아침노을은 더 옅다
  const grey = !w ? 0 : w.wet ? .85 : w.kind === 'fog' ? .75 : w.kind === 'cloudy' ? .65 : 0;
  const sky = mix3(track([[-14, NIGHT], [-6, BLUE], [0, pal], [7, mix3(pal, DAY[s], .55)], [16, DAY[s]]], sun.alt), track(GREY, sun.alt), grey);
  return { sun, moon, sky, clear: 1 - grey, glow: clamp(1 - Math.abs(sun.alt - 1) / 11), dark: clamp((-sun.alt - 4) / 8), mode: sun.alt < -6 ? 'night' : sun.alt < 9 ? am ? 'dawn' : 'dusk' : 'day' };
}
export const moonPath = (r, p) => { const up = p < .5, slim = p < .25 || p > .75; // 오늘 달의 모양
  return `M0 ${-r} A${r} ${r} 0 0 ${up ? 1 : 0} 0 ${r} A${(r * Math.abs(Math.cos(2 * Math.PI * p))).toFixed(2)} ${r} 0 0 ${up === slim ? 0 : 1} 0 ${-r}Z`; };

// 안개: 옆으로 천천히 흐르는 옅은 띠. 탑 앞뒤에 나누어 깐다
export const fogSvg = (w, ys, op) => w?.kind !== 'fog' ? '' : `<radialGradient id="fog${ys[0]}"><stop offset="0" stop-color="#eef1f4" stop-opacity=".9"/><stop offset="1" stop-color="#eef1f4" stop-opacity="0"/></radialGradient><g class="clouds" opacity="${op}" pointer-events="none">${ys.flatMap((y, i) => [0, 1, 2].map(k => `<g ${drift(w, i * 3 + k)}><ellipse cx="${k * 380 + i % 2 * 190 - 60}" cy="${y}" rx="330" ry="72" fill="url(#fog${ys[0]})"/></g>`)).join('')}</g>`;
// 구름과 안개가 흐르는 빠르기는 바람을 따른다. 다시 그려도 끊기지 않게 지금 시각에 맞춰 잇는다
export const drift = (w, i) => { const d = (80 + i % 4 * 30) / Math.max(.4, Math.min(5, (w?.wind ?? 8) / 10)); return `style="animation-duration:${d.toFixed(0)}s;animation-delay:-${(Date.now() / 1000 % (2 * d.toFixed(0))).toFixed(1)}s"`; };
