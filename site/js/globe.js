// 지구본: 드래그로 돌리고, 휠·두 손가락·단추로 확대한다. 누르면 가장 가까운 지사로 가고, 여러 곳이 붙어 있으면 그쪽을 확대한다
import { PAGE } from './util.js';
export function globe(el, svg, d3, land, B, W, H) {
  const R0 = 270, tags = [], st = { k: 1, spin: true, moved: false, from: [0, 0] }, node = svg.node(), unit = () => W / (node.clientWidth || W); // unit: 화면 1px이 그림 좌표로 얼마인지
  const iso = d => String(d.id).padStart(3, '0'), hasBranch = new Set(B.map(f => f.branch.iso)), HOME = '410'; // 410: 대한민국 (본사)
  const pr = d3.geoOrthographic().scale(R0).translate([W / 2, H / 2]).rotate([-60, -25]).clipAngle(90), path = d3.geoPath(pr);
  const go = f => { PAGE.hash = `#/world?c=${f.id}`; }, at = f => [f.branch.lon, f.branch.lat], front = f => d3.geoDistance(at(f), [-pr.rotate()[0], -pr.rotate()[1]]) < 1.45;
  const sea = svg.append('circle').attr('cx', W / 2).attr('cy', H / 2).attr('fill', '#123a5a').attr('stroke', '#c9a24b');
  const grat = svg.append('path').datum(d3.geoGraticule10()).attr('fill', 'none').attr('stroke', 'rgba(226,194,122,.18)');
  const cs = svg.append('g').selectAll('path').data(land.features).join('path').attr('fill', d => iso(d) === HOME ? '#c9a24b' : hasBranch.has(iso(d)) ? '#5fa871' : '#2f5544').attr('stroke', '#123a5a').attr('stroke-width', .5);
  const mk = svg.append('g').selectAll('g').data(B).join('g').attr('tabindex', 0).attr('role', 'link').attr('aria-label', f => `${f.branch.city} 지사`).on('keydown', (e, f) => { if (e.key === 'Enter') go(f); });
  mk.append('circle').attr('fill', '#ffd27a').attr('stroke', '#17140f');
  mk.append('text').attr('fill', '#fff').attr('font-weight', 600).attr('paint-order', 'stroke').attr('stroke', 'rgba(8,20,32,.85)').attr('font-family', 'Pretendard Variable, sans-serif').text(f => f.branch.city);

  const draw = () => {
    const u = unit(), fs = (window.innerWidth <= 760 ? 19 : 15.5) * u, put = []; tags.length = 0;
    pr.scale(R0 * st.k); sea.attr('r', R0 * st.k); cs.attr('d', path); grat.attr('d', path);
    mk.style('display', f => front(f) ? null : 'none').attr('transform', f => `translate(${pr(at(f)) || [-99, -99]})`);
    mk.select('circle').attr('r', (window.innerWidth <= 760 ? 8.5 : 7) * u).attr('stroke-width', 1.2 * u);
    const dots = B.filter(front).map(f => [f, pr(at(f))]);
    mk.select('text').attr('font-size', fs).attr('stroke-width', 3 * u).each(function (f) { // 이름이 겹치면 다른 쪽에 놓고, 놓을 곳이 없으면 확대했을 때 보인다
      if (!front(f)) return;
      const [x, y] = pr(at(f)), w = f.branch.city.length * fs * .95, g = 9 * u, hh = fs * 1.15;
      const spots = [[g, fs * .35, 'start', x + g, y - fs * .6], [-g, fs * .35, 'end', x - g - w, y - fs * .6], [0, -g, 'middle', x - w / 2, y - g - fs], [0, g + fs * .8, 'middle', x - w / 2, y + g * .8]];
      const c = spots.find(([, , , X, Y]) => !put.some(p => X < p[0] + p[2] && X + w > p[0] && Y < p[1] + hh && Y + hh > p[1]) && !dots.some(([o, d]) => o !== f && d[0] > X - 4 * u && d[0] < X + w + 4 * u && d[1] > Y - 4 * u && d[1] < Y + hh + 4 * u));
      const t = d3.select(this).style('display', c ? null : 'none');
      if (c) { t.attr('x', c[0]).attr('y', c[1]).attr('text-anchor', c[2]); put.push([c[3], c[4], w]); tags.push([f, c[3], c[4], w, hh]); }
    });
  };
  const fly = (lon, lat, k) => { // 그 자리로 돌리면서 확대
    st.spin = false; const a = pr.rotate(), turn = ((-lon - a[0] + 540) % 360 + 360) % 360 - 180, i = d3.interpolate([a[0], a[1], st.k], [a[0] + turn, -lat, k]), t0 = performance.now();
    const f = now => { const t = Math.min(1, Math.max(0, (now - t0) / 600)), v = i(d3.easeCubicInOut(t)); pr.rotate([v[0], v[1]]); st.k = v[2]; draw(); if (t < 1 && node.isConnected) requestAnimationFrame(f); };
    requestAnimationFrame(f);
  };
  const zoom = k => { st.spin = false; st.k = Math.max(1, Math.min(8, k)); draw(); };
  const hit = p => {
    const u = unit(), near = B.filter(front).map(f => { const q = pr(at(f)); return [Math.hypot(q[0] - p[0], q[1] - p[1]) / u, f]; }).sort((a, b) => a[0] - b[0]), [d0, f0] = near[0] || [1e9];
    const tag = d0 > 14 && tags.find(([, x, y, w, h]) => p[0] > x - 8 * u && p[0] < x + w + 8 * u && p[1] > y - 8 * u && p[1] < y + h + 8 * u); if (tag) return go(tag[0]); // 이름을 눌러도 그 지사로 간다
    if (d0 < 30) { // 손가락 끝(30px) 안에 붙어 있는 곳이 여럿이면 갈라질 때까지 확대한다
      const rival = near.slice(1).filter(([d]) => d < 30 && d - d0 < 12).map(x => x[1]);
      if (rival.length && st.k < 7.5) { const all = [f0, ...rival]; return fly(d3.mean(all, f => f.branch.lon), d3.mean(all, f => f.branch.lat), Math.min(8, st.k * 2.4)); }
      return go(f0);
    }
    const ll = pr.invert(p), c = ll && land.features.find(x => hasBranch.has(iso(x)) && d3.geoContains(x, ll)); // 나라를 누르면 그 나라의 가까운 지사로
    if (c) go(B.filter(f => f.branch.iso === iso(c)).sort((a, b) => d3.geoDistance(at(a), ll) - d3.geoDistance(at(b), ll))[0]);
  };

  const fingers = new Map(); let span = 0; node.style.touchAction = 'none';
  node.addEventListener('pointerdown', e => { st.spin = false; fingers.set(e.pointerId, [e.clientX, e.clientY]); st.moved = fingers.size > 1; st.from = [e.clientX, e.clientY]; try { node.setPointerCapture(e.pointerId); } catch { } });
  node.addEventListener('pointermove', e => {
    if (!fingers.has(e.pointerId)) { st.spin = false; return; } // 커서를 올리면 멈춘다
    const [x0, y0] = fingers.get(e.pointerId); fingers.set(e.pointerId, [e.clientX, e.clientY]);
    if (fingers.size > 1) { const [a, b] = [...fingers.values()], s = Math.hypot(a[0] - b[0], a[1] - b[1]); if (span) zoom(st.k * s / span); span = s; st.moved = true; return; }
    if (Math.hypot(e.clientX - st.from[0], e.clientY - st.from[1]) > 10) st.moved = true;
    if (!st.moved) return;
    const r = pr.rotate(), v = 58 * unit() / pr.scale(); pr.rotate([r[0] + (e.clientX - x0) * v, Math.max(-75, Math.min(75, r[1] - (e.clientY - y0) * v))]); draw();
  });
  const up = e => { const had = fingers.delete(e.pointerId); span = 0; if (had && e.type === 'pointerup' && !fingers.size && !st.moved) hit(d3.pointer(e, node)); };
  node.addEventListener('pointerup', up); node.addEventListener('pointercancel', up);
  node.addEventListener('wheel', e => { e.preventDefault(); zoom(st.k * Math.exp(-e.deltaY * .0016)); }, { passive: false });
  el.insertAdjacentHTML('beforeend', `<div class="gl-z"><button aria-label="확대">+</button><button aria-label="축소">−</button></div>
    <div class="gl-r"><button data-g="115,22,1.9">아시아</button><button data-g="66,30,1.9">인도·중동</button><button data-g="16,50,2.8">유럽</button><button data-g="-98,40,1.7">미국</button><button data-g="60,25,1">전체</button></div>`);
  const [plus, minus] = el.querySelectorAll('.gl-z button'); plus.onclick = () => zoom(st.k * 1.5); minus.onclick = () => zoom(st.k / 1.5);
  el.querySelectorAll('[data-g]').forEach(b => b.onclick = () => fly(...b.dataset.g.split(',').map(Number)));
  draw();
  const turn = () => { if (!node.isConnected || !st.spin) return; const r = pr.rotate(); pr.rotate([r[0] + .12, r[1]]); draw(); requestAnimationFrame(turn); };
  requestAnimationFrame(turn);
}
