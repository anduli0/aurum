// 초대 서한과 입장 관문. 주주서한처럼 편지지에 오너의 글과 서명을 싣는다.
// shortcut: 정적 사이트의 클라이언트 측 관문이다. 보안 장치가 아니며, 진짜 접근 제어는 호스팅 쪽에서 해야 한다.
import { PAGE, api, esc } from './util.js';

const KEY = 'aurum_invite';
const sha = async s => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)))].map(b => b.toString(16).padStart(2, '0')).join('');
const store = { get: () => { try { return localStorage.getItem(KEY); } catch { return null; } }, set: v => { try { localStorage.setItem(KEY, v); } catch { } } };

// 들어올 수 있는가: 초대가 하나도 없으면 열려 있다. 있으면 저장된 코드의 해시가 목록에 있어야 한다
export async function allowed() {
  const inv = await api('invites.json').catch(() => ({ enabled: false, keys: [] }));
  if (!inv.enabled) return { ok: true, inv };
  const k = store.get();
  const me = k && inv.keys.find(x => x.h === k);
  return { ok: !!me, inv, me };
}

const MARK = '<svg viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="18.2" fill="none" stroke="#9c7a34" stroke-width=".7"/><circle cx="20" cy="20" r="16.4" fill="none" stroke="#9c7a34" stroke-width=".35"/><path d="M20 8.2 L11.6 30.4 M20 8.2 L28.4 30.4" stroke="#9c7a34" stroke-width="1.15" fill="none"/><path d="M14.3 23.2 H25.7 M9.4 30.4 H13.8 M26.2 30.4 H30.6" stroke="#9c7a34" stroke-width=".6"/></svg>';

function paper(to, note, L, foot, ny) {
  const d = new Date(new Date().toLocaleString('en-US', { timeZone: 'Asia/Seoul' }));
  return `<article class="letter">
    <header class="lt-head">${MARK}<div><div class="lt-word">AURUM</div><div class="lt-sub">EQUITY RESEARCH HOUSE · SEOUL</div></div></header>
    <div class="lt-date">${d.getFullYear()}년 ${d.getMonth() + 1}월 ${d.getDate()}일</div>
    <p class="lt-to">${esc(to || 'AURUM에 초대받은 분')}께</p>
    ${ny ? `<p class="lt-ny">새해 복 많이 받으십시오. ${d.getFullYear()}년 한 해도 건강과 평안이 함께하시기를 바랍니다.</p>` : ''}
    ${L.paragraphs.map(p => `<p>${esc(p)}</p>`).join('')}
    ${note ? `<p class="lt-note">${esc(note)}</p>` : ''}
    <div class="lt-sign"><div><div class="lt-name">${esc(L.signer)} 드림</div><div class="lt-role">${esc(L.role)}</div></div><img src="${esc(L.signature)}" alt="${esc(L.signer)} 서명"></div>
    <p class="lt-fine">AURUM의 예측은 AI가 만든 확률적 추정이며 투자 권유가 아닙니다. 직원은 모두 가상의 AI 캐릭터입니다.</p>
    ${foot}
  </article>`;
}

export async function viewInvite(main, q) {
  const [L, inv] = await Promise.all([api('letter.json'), api('invites.json').catch(() => ({ enabled: false, keys: [] }))]);
  const k = q.get('k');
  let me = null;
  if (k) { const hk = await sha(k); me = inv.keys.find(x => x.h === hk); if (me) store.set(hk); }
  else { const s = store.get(); me = s && inv.keys.find(x => x.h === s); }
  if (inv.enabled && !me) return viewGate(main, k ? '초대 코드가 맞지 않습니다. 받으신 링크를 그대로 열어 주십시오.' : '');
  main.innerHTML = `<div class="letter-wrap">${paper(me?.to, me?.note, L, '<div class="lt-go"><a class="btn on" href="#/">AURUM에 들어가기</a><button class="btn" id="lt-send">이 서한 보내기</button></div>', q.get('ny'))}</div>`;
  main.querySelector('#lt-send').onclick = () => sendInvite(!!q.get('ny'));
  if (k) history.replaceState(null, '', '#/invite'); // 주소창에 코드를 남기지 않는다
}

// 초대 서한 보내기: 받는 분 이름과 한마디를 적으면 인사말과 서한 주소를 묶어, 쓰는 사람의 메신저나 메일 앱으로 넘긴다.
// 이름은 주소에 넣지 않고 보내는 글에만 적는다. 이 사이트가 대신 보내지는 않는다
export async function sendInvite(ny = true) {
  const { openModal } = await import('./util.js'), L0 = await api('letter.json').catch(() => ({ paragraphs: [] }));
  const y = new Date(new Date().toLocaleString('en-US', { timeZone: 'Asia/Seoul' })).getFullYear();
  openModal(`<div class="sheet-body"><div class="eyebrow">초대 서한</div><h2 class="title" style="font-size:22px">초대 서한 보내기</h2>
    <form id="sf" class="send-f"><label>받는 분<input name="to" required maxlength="30" placeholder="예: 김OO" autocomplete="off"></label>
      <label>받는 분 메일 주소 <small>(메일로 보낼 때만)</small><input name="mail" type="email" maxlength="120" placeholder="name@example.com" autocomplete="off" inputmode="email"></label>
      <label>보내는 글<textarea name="msg" rows="12" maxlength="1200"></textarea></label>
      <label class="chk"><input type="checkbox" name="ny" ${ny ? 'checked' : ''}> 서한 첫머리에 새해 인사를 넣는다</label>
      <div class="send-act"><button class="btn on" type="button" id="scard">편지지로 보내기</button><button class="btn" type="button" id="smail">메일로 보내기</button><button class="btn">공유 창으로 보내기</button><button class="btn" type="button" id="scopy">글과 주소 복사</button></div><p class="small muted" id="smsg">공유 창으로 보내기를 누르고 카카오톡을 고르면, 글 아래에 서명이 든 초대장 카드가 함께 펼쳐집니다. 편지지로 보내기를 누르면 위에 적힌 글이 그대로 편지지 한 장의 그림이 되어 메일이나 메신저에 붙습니다. 메일로 보내기를 누르면 이 기기의 메일 앱(Gmail)에 받는 분, 제목, 글이 채워진 새 편지가 열립니다. 확인하고 보내기만 누르시면 됩니다. 주소는 이 사이트에 저장되지 않습니다.</p></form></div>`, sh => {
    const f = sh.querySelector('#sf'), link = () => location.origin + location.pathname.replace(/index\.html$/, '') + 'invite/' + (f.ny.checked ? '?ny=1' : ''); // 이 주소는 카카오톡과 메신저에서 서명이 든 초대장 카드로 펼쳐진다 (site/invite/index.html)
    const fill = () => { f.msg.value = [`${f.to.value.trim() || '○○'} 님께,`, f.ny.checked ? `새해 복 많이 받으십시오. ${y}년에도 건강과 평안이 함께하시기를 바랍니다.` : '', '제가 만든 AI 리서치 회사 AURUM에 초대합니다.', ...L0.paragraphs, 'Minkyu An 드림'].filter(Boolean).join(String.fromCharCode(10, 10)); };
    let touched = false; f.msg.oninput = () => { touched = true; }; f.to.oninput = f.ny.onchange = () => { if (!touched) fill(); }; fill();
    const text = () => f.msg.value + String.fromCharCode(10, 10) + link(), say = t => { sh.querySelector('#smsg').textContent = t; };
    const copy = async () => { try { await navigator.clipboard.writeText(text()); say('글과 주소를 복사했습니다. 메신저나 메일에 붙여 넣어 보내시면 됩니다.'); } catch { say('복사하지 못했습니다. 아래 글을 길게 눌러 복사해 주십시오.'); f.msg.value = text(); f.msg.select(); } };
    sh.querySelector('#scopy').onclick = copy;
    sh.querySelector('#scard').onclick = async () => { say('편지지를 만드는 중입니다.'); const L = await api('letter.json'), file = new File([await sheet(f.to.value.trim(), f.msg.value, L)], 'AURUM-초대서한.png', { type: 'image/png' });
      if (navigator.canShare?.({ files: [file] })) { try { await navigator.share({ files: [file], title: 'AURUM 초대 서한', text: link() }); say('편지지를 공유 창으로 넘겼습니다.'); } catch (er) { if (er.name !== 'AbortError') say('보내지 못했습니다. 다시 눌러 주십시오.'); else say(''); } }
      else { const a = document.createElement('a'); a.href = URL.createObjectURL(file); a.download = file.name; a.click(); say('편지지 그림을 저장했습니다. 메일이나 메신저에 붙여 보내 주십시오.'); } };
    // 메일 앱에 새 편지를 채워서 연다 (보내는 것은 쓰는 사람의 메일 계정이다. 이 사이트는 주소를 받아 두지 않는다)
    sh.querySelector('#smail').onclick = () => { if (!f.mail.value.trim() || !f.mail.checkValidity()) { say('받는 분의 메일 주소를 적어 주십시오.'); f.mail.focus(); return; }
      location.href = 'mailto:' + encodeURIComponent(f.mail.value.trim()) + '?subject=' + encodeURIComponent('AURUM 초대 서한') + '&body=' + encodeURIComponent(text()); say('메일 앱을 열었습니다. 내용을 확인하고 보내 주십시오.'); };
    f.onsubmit = async e => { e.preventDefault(); if (navigator.share) { try { await navigator.share({ title: 'AURUM 초대 서한', text: f.msg.value, url: link() }); say('공유 창으로 넘겼습니다.'); } catch (er) { if (er.name !== 'AbortError') copy(); } } else copy(); };
  });
}

// 편지지 그림: 보내는 글에 적힌 그대로와 서명을 편지지 한 장에 그려 PNG 로 만든다. 메일이나 메신저에 그림으로 붙어 간다
async function sheet(to, msg, L) {
  await document.fonts?.ready;
  const W = 1080, P = 110, c = document.createElement('canvas'), x = c.getContext('2d'), serif = '"Noto Serif KR", "Nanum Myeongjo", Georgia, serif';
  const img = await new Promise(r => { const i = new Image(); i.onload = () => r(i); i.onerror = () => r(null); i.src = L.signature; });
  const wrap = (t, font) => { x.font = font; const out = []; for (const para of t.split(String.fromCharCode(10))) { let l = ''; for (const wd of para.split(' ')) { const nx = l ? l + ' ' + wd : wd; if (l && x.measureText(nx).width > W - P * 2) { out.push(l); l = wd; } else l = nx; } out.push(l); } return out; }; // 낱말 가운데에서 줄을 바꾸지 않는다
  const d = new Date(new Date().toLocaleString('en-US', { timeZone: 'Asia/Seoul' })), body = '400 31px ' + serif;
  const blocks = [...msg.split(/\n{2,}/).filter(s => s.trim() && !/드림$/.test(s.trim()))].map(p => wrap(p.trim(), body));
  const H = 430 + blocks.reduce((n, b) => n + b.length * 52 + 26, 0) + 330;
  c.width = W; c.height = H;
  x.fillStyle = '#f7f2e7'; x.fillRect(0, 0, W, H);
  x.strokeStyle = 'rgba(156,122,52,.75)'; x.lineWidth = 2; x.strokeRect(34, 34, W - 68, H - 68); x.lineWidth = 1; x.strokeRect(46, 46, W - 92, H - 92);
  // 머리: 로고와 회사 이름
  x.save(); x.translate(W / 2, 150); x.strokeStyle = '#9c7a34'; x.lineWidth = 2; x.beginPath(); x.arc(0, 0, 50, 0, 7); x.stroke(); x.lineWidth = 1; x.beginPath(); x.arc(0, 0, 44, 0, 7); x.stroke();
  x.lineWidth = 3.4; x.beginPath(); x.moveTo(-24, 30); x.lineTo(0, -34); x.lineTo(24, 30); x.moveTo(-16, 9); x.lineTo(16, 9); x.stroke(); x.restore();
  x.textAlign = 'center'; x.fillStyle = '#7a5f26'; x.font = '500 50px "Cormorant Garamond", Georgia, serif'; x.fillText('A U R U M', W / 2, 262);
  x.fillStyle = '#8d8170'; x.font = '400 19px Jost, sans-serif'; x.fillText('E Q U I T Y   R E S E A R C H   H O U S E  ·  S E O U L', W / 2, 298);
  x.strokeStyle = 'rgba(156,122,52,.5)'; x.beginPath(); x.moveTo(W / 2 - 60, 326); x.lineTo(W / 2 + 60, 326); x.stroke();
  x.textAlign = 'right'; x.fillStyle = '#6d6253'; x.font = '400 25px ' + serif; x.fillText(`${d.getFullYear()}년 ${d.getMonth() + 1}월 ${d.getDate()}일`, W - P, 376);
  x.textAlign = 'left'; let y = 430; x.fillStyle = '#241d16';
  for (const b of blocks) { x.font = body; for (const l of b) { x.fillText(l, P, y); y += 52; } y += 26; }
  // 서명
  y += 20; if (img) { const w = 300, h = w * img.height / img.width; x.drawImage(img, P - 20, y - 30, w, h); }
  x.textAlign = 'right'; x.fillStyle = '#14213d'; x.font = '400 46px "Pinyon Script", "Diphylleia", serif'; x.fillText(L.signer, W - P, y + 50);
  x.fillStyle = '#6d6253'; x.font = '400 24px ' + serif; x.fillText(L.role + ' 드림', W - P, y + 92);
  x.textAlign = 'center'; x.fillStyle = '#8d8170'; x.font = '400 20px ' + serif; x.fillText('AURUM의 예측은 AI가 만든 확률적 추정이며 투자 권유가 아닙니다.', W / 2, H - 84);
  return new Promise(r => c.toBlob(r, 'image/png'));
}

export function viewGate(main, msg = '') {
  document.body.classList.add('gated');
  main.innerHTML = `<div class="letter-wrap"><article class="letter gate">
    <header class="lt-head">${MARK}<div><div class="lt-word">AURUM</div><div class="lt-sub">BY INVITATION ONLY</div></div></header>
    <p class="lt-to">초대장으로만 들어올 수 있는 곳입니다.</p>
    <p>받으신 초대 링크를 열거나, 초대 코드를 입력해 주십시오.</p>
    <form id="gf" class="gate-form"><input id="gc" class="search-in" autocomplete="off" placeholder="초대 코드" aria-label="초대 코드"><button class="btn on">들어가기</button></form>
    ${msg ? `<p class="small" style="color:#a33c32">${esc(msg)}</p>` : ''}
  </article></div>`;
  main.querySelector('#gf').onsubmit = e => { e.preventDefault(); const v = main.querySelector('#gc').value.trim(); if (v) PAGE.hash = `#/invite?k=${encodeURIComponent(v)}`; };
}

// 이용 가이드: 흩어져 있던 설명을 여기 한 곳에 모은다. 꼭 필요한 것만
export function viewGuide(main) {
  const row = (t, d) => `<li><b>${t}</b><span>${d}</span></li>`;
  main.innerHTML = `<div class="eyebrow">안내</div><h1 class="title">이용 가이드</h1>
    <ul class="guide">
      ${row('표시 두 가지', '<span class="tag green">실제</span> 파이프라인이 실제로 한 일(시세 수집, 예측, 채점, 리포트 발행). <span class="tag demo">시뮬레이션</span> 직원 에이전트가 성격·관계·그날의 실제 시장 자료로 정한 행동(보고, 회의, 커피챗, 식사, 메신저, 게시판).')}
      ${row('직원의 판단', '직원은 Claude 에이전트입니다. 매일 아침 팀별 상황(성격, 기분, 성과, 관계, 일정, 회사 규율, 그날의 실제 소식)을 받고, 각자 커피·점심 상대, 회의 입장, 메신저, 게시글, 휴식을 스스로 정합니다. 시간과 장소 같은 물리 규칙만 코드가 맡습니다.')}
      ${row('예측은 어떻게 정해지나', '퀀트 기준 예측을 출발점으로, 종목팀 직원들이 담당 종목에 의견(올릴지·내릴지와 근거)을 냅니다. 의견은 파워(직급·포상·평판, 성격에 따른 목소리 크기)로 가중해 회사 판단이 됩니다. 만기에 맞힌 사람은 평판과 파워가 오르고, 틀린 사람은 깎입니다. 두 수치는 따로 채점합니다.')}
      ${row('실시간', '지나간 시각의 일만 보입니다. 장면 버튼이 아직 오지 않은 시각이면 어제의 같은 시각을 보여 줍니다.')}
      ${row('빌딩과 층', '층을 누르면 들어가고, 층 안에서는 엘리베이터를 누르면 다른 층으로 갑니다. 오른쪽 위 지구본은 해외 지사로 갑니다.')}
      ${row('사람', '캐릭터를 누르면 프로필, 관계·평판, 행적이 나옵니다. 행적을 누르면 그 일이 어떻게 진행됐는지 보입니다.')}
      ${row('찾기', '머리줄의 검색에서 직원, 종목, 리포트, 공지, 사규, 화면 이름을 한 번에 찾습니다. 조직의 파워 순위와 메신저의 사람 고르기에도 찾기가 있습니다.')}
      ${row('공지와 영상', '사내의 공지·브리핑 맨 위에는 필독 공지가 걸립니다. 회의, 면접, 행사(시상식·시무식·환영식)는 재생 단추로 다시 봅니다.')}
      ${row('사규와 인사', '더보기의 정관·내규에 정관, 취업규칙, 업무지침이 조문으로 있습니다. 소관은 컴플라이언스이고, 회의와 결재를 거쳐 고칩니다. 채용·이동·임시 조직(TF)·개정은 조직의 인사 소식에 올라옵니다.')}
      ${row('오너가 하는 일', '종목 요청과 질의는 1층 민원 창구나 종목 보드의 종목 요청에서, 승인이 필요한 일은 더보기의 오너 서한에서 합니다. 처음 한 번 그 기기를 연결하면 사이트 안에서 바로 접수됩니다.')}
      ${row('날씨', '서울과 지사 도시의 실제 관측 날씨(Open-Meteo)가 하늘과 출퇴근 옷차림에 반영됩니다.')}
    </ul>`;
}
