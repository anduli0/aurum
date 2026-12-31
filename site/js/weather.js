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
  return { kind, name: NAME[kind], temp, cloud: c.cloud_cover[i], precip: c.precipitation[i], wet: kind === 'rain' || kind === 'snow',
    coat: temp < 8, scarf: temp < 0, hot: temp >= 27, at: c.time[i] };
}

// 출퇴근하는 사람의 옷차림: 비·눈이면 우산, 추우면 외투(영하면 목도리까지), 더우면 재킷을 벗는다
export function outfit(w) {
  if (!w) return {};
  return { umbrella: w.wet ? w.kind : null, coat: w.coat, scarf: w.scarf, hot: w.hot };
}

// SVG 하늘 위 날씨 층: 구름, 비, 눈, 안개. 무늬 하나를 통째로 흘려 보내 가볍게 움직인다
export function skySvg(w, W_ = 900, H = 900) {
  if (!w) return '';
  let s = '';
  const dim = w.kind === 'clear' ? 0 : w.kind === 'partly' ? 0.08 : w.wet ? 0.32 : w.kind === 'fog' ? 0.28 : 0.22;
  if (dim) s += `<rect width="${W_}" height="${H}" fill="${w.kind === 'fog' ? '#c8ccd0' : '#59606b'}" opacity="${dim}"/>`;
  if (w.cloud > 40) s += `<g opacity="${Math.min(.85, w.cloud / 110)}">${[[90, 70], [300, 40], [520, 100], [700, 60], [180, 190], [620, 210]].map(([x, y]) => `<ellipse cx="${x}" cy="${y}" rx="80" ry="20" fill="#d7dbe0"/><ellipse cx="${x + 40}" cy="${y - 12}" rx="46" ry="18" fill="#e4e7ea"/>`).join('')}</g>`;
  if (w.kind === 'rain') s += `<g class="wx-fall" opacity=".55">${Array.from({ length: 120 }, (_, i) => { const x = (i * 97) % W_, y = (i * 53) % H; return `<line x1="${x}" y1="${y}" x2="${x - 5}" y2="${y + 16}" stroke="#cfe0ee" stroke-width="1.1"/>`; }).join('')}</g>`;
  if (w.kind === 'snow') s += `<g class="wx-fall slow">${Array.from({ length: 140 }, (_, i) => `<circle cx="${(i * 89) % W_}" cy="${(i * 61) % H}" r="${1.2 + (i % 3) * 0.6}" fill="#fff" opacity=".85"/>`).join('')}</g>`;
  return s;
}
