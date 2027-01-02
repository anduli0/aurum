"""예측 리포트 자동 작성. 원장과 수집 자료의 수치로만 쓴다. 발행된 리포트는 고치지 않는다.

- note: 종목별 예측 노트 (23건, 새 종가가 나올 때마다)
- daily: AURUM 데일리 (통합), oil: 유가 리포트, macro: 거시 리포트, voices: 주요 인사 발언 보도 리포트
"""
import re
import datetime as dt
import math

import business
import coach
import evidence
import feeds
import flow
import house
import market
import quant
from common import COMPANY, DATA, DISCLAIMER, HORIZONS, now_kst, read_json, write_json

HZN = {h[0]: h[1] + (" 후" if re.search(r"(주|개월|년)$", h[1]) else "") for h in HORIZONS}
P = lambda v: f"{v:+.1f}%"
money = lambda v, cur: f"{'€' if cur == 'EUR' else '$'}{v:,.2f}"


def band_table(L, cur, hs):
    """목표가와 범위 (사내 양식, 업무지침 19): 기간마다 가격 하나와, 그 가격을 가운데 둔 5%·10%·30% 범위."""
    R = lambda h, b: "~".join(money(v, cur) for v in L[h]["bands"][b])
    rows = "\n".join(f"| {HZN[h]} | {money(L[h]['median'], cur)} | {P((L[h]['median'] / L[h]['base'] - 1) * 100)} | {R(h, '5')} | {R(h, '10')} | {R(h, '30')} |" for h in hs if h in L and L[h].get("median"))
    return f"""목표가와 예측 범위

| 기간 | 목표가 | 지금보다 | 5% 범위 | 10% 범위 | 30% 범위 |
| --- | --- | --- | --- | --- | --- |
{rows}

목표가는 그날의 종가를 가격 하나로 짚은 것이다. 범위는 목표가를 가운데 두고, 실제 가격이 그 안에서 끝날 확률이 각각 5%, 10%, 30%인 자리다. 좁은 범위에 들수록 목표가가 정확했다는 뜻이다.""" if rows else ""


def josa(w, a, b):
    """받침에 따라 조사를 고른다."""
    c = w[-1]
    if "가" <= c <= "힣":
        return w + (a if (ord(c) - 0xAC00) % 28 else b)
    return w + (a if c in "0136780LMNRlmnr" else b)


def ret(c, n):
    return (c[-1] / c[-1 - n] - 1) * 100 if len(c) > n else None


def beta(px, k, n=250):
    """최근 n거래일 일간 수익률의 민감도와 상관. 금리는 %p 변화로 잰다."""
    m = feeds.macro(k)
    if not m:
        return None
    mx = dict(zip(m["d"], m["c"]))
    days = [d for d in px["d"][-n - 1:] if d in mx]
    cx = dict(zip(px["d"], px["a"]))
    if len(days) < 60:
        return None
    x = [(mx[b] - mx[a]) if k == "US10Y" else math.log(mx[b] / mx[a]) for a, b in zip(days, days[1:])]
    y = [math.log(cx[b] / cx[a]) for a, b in zip(days, days[1:])]
    mx_, my = sum(x) / len(x), sum(y) / len(y)
    sxy, sxx, syy = sum((a - mx_) * (b - my) for a, b in zip(x, y)), sum((a - mx_) ** 2 for a in x), sum((b - my) ** 2 for b in y)
    return (sxy / sxx, sxy / math.sqrt(sxx * syy), len(x)) if sxx and syy else None


NL = chr(10)
COMMON = [["하루의 움직임을 추세로 읽을 위험을 적었습니까?", "하루의 움직임이다. 같은 방향이 이어지는지는 다음 거래일 자료로 다시 확인한다.", "하루의 움직임이다"]]


def one_day(name, c):
    """검토자가 물을 것을 그 리포트의 실제 숫자로 만든다: 오늘 움직임이 평소의 몇 배인지, 다음 날도 같은 쪽으로 간 날이 얼마나 됐는지."""
    c = [x for x in c if x]
    if len(c) < 60:
        return COMMON
    r = [c[i] / c[i - 1] - 1 for i in range(1, len(c))]
    last, avg = r[-1] * 100, sum(abs(x) for x in r[-21:-1]) / 20 * 100
    w = r[-251:]
    same = round(sum((w[i] > 0) == (w[i + 1] > 0) for i in range(len(w) - 1)) / (len(w) - 1) * 100)
    return [[f"{name}의 하루 움직임 {last:+.1f}%를 추세로 읽을 위험을 적었습니까?",
             f"{name}의 이날 움직임 {last:+.1f}%는 최근 20거래일 하루 평균 변동폭 {avg:.1f}%의 {abs(last) / avg if avg else 0:.1f}배다. 최근 {len(w) - 1}거래일 동안 다음 날도 같은 방향으로 움직인 비율은 {same}%였다. 하루의 움직임만으로 추세를 말하지 않는다.", "다음 날도 같은 방향으로 움직인 비율"]]


def said():
    """담당자가 원문을 읽고 자기 말로 옮긴 발언 (data/voices/decide/said.json: {이름: [{at, said, url}]}). 사흘 안의 것, 공개 주소가 있는 것만 쓴다."""
    from common import DATA
    since = (now_kst() - dt.timedelta(days=3)).date().isoformat()
    d = read_json(DATA / "voices" / "decide" / "said.json") or {}
    return {k: [x for x in v if isinstance(x, dict) and str(x.get("url", "")).startswith("https://") and str(x.get("at", ""))[:10] >= since and len(str(x.get("said", ""))) >= 12][:3] for k, v in d.items() if isinstance(v, list)}


def research_notes(day):
    """연구실장이 쓴 연구 노트를 보고 절차에 올린다: 연구소 부소장 검토, 연구소장 결재. 글은 에이전트가 쓴 그대로다."""
    import agents
    S = {s["id"]: s for s in (read_json(COMPANY / "roster.json") or {"staff": []})["staff"]}
    made = []
    for i, d in sorted(((agents.load(day) or {}).get("people") or {}).items()):
        n = d.get("note")
        if not n or i not in S or "lab_head" not in S:
            continue
        body = n["body"].strip() + (f"\n\n## 이 노트가 말하지 못하는 것\n{n['limits']}\n" if n.get("limits") else "\n")
        r = publish(f"research-{day.isoformat()}-{i}", "research", f"연구 노트 · {S[i]['title'].replace(' 연구실장', '')}", n["title"], i, body,
                    [{"n": 1, "name": "AURUM 사내 자료", "what": "그날의 시세·거시·보도 집계와 회사 성적", "url": "#/status"}], [], [], "lab_head", reviewer="lab_deputy" if "lab_deputy" in S else None,
                    facts=[["이 노트가 회사 예측에 어떻게 쓰이는지 적었습니까?", "이 노트는 연구 기록이다. 회사 예측에 반영할지는 퀀트와 위원회가 따로 정한다.", "연구 기록이다"]])
        if r:
            flow.drafted(r, "연구 노트를 직접 썼다")
            made.append(i)
    return made


def publish(rid, kind, kind_name, title, author, body, sources, tickers=(), related=(), approver="qh", extra=None, reviewer=None, facts=COMMON):
    """기안. 회사 이름으로 나가는 리포트는 여기서 바로 발행되지 않고 결재선(flow.py)에 오른다.
    facts: 검토자가 물을 만한 것과 작성자가 확인해 둔 답 [(질문, 보강할 문장, 이미 들어 있는지 볼 말)]"""
    rank = {s["id"]: s["rank"] for s in (read_json(COMPANY / "roster.json") or {"staff": []})["staff"]}
    if reviewer and rank.get(reviewer) == rank.get(author):  # 동급자끼리는 보고하지 않는다. 검토도 결재권자가 한다
        reviewer = None
    return flow.start(rid, kind, kind_name, title, author, body, sources, tickers, related, reviewer or approver, approver, facts, extra)


latest = house.latest  # 리포트의 가격은 모두 회사의 목표가다. 화면과 리포트의 가격이 다르지 않다


STYLE = "s4"  # 2026-12-31 문체 개편(s2), 결재선 가동·기간/분석 대상 종목 표기(s3), 단계별 보고 절차(s4). 같은 날 같은 종류는 새 판만 목록에 보인다(옛 판은 주소로 남는다)


AGAIN = {"NVDA": "2026-12-31"}  # 같은 시세로 한 번 더 쓰는 노트 (오너 지시 2027-01-01: 규칙이 쓴 것을 에이전트가 새로 쓴 것과 견주어 본다)


def note(s, bt, peers, vo, all_rank=None):
    t, nm, cur, px = s["ticker"], s["name"], s["currency"], market.load(s["ticker"])
    c, last, L = px["c"], px["c"][-1], latest(s["ticker"])
    if "12m" not in L or "1m" not in L:
        return None
    S = quant.Series(px)
    i = len(c) - 1
    y, m = L["12m"], L["1m"]
    yr = c[-252:]
    hi, lo = max(yr), min(yr)
    pos = (last - lo) / (hi - lo) * 100 if hi > lo else 50
    r20, r60, r250 = ret(c, 20), ret(c, 60), ret(c, 250)
    ma = sum(c[-200:]) / len(c[-200:])
    ew, lg = math.sqrt(S.ewma[i] * 252) * 100, (S.window_sd(i, quant.LONG_N) or 0) * math.sqrt(252) * 100
    dd = (last / hi - 1) * 100
    spx = feeds.macro("SPX")
    s60 = ret(spx["c"], 60) if spx else None
    p12, p1 = y["p_up"], m["p_up"]
    g_lo, g_hi = quant.guard(m)
    tp = money(y["median"], cur)
    N, rk = len(all_rank), all_rank.index(t) + 1
    # 제목: 판정을 앞에, 그 판정을 만든 사실을 뒤에 둔다
    if ew > lg * 1.35:
        head = f"흔들림이 평소의 {ew / lg:.1f}배로 커져 한 달 안의 가격은 어느 때보다 흔들릴 수 있다"
    elif dd > -4:
        head = f"1년 고점까지 {abs(dd):.1f}% 남았고, 1년 뒤 지금보다 올라 있을 확률은 {p12}%로 본다"
    elif pos < 15:
        head = f"1년 저점 가까이 내려왔지만 1년 뒤 지금보다 올라 있을 확률은 {p12}%로 본다"
    elif r60 is not None and s60 is not None and abs(r60 - s60) > 12:
        head = f"석 달 동안 지수보다 {abs(r60 - s60):.0f}%p {'앞섰지만' if r60 > s60 else '뒤처졌지만'} 한 달 뒤 오를지 내릴지는 반반에 가깝다"
    elif ew < lg * 0.75:
        head = "주가가 평소보다 조용해 한 달 뒤 예측 범위를 좁혀 잡았다"
    else:
        head = f"1년 뒤 지금보다 올라 있을 확률은 {p12}%지만, 한 달 뒤는 반반에 가깝다"
    hz = {h: L[h]["p_up"] for h, *_ in HORIZONS if h in L and h not in ("open", "close")}
    rising = hz.get("6m", 0) - hz.get("1w", 0) >= 8
    rows = "\n".join(f"| {HZN[h]} | {money(L[h]['median'], cur)} | {money(L[h]['quant']['median'], cur)} | {L[h]['p_up']}% | {L[h]['conf']}{' (과거 적중 %s%%)' % L[h]['conf_hit'] if L[h].get('conf_hit') else ''} |"
                     for h, *_ in HORIZONS if h in L and h not in ("open", "close"))
    sens = []
    for k, name, unit, step in (("SPX", "S&P 500", "S&P 500이 1% 오른 날", 1), ("SOX", "반도체 지수", "반도체 지수가 1% 오른 날", 1), ("WTI", "WTI 유가", "WTI가 1% 오른 날", 1),
                                ("US10Y", "미 10년물 금리", "10년물 금리가 0.1%p 오른 날", 0.1), ("DXY", "달러 지수", "달러 지수가 1% 오른 날", 1)):
        b = beta(px, k)
        if b:
            sens.append((name, unit, b[0] * step * (100 if k == "US10Y" else 1), b[1]))
    sens.sort(key=lambda x: -abs(x[3]))
    srow = "\n".join(f"| {u} | {e:+.2f}% | {r:+.2f} | {'뚜렷함' if abs(r) >= 0.4 else '약함' if abs(r) >= 0.15 else '거의 없음'} |" for _, u, e, r in sens)
    sens_txt = ""
    if sens:
        n0, u0, e0, r0 = sens[0]
        sens_txt = (f"시장 지표 가운데 {josa(nm, '과', '와')} 가장 가깝게 움직인 것은 {josa(n0, '이다', '다')}. {u0} {josa(nm, '은', '는')} 평균 {e0:+.2f}% 움직였고, 상관계수는 {josa(f'{r0:+.2f}', '이었다', '였다')} [1][2]. "
                    + ("관계가 뚜렷한 편이므로 이 지표가 크게 움직이는 날에는 재검토선을 넘었는지부터 점검한다." if abs(r0) >= 0.4 else "다만 상관이 0.4에 못 미쳐 관계는 약한 편이다.")
                    + " 어디까지나 같이 움직였다는 기록이며, 원인을 말해 주지는 않는다.")
    tr = {h: quant.aggregate([r for r in bt.get(t, []) if r["hz"] == h]) for h in ("1w", "1m", "3m", "12m")}
    trow = "\n".join(f"| {HZN[h]} | {a['hit']}% | {a['cover']}% | {a['skill']:+.3f} | {a['n_eff']:.0f} |" for h, a in tr.items() if a.get("n"))
    t1, t12 = tr.get("1m") or {}, tr.get("12m") or {}
    track_txt = ""
    if t1.get("n"):
        track_txt = (f"같은 산식으로 지난 500거래일 동안 매일 예측을 내고 채점해 보면, {nm}의 1개월 방향 적중률은 {t1['hit']}%, 30% 범위에 든 비율은 {t1['cover']}%였다 [1]. 평균 오차는 {t1['mae']}%다. "
                     "30% 범위에 든 비율이 30%보다 높을수록 범위를 잡은 것보다 정확했다는 뜻이다. "
                     + (f"반면 12개월 적중률 {t12['hit']}%는 기간이 겹쳐 독립 표본이 {t12['n_eff']:.0f}개에 불과하므로 큰 의미를 두기 어렵다. " if t12.get("n") and t12["n_eff"] < 5 else "")
                     + "그동안 이어진 상승장이 적중률을 끌어올렸을 가능성도 있다.")
    ev = evidence.paragraph(s, 3 + any(t in v["tickers"] and v["topics"] for v in (vo or {}).get("people", [])))  # 재무제표에서 확인한 것. 자료가 없으면 뺀다
    M_ = evidence.metrics(t) or {}
    fin_h = ", ".join([f"매출 {abs(M_['rev_g']):.0f}% {'증가' if M_['rev_g'] >= 0 else '감소'}"] * (M_.get("rev_g") is not None) + [f"영업이익률 {M_['opm']:.1f}%"] * ("opm" in M_))
    ev_sec = f"## #. 실적과 재무{': ' + fin_h if fin_h else ''}\n{ev[0]}\n\n" if ev else ""
    who_ = [v for v in (vo or {}).get("people", []) if t in v["tickers"] and v["topics"]]
    hand = coach.style(s["senior"])  # 비중과 차례는 작성자의 성향과 회사의 특성을 따른다 (오너: 사업이 꼭 중심일 필요는 없다)
    biz, biz_src = business.section(s, 3 + bool(who_) + len(ev[1] if ev else []), hand)  # 사업 담당이 원문으로 확인한 것
    thesis = business.point(s)
    biz_sec = f"## #. 투자 포인트{': ' + thesis if thesis else ''}\n{biz or '사업 담당이 아직 원문으로 확인한 것이 없다. 무엇을 팔아 버는지, 기술과 제품, 수요와 공급, 고객 반응, 경쟁, 경영진의 추진력은 이 노트의 근거에 들어 있지 않다.'}\n\n"
    voice = ""
    if who_:
        voice = "## #. 경영진 보도 점검\n" + " ".join(
            f"최근 이틀 동안 {v['name']} 관련 보도는 {v['n']}건이었고, 가장 많이 다뤄진 주제는 {josa(v['topics'][0]['topic'], '이었다', '였다')}({v['topics'][0]['share']}%) [3]." for v in who_) + \
            " 보도가 많다는 것만으로는 방향을 알 수 없어 건수를 수치에 바로 넣지는 않았다. 담당자가 주가에 닿는다고 판단한 사안은 담당자 의견으로 예측에 반영한다.\n\n"
    up_y = (y["median"] / y["base"] - 1) * 100
    summary = (f"핵심 요약: {nm}({t})의 12개월 목표가는 {tp}다. 지금 가격보다 {abs(up_y):.1f}% {'높다' if up_y >= 0 else '낮다'} [1]. 그때 지금보다 올라 있을 확률은 {p12}%로, 분석 대상 종목 {N}개 가운데 {rk}번째로 높다 [1]. "
               + (f"다만 1개월 상승 확률은 {p1}%로 반반에 가깝다. 즉 이 예측은 '오른다'는 판단이라기보다 '기간이 길수록 오르는 쪽으로 기운다'는 판단에 가깝다." if p1 < 58 else
                  f"1개월 상승 확률도 {p1}%로, 짧은 기간까지 같은 방향을 가리킨다."))
    where = '즉 1년 가운데 비싼 편에 속한다는 뜻이다.' if pos >= 70 else '즉 1년 가운데 싼 편에 속한다는 뜻이다.' if pos <= 30 else '즉 1년 범위의 가운데쯤에 있다는 뜻이다.'
    vs = (f" 같은 60거래일 동안 S&P 500은 {P(s60)} 움직였으므로, 석 달 기준으로는 지수보다 {abs(r60 - s60):.1f}%p {'나았다' if r60 > s60 else '못했다'} [2]."
          if s60 is not None and r60 is not None else "")
    slope = (f"기간이 길어질수록 상승 확률이 올라간다(1주 {hz.get('1w')}% → 6개월 {hz.get('6m')}%)." if rising else "기간에 따라 상승 확률이 크게 달라지지 않는다.")
    U, T_ = {x["id"]: x["title"] for x in (read_json(COMPANY / "roster.json") or {"staff": []})["staff"]}, y.get("views") or []
    how = f"산식이 낸 기준 예측은 {money(y['quant']['median'], cur)}다. 모든 종목에 같은 장기 기대수익(연 6%)을 더한 값이라, {nm}에 대해 아는 것은 들어 있지 않다. "
    how += (f"여기에 종목팀 {len(T_)}명의 의견을 가중해 얹은 것이 회사 목표가 {tp}다.\n\n" + "\n".join(f"- {U.get(v['id'], v['id'])}: {'목표가 ' + money(v['target'], cur) if v.get('target') else '상향' if v['tilt'] > 0 else '하향' if v['tilt'] < 0 else '기준 예측에 동의'}. {v['reason'].rstrip('.')}." for v in T_[:4])
            if T_ else "아직 종목팀이 낸 의견이 없어 기준 예측을 그대로 목표가로 쓴다.")
    steps = ""
    if y.get("drivers"):  # 무엇이 가격을 옮겼나. 담당자들이 나눠 적은 것의 가중 평균
        steps = "\n\n| 목표가까지의 계단 | 옮긴 폭 |\n| --- | --- |\n" + f"| 기준 예측 {money(y['quant']['median'], cur)} | |\n" + "\n".join(f"| {k} | {v:+.1f}%p |" for k, v in y["drivers"].items()) + f"\n| 회사 목표가 {tp} | {P((y['median'] / y['quant']['median'] - 1) * 100)} |"
    mood = f"1년 범위의 {pos:.0f}% 자리" + (f", 석 달 동안 지수보다 {abs(r60 - s60):.0f}%p {'앞섰다' if r60 > s60 else '뒤처졌다'}" if r60 is not None and s60 is not None else "")
    vol = ('최근의 흔들림이 평소보다 크다. 그래서 짧은 기간의 범위가 평소보다 넓게 잡혀 있고, 흔들림이 가라앉으면 다시 좁아진다.' if ew > lg * 1.1 else
           '최근의 흔들림이 평소보다 작다. 그래서 짧은 기간의 범위가 평소보다 좁게 잡혀 있다. 물론 조용한 시기가 이어진 뒤 변동성이 한꺼번에 커지는 경우가 적지 않으므로, 좁은 범위를 확신의 근거로 읽어서는 안 된다.' if ew < lg * 0.9 else
           '최근과 평소의 흔들림이 비슷해 범위도 평소 폭에 가깝다.')
    goal_ = f"""## #. 목표가 산정: 12개월 {tp}, 지금보다 {P(up_y)}
{how}{steps}

{band_table(L, cur, ("1m", "3m", "6m", "12m"))}

| 기간 | 목표가 | 기준 예측 | 오를 확률 | 신뢰도 |
| --- | --- | --- | --- | --- |
{rows}

{slope} 기대수익은 기간에 비례해 쌓이지만 흔들림은 기간의 제곱근으로만 커지기 때문이다.

"""
    price_ = f"""## #. 주가와 시장 반응: {mood}
{nm}의 종가는 {money(last, cur)}로, 최근 1년 고점({money(hi, cur)})보다 {abs(dd):.1f}% 낮고 저점({money(lo, cur)})보다 {(last / lo - 1) * 100:.1f}% 높다 [1]. 1년 범위를 0에서 100으로 놓으면 {pos:.0f} 지점이다. {where} 200일 평균({money(ma, cur)})과 비교해도 {abs((last / ma - 1) * 100):.1f}% {'위' if last >= ma else '아래'}에 있다. 한편 수익률은 20거래일 {P(r20) if r20 is not None else '이력 부족'}, 60거래일 {P(r60) if r60 is not None else '이력 부족'}, 250거래일 {P(r250) if r250 is not None else '이력 부족'}이다.{vs}

"""
    vol_ = f"""## #. 민감도: 최근 변동성 연 {ew:.0f}%, {'평소보다 크다' if ew > lg * 1.1 else '평소보다 작다' if ew < lg * 0.9 else '평소와 비슷하다'}
{vol} {sens_txt}

| 상황 | {nm}의 평균 반응 | 상관 | 관계 |
| --- | --- | --- | --- |
{srow or '| 이력 부족 | - | - | - |'}

"""
    risk_ = f"""## #. 위험과 재검토 조건: {money(g_lo, cur)} 아래면 다시 본다
첫째, 종가가 한 달 안에 재검토선인 {money(g_lo, cur)} 아래로 내려가거나 {money(g_hi, cur)} 위로 올라가 닷새 연속 머물면 평소의 움직임을 넘은 것으로 보고 목표가를 다시 낸다. 둘째, 최근 변동성이 연 {max(ew, lg) * 1.4:.0f}%를 넘으면 같은 이유로 다시 계산한다.{' 셋째, 새 분기 실적이 나와 매출이나 이익률의 방향이 바뀌면 실적과 재무 절의 판단부터 다시 쓴다.' if ev else ' 셋째, 실적 발표와 공시는 아직 이 노트에 반영하지 못한다. 재무 자료 제공처가 연동되지 않았기 때문이다.'}

"""
    tail_ = f"""## 부록. 예측 산식은 {nm}에서 얼마나 맞았나
{track_txt or '소급 채점을 할 만큼 이력이 쌓이지 않았다.'} 기준선 대비 값이 0보다 크면 '가격이 그대로일 것'이라는 가장 단순한 예측보다 나았다는 뜻이다.

| 기간 | 방향 적중 | 30% 범위에 듦 | 기준선 대비 | 유효 표본 |
| --- | --- | --- | --- | --- |
{trow or '| 이력 부족 | - | - | - | - |'}

"""
    SEC = {"biz": biz_sec, "goal": goal_, "price": price_, "fin": ev_sec, "vol": vol_, "voice": voice, "risk": risk_}
    first = {"숫자": ("goal", "fin", "biz"), "최악": ("risk", "biz", "goal"), "직설": ("goal", "biz", "risk"), "근거": ("fin", "biz", "goal"), "대화": ("price", "biz", "goal")}.get(hand, ("biz", "goal", "price"))
    body = f"{summary}\n\n" + "".join(SEC[k] for k in dict.fromkeys((*first, *SEC))) + tail_ + """## 출처
"""
    src = [{"n": 1, "name": "Yahoo Finance", "what": f"{nm} 일봉", "url": px["source"]}, {"n": 2, "name": "Yahoo Finance", "what": "지수·금리·유가 일봉", "url": "https://finance.yahoo.com/markets/"}]
    if voice:
        src.append({"n": 3, "name": "Google 뉴스 검색", "what": "보도 건수와 주제 분류", "url": "https://news.google.com/"})
    if ev:
        src += ev[1]
    src += biz_src
    body = re.sub(r"(?m)^## #\.", lambda m, k=iter(range(1, 20)): f"## {next(k)}.", body)
    facts = [["한 달 뒤 주가가 어디쯤일지 독자가 한눈에 알 수 있습니까?", f"{nm}의 1개월 목표가는 {money(m['median'], cur)}다. 실제 가격이 {money(m['lo'], cur)}에서 {money(m['hi'], cur)} 사이에서 끝날 확률은 30%로 본다.", "사이에서 끝날 확률은 30%"],
             ["목표가에서 산식의 몫과 사람의 몫을 나누어 적었습니까?", f"산식만으로 낸 12개월 기준 예측은 {money(y['quant']['median'], cur)}이고, 종목팀의 의견까지 얹은 회사 목표가가 {tp}다.", "의견까지 얹은 회사 목표가"],
             ["앞으로의 수요와 공급, 시장이 이미 반영한 기대를 목표가와 이어서 적었습니까?", "목표가를 움직인 까닭은 " + ", ".join(f"{k} {v:+.1f}%p" for k, v in y["drivers"].items()) + "다." if y.get("drivers") else "수요와 공급, 시장이 이미 반영한 기대가 목표가를 몇 % 움직였는지는 담당자들이 아직 나눠 적지 않았다.", "목표가를 움직인 까닭은" if y.get("drivers") else "아직 나눠 적지 않았다"],
             ["이 판단이 틀렸다고 볼 조건이 본문에 있습니까?", f"종가가 재검토선({money(g_lo, cur)}~{money(g_hi, cur)})을 벗어나면 이 노트의 전제를 다시 본다.", "이 노트의 전제를 다시 본다"]]
    k = sum(map(ord, t)) % 4
    facts = [["12개월 목표가를 가격 하나로 적었습니까?", f"{nm}의 12개월 목표가는 {tp}다.", f"목표가는 {tp}"]] + facts[k:] + facts[:k]  # 목표가가 먼저고, 그다음에 묻는 것은 종목마다 다르다
    return publish(f"note-{t.lower()}-{px['d'][-1]}-b{quant.BAND}-{STYLE}{'-r' if AGAIN.get(t) == px['d'][-1] else ''}", "notes", f"{nm} 예측 노트", f"{nm}: {thesis}, 12개월 목표가 {tp}" if thesis else f"{nm} 12개월 목표가 {tp}, {head}", s["senior"], body, src, [t],
                   [{"ticker": t, "hz": h, "median": L[h]["median"], "p_up": L[h]["p_up"]} for h in ("1m", "3m", "12m")], "cio", {"chart": t}, reviewer=f"head_{s['desk']}", facts=facts)


def oil(stocks, day):
    w, b, g = feeds.macro("WTI"), feeds.macro("BRENT"), feeds.macro("RBOB")
    if not w or not b:
        return None
    c, d = w["c"], b["c"]
    S = quant.Series(w)
    i = len(c) - 1
    f = {h: quant.baseline_at(S, i, h, n) for h, n in (("1w", 5), ("1m", 21), ("3m", 63))}
    rng_ = {h: (c[-1] * math.exp(-quant.ZB * x["sigma"]), c[-1] * math.exp(quant.ZB * x["sigma"])) for h, x in f.items()}
    B = sorted(((s, beta(market.load(s["ticker"]), "WTI")) for s in stocks if market.load(s["ticker"])), key=lambda x: -abs(x[1][1]) if x[1] else 0)
    B = [(s, x) for s, x in B if x]
    crack = g["c"][-1] * 42 - c[-1] if g else None
    ma = sum(c[-200:]) / len(c[-200:])
    r20 = ret(c, 20)
    title = f"WTI 유가는 최근 20거래일 동안 {P(r20)} 움직여 ${c[-1]:.2f}, 한 달 뒤에는 ${rng_['1m'][0]:.0f}~${rng_['1m'][1]:.0f} 안에 있을 확률이 {quant.BAND}%다"
    row = lambda n, x: f"| {n} | ${x[-1]:.2f} | {P(ret(x, 1))} | {P(ret(x, 5))} | {P(ret(x, 20))} | {P(ret(x, 250))} |"
    body = f"""핵심 요약: WTI는 ${c[-1]:.2f}, 브렌트유는 ${d[-1]:.2f}다 [1]. WTI는 200일 평균 ${ma:.2f}보다 {abs((c[-1] / ma - 1) * 100):.1f}% {'위' if c[-1] >= ma else '아래'}에 있다. 한 달 뒤 가격이 ${rng_['1m'][0]:.2f}~${rng_['1m'][1]:.2f} 안에 있을 확률은 {quant.BAND}%로 추정한다. 방향은 내지 않는다.

## 1. 가격
| 품목 | 최근 | 1일 | 5일 | 20일 | 250일 |
| --- | --- | --- | --- | --- | --- |
{row('WTI', c)}
{row('브렌트유', d)}
{row('휘발유(갤런)', g['c']) if g else ''}

## 2. 스프레드와 정제 마진으로 본 수급
브렌트유와 WTI의 차이는 ${d[-1] - c[-1]:.2f}이고, 최근 60거래일 평균은 ${sum(x - y for x, y in zip(d[-60:], c[-60:])) / 60:.2f}다 [1]. 차이가 벌어진다는 것은 미국 밖의 공급이 상대적으로 빠듯하다는 뜻으로 읽는다.{f" 휘발유 선물로 어림한 정제 마진은 배럴당 ${crack:.2f}다. 마진이 두꺼우면 정유사가 원유를 더 사들일 이유가 생긴다." if crack else ''}

## 3. 예측 구간
| 기간 | {quant.BAND}% 범위 |
| --- | --- |
{chr(10).join(f"| {HZN[h]} | ${a:.2f}~${z:.2f} |" for h, (a, z) in rng_.items())}
방향을 내지 않는 이유는 두 가지다. 첫째, 유가는 재고 발표와 지정학 소식에 크게 흔들린다. 둘째, 과거 가격만으로 유가의 방향을 맞힐 수 있다는 근거를 아직 확인하지 못했다.

## 4. 분석 대상 종목 가운데 유가와 가장 같이 움직인 종목
| 종목 | WTI 10% 상승 시 평균 반응 | 상관 |
| --- | --- | --- |
{chr(10).join(f"| {s['name']}({s['ticker']}) | {x[0] * 10:+.1f}% | {x[1]:+.2f} |" for s, x in B[:6])}
최근 250거래일 일간 자료다 [1]. {'상관이 모두 0.2를 밑돈다. 즉 지금 분석 대상 종목에는 유가에 직접 반응하는 종목이 거의 없고, 유가의 영향은 물가와 금리를 거쳐 간접적으로 전해진다고 보는 것이 타당하다.' if all(abs(x[1]) < 0.2 for _, x in B[:6]) else '상관이 0.2를 넘는 종목은 유가 급변일에 재검토선을 넘었는지 먼저 점검한다.'}

## 5. 다음에 볼 것
- 미국 주간 원유 재고 발표와 OPEC+ 회의. 일정과 재고 자료는 아직 연동되지 않았다.
- 브렌트-WTI 차이가 60일 평균에서 2달러 넘게 벌어지는지.

## 출처
"""
    return publish(f"oil-{w['d'][-1]}-{STYLE}", "trends", "유가 리포트", title, "oil_0", body, [{"n": 1, "name": "Yahoo Finance", "what": "WTI·브렌트유·휘발유 선물 일봉", "url": w["source"]}],
                   [s["ticker"] for s, _ in B[:3]], [], "ce", reviewer="head_macro", facts=one_day("WTI", c))


def macro_rep(stocks):
    m = {k: feeds.macro(k) for k in feeds.MACRO}
    if not m["SPX"]:
        return None
    rows, x = [], {}
    for k, (_, nm) in feeds.MACRO.items():
        if not m[k]:
            continue
        c = m[k]["c"]
        x[k] = c
        diff = lambda n: f"{c[-1] - c[-1 - n]:+.2f}%p" if k == "US10Y" else P(ret(c, n))
        v = f"{c[-1]:.2f}%" if k == "US10Y" else f"{c[-1]:,.2f}"
        rows.append(f"| {nm} | {v} | {diff(1)} | {diff(20)} | {diff(250)} |")
    above = [s for s in stocks if (c := market.load(s["ticker"])["c"]) and c[-1] > sum(c[-200:]) / len(c[-200:])]
    vix = x.get("VIX", [0])[-1]
    pct = sum(v <= vix for v in x["VIX"]) / len(x["VIX"]) * 100 if "VIX" in x else None
    ty = x["US10Y"][-1] - x["US10Y"][-21] if "US10Y" in x else 0
    title = f"미국 10년물 금리 {x['US10Y'][-1]:.2f}%, 변동성 지수(VIX) {vix:.1f}. 분석 대상 {len(stocks)}종목 가운데 {len(above)}종목이 200일 평균보다 높다"
    B = sorted(((s, beta(market.load(s["ticker"]), "US10Y")) for s in stocks), key=lambda z: z[1][1] if z[1] else 0)
    B = [(s, b) for s, b in B if b]
    body = f"""핵심 요약: 미국 10년물 금리는 {x['US10Y'][-1]:.2f}%로 20거래일 동안 {ty:+.2f}%p 움직였다 [1]. 변동성 지수는 {vix:.1f}로 최근 3년 가운데 {pct:.0f}% 지점이다. 분석 대상 종목의 {len(above) / len(stocks) * 100:.0f}%가 200일 평균 위에 있다.

## 1. 지표
| 지표 | 최근 | 1일 | 20일 | 250일 |
| --- | --- | --- | --- | --- |
{chr(10).join(rows)}

## 2. 변동성 지수로 본 시장의 경계 수준
{'변동성 지수가 낮은 편이다. 즉 시장이 앞으로의 흔들림을 작게 보고 있다는 뜻이다. 이런 시기에 나쁜 소식이 나오면 가격이 크게 반응하는 경우가 있으므로, 조용할수록 반증 조건을 더 자주 확인한다.' if pct < 35 else '변동성 지수가 높은 편이다. 시장이 이미 큰 흔들림을 예상하고 있으므로 나쁜 소식의 추가 충격은 상대적으로 작을 수 있다. 다만 그만큼 예측 구간은 넓게 잡힌다.' if pct > 70 else '변동성 지수는 중간 수준으로, 한쪽으로 기운 신호는 아니다.'}

## 3. 금리에 가장 민감했던 종목
| 종목 | 10년물 0.1%p 상승 시 평균 반응 | 상관 |
| --- | --- | --- |
{chr(10).join(f"| {s['name']}({s['ticker']}) | {b[0] * 10:+.2f}% | {b[1]:+.2f} |" for s, b in B[:4] + B[-3:])}
위의 네 종목은 금리가 오른 날 약했고, 아래의 세 종목은 강했거나 덜 약했다. 최근 250거래일의 일간 자료로 잰 값이며, 같이 움직였다는 기록일 뿐 원인을 뜻하지는 않는다.

## 4. 200일 평균 위에 있는 종목
{', '.join(f"{s['name']}({s['ticker']})" for s in above) or '없다'}.

## 출처
"""
    return publish(f"macro-{m['SPX']['d'][-1]}-{STYLE}", "trends", "거시 리포트", title, "head_macro", body, [{"n": 1, "name": "Yahoo Finance", "what": "지수·금리·환율·원자재 일봉", "url": "https://finance.yahoo.com/markets/"}],
                   [s["ticker"] for s, _ in B[:3]], [], "ce", facts=one_day("S&P 500", m["SPX"]["c"]))  # 거시과장이 쓰고 그 라인의 수석 이코노미스트가 검토와 결재를 한다


READ = {  # 주제별로 '무엇을 노린 말인가'를 볼 때 던지는 질문과 확인 신호. 해석은 모두 가설(등급 C)
    "금리·연준": ("금리 이야기는 시장보다 연준을 향한 압박이거나, 자기 정책의 비용을 돌리는 말일 수 있다", "발언 뒤 10년물 금리가 실제로 같은 방향으로 움직였는지"),
    "관세·무역": ("관세 언급은 시행 예고라기보다 협상 카드일 때가 있다", "공식 문서와 시행일이 나왔는지, 말로만 끝났는지"),
    "반도체·수출통제": ("공급자는 규제의 피해를, 정책 쪽은 안보를 앞세운다. 어느 쪽 말인지에 따라 뜻이 반대가 된다", "허가 대상 품목 목록이 바뀌었는지"),
    "AI 안전": ("안전을 강조하는 말은 규칙을 먼저 정하려는 포석이자 경쟁사와의 차별화일 수 있다", "같은 시기에 규제안 의견서나 제품 정책이 바뀌었는지"),
    "규제·소송·청문회": ("청문회와 소송 국면의 발언은 투자자보다 당국과 여론을 향한다", "일정과 요구 자료, 합의 여부"),
    "자금·상장·지분": ("지분과 자금 이야기가 늘면 조달이나 지배구조 변화가 가까울 수 있다", "공시로 확인되는 수량과 가격"),
    "전력·데이터센터": ("전력 부족을 말하는 것은 투자 확대의 명분이자 지연의 사전 설명일 수 있다", "설비투자 계획과 실제 집행액의 차이"),
    "제품·기술": ("출시 일정 언급은 기대 관리일 수 있다. 날짜가 빠진 말은 약한 약속이다", "날짜와 가격이 붙은 공식 발표가 뒤따르는지"),
    "우주·위성": ("발사와 위성 이야기는 정부 계약과 상장 기대에 함께 걸려 있다", "계약 공고와 발사 허가"),
    "고용·일자리": ("일자리 발언은 비용 절감의 예고일 수도, 정치권을 달래는 말일 수도 있다", "채용 공고와 인력 공시"),
    "안보·전쟁": ("안보를 앞세운 말은 정부 예산을 겨냥할 때가 많다", "예산안과 계약 규모"),
    "중국": ("중국 언급은 매출 위험의 고백이거나 규제 완화 요청일 수 있다", "지역별 매출과 허가 결과"),
}


FED = ("연준 인사의 말은 다음 회의의 표 계산을 미리 보여 주는 신호일 수 있다. 같은 사람이 지난번에 쓴 표현과 달라진 곳을 본다", "다음 회의의 점도표와 의사록 문구")


def voices_rep(stocks):
    v, prev = feeds.voices()
    if not v:
        return None
    nm = {s["ticker"]: s["name"] for s in stocks}
    ppl = [p for p in v["people"] if p["n"] >= 5 and p["topics"] and p["topics"][0]["share"] >= 10]
    if not ppl:
        return None
    old = {p["name"]: {t["topic"]: t["share"] for t in p["topics"]} for p in (prev or {}).get("people", [])}
    tot = {}
    for p in ppl:
        for t in p["topics"]:
            tot[t["topic"]] = tot.get(t["topic"], 0) + t["n"]
    hot = sorted(tot, key=lambda t: -tot[t])[:3]
    sec, low, src = [], [], [{"n": 1, "name": "Google 뉴스 검색", "what": "인물별 최근 이틀 보도", "url": "https://news.google.com/"}]
    import sources
    SAID, FS = said(), sources.fedspeech()
    for p in ppl:
        a = p["topics"][0]
        ln = []
        for x in p["links"][:3]:
            n = len(src) + 1
            src.append({"n": n, "name": x["source"], "what": f"{p['name']} · {', '.join(x['topics'])} · {x['at'][5:16].replace('T', ' ')}", "url": x["url"]})
            ln.append(f"[{n}]")
        mix = ", ".join(f"{t['topic']} {t['share']}%" for t in p["topics"])
        cov = f"{NL}- 연결 종목: {', '.join(f'{nm[t]}({t})' for t in p['tickers'] if t in nm)}" if any(t in nm for t in p["tickers"]) else ""
        what = []  # 무슨 말을 했는지: 담당자가 원문을 읽고 옮긴 것, 연준은 누리집의 연설 목록
        for x in SAID.get(p["name"], []):
            n = len(src) + 1
            src.append({"n": n, "name": "발언 원문", "what": f"{p['name']} · {str(x['at'])[:10]}", "url": x["url"]})
            what.append(f"- 확인한 발언 ({str(x['at'])[5:10].replace('-', '.')}): {str(x['said'])[:220]} [{n}]")
        if p["name"].startswith("연준"):
            for x in FS[:4]:
                n = len(src) + 1
                src.append({"n": n, "name": "미국 연방준비제도", "what": f"{x['who']} 연설 · {x['date']}", "url": x["url"]})
                what.append(f"- 연준 누리집에 실린 연설 ({x['date'][5:].replace('-', '.')}): {x['who']}, \"{x['title']}\" [{n}]. 제목과 일시까지 확인했고 연설문의 문장은 옮기지 않았다.")
        if not what:  # 말한 내용을 모르면 해석하지 않는다
            low.append(f"- {p['name']}: 보도 {p['n']}건, {mix}. 원문 보도 {' '.join(ln)}")
            continue
        r = FED if p["name"].startswith("연준") and a["topic"] == "금리·연준" else READ[a["topic"]]
        chg = ""
        if p["name"] in old:
            was = old[p["name"]].get(a["topic"], 0)
            chg = f" 직전 수집 때 이 주제의 비중은 {was}%였다." if abs(a["share"] - was) >= 8 else " 직전 수집과 주제 비중이 비슷하다."
        tone = "부정적 낱말이 더 많았다" if p["tone"] < -0.1 else "긍정적 낱말이 더 많았다" if p["tone"] > 0.1 else "어느 한쪽으로 기울지 않았다"
        hyp = f"- 행간 (가설, 등급 C): {r[0]}.{NL}- 확인할 신호: {r[1]}.{NL}" if SAID.get(p["name"]) else f"- 해석: 연설 제목만으로는 무슨 말을 했는지 알 수 없어 해석을 달지 않는다.{NL}"  # 읽은 말에만 해석을 단다
        sec.append(f"""## {p['name']}
{NL.join(what)}
- 보도: 최근 이틀 {p['n']}건, {mix} [1]. 제목의 어조는 {tone}.{chg}
{hyp}- 원문 보도: {' '.join(ln)}{cov}""")
    known = len(sec)
    if low:
        sec.append("## 보도량만 센 인물 (발언 내용은 확인하지 못함)" + NL + "아래 인물은 무슨 말을 했는지 원문으로 확인하지 못했다. 그래서 건수와 주제만 적고 해석은 달지 않는다." + NL + NL.join(low))
    body = f"""핵심 요약: 추적 인물 {len(ppl)}명 가운데 무슨 말을 했는지 원문이나 공식 목록으로 확인한 사람은 {known}명이다. 나머지 {len(ppl) - known}명은 최근 이틀 보도의 건수와 주제만 셌다 [1]. 보도 {sum(p['n'] for p in ppl)}건에서 가장 많이 나온 주제는 {josa(', '.join(hot), '이다', '다')}. 행간 해석은 담당자가 발언 원문을 읽은 사람에게만 달았고 근거 등급은 모두 C다. 예측 수치에는 넣지 않는다.

{(NL + NL).join(sec)}

## 한계
- X와 Threads의 원문은 직접 수집하지 못한다. 두 서비스 모두 공식 수집 통로에 계정 인증이나 비용이 필요하다. 그 자리는 열려 있는 커뮤니티(Hacker News, Bluesky, StockTwits)에서 글이 몇 건이고 어조가 어느 쪽인지 세어 메운다. 글 내용은 저장하지 않는다. 발언 내용은 담당자가 공개 원문을 찾아 읽은 것만 싣는다.
- 같은 사건을 여러 매체가 다루면 건수가 부풀려진다. 건수는 관심의 크기이지 중요도가 아니다.

## 출처
"""
    day = v["at"][:10]
    return publish(f"voices-{day}-{STYLE}", "trends", "주요 인사 발언 보도", f"주요 인사 보도의 중심은 {hot[0]}. {len(ppl)}명 가운데 발언을 확인한 사람은 {known}명", "sns_0", body, src,
                   sorted({t for p in ppl for t in p["tickers"] if t in nm}), [], "cio", reviewer="reg_0",
                   facts=[["건수만으로는 그 사람이 무슨 말을 했는지 알 수 없습니다. 보도량이 많다는 것을 중요하다는 뜻으로 읽지 않게 적었습니까?", f"보도가 가장 많았던 인물은 {max(ppl, key=lambda p: p['n'])['name']}({max(p['n'] for p in ppl)}건)이지만, 건수는 같은 일을 여러 매체가 받아 쓴 횟수이기도 하다. 발언을 확인하지 못한 {len(ppl) - known}명에 대해서는 이 리포트로 어떤 판단도 하지 않는다.", "어떤 판단도 하지 않는다"]])


def daily(stocks, desks, bt, vo, day, prev_rows):
    R = [(s, latest(s["ticker"]), market.load(s["ticker"])) for s in stocks]
    R = [x for x in R if x[2] and "12m" in x[1]]
    R.sort(key=lambda x: (-x[1]["12m"]["p_up"], -x[1]["12m"]["median"] / x[1]["12m"]["base"]))
    mv = sorted(R, key=lambda x: -abs(ret(x[2]["c"], 1) or 0))
    up = sum((ret(x[2]["c"], 1) or 0) > 0 for x in R)
    top, bot = R[0], R[-1]
    agg = quant.aggregate([r for v in bt.values() for r in v if r["hz"] != "open"])
    w, t = feeds.macro("WTI"), feeds.macro("US10Y")
    if not (w and t):
        return None
    rows = "\n".join(f"| {s['name']}({s['ticker']}) | {money(px['c'][-1], s['currency'])} | {P(ret(px['c'], 1))} | {money(L['12m']['median'], s['currency'])} | {P((L['12m']['median'] / L['12m']['base'] - 1) * 100)} | {money(L['1m']['median'], s['currency'])} | {L['3m']['p_up']}% | {L['12m']['p_up']}% | {L['12m']['conf']} |" for s, L, px in R)
    dk = []
    for did, d in desks.items():
        q = [x for x in R if x[0]["desk"] == did]
        if q:
            r20 = sum(ret(x[2]["c"], 20) or 0 for x in q) / len(q)
            b = max(q, key=lambda x: ret(x[2]["c"], 20) or -99)
            z = min(q, key=lambda x: ret(x[2]["c"], 20) or 99)
            dk.append(f"{d['name']} 데스크({len(q)}종목)는 최근 20거래일 평균 {P(r20)} 움직였다. 이 가운데 {b[0]['name']}({P(ret(b[2]['c'], 20))})의 흐름이 가장 좋았고 {z[0]['name']}({P(ret(z[2]['c'], 20))})가 가장 약했다.")
    hv = [p for p in (vo or {}).get("people", []) if p["topics"]][:3]
    m0 = mv[0]
    c0 = ret(m0[2]["c"], 1)
    tchg = t["c"][-1] - t["c"][-21]
    body = f"""핵심 요약: 분석 대상 종목 {len(R)}개 가운데 직전 거래일에 오른 종목은 {up}개, 내린 종목은 {len(R) - up}개였다 [1]. 가장 크게 움직인 종목은 {m0[0]['name']}({m0[0]['ticker']})로 {P(c0)}였다. 12개월 상승 확률은 {top[0]['name']} {top[1]['12m']['p_up']}%가 가장 높고 {bot[0]['name']} {bot[1]['12m']['p_up']}%가 가장 낮다. 다만 이 차이는 대부분 종목별 변동성의 차이에서 나오므로, 상승 확률 순위를 종목의 우열로 읽어서는 안 된다.

## 1. 전 종목 예측표
표는 12개월 상승 확률이 높은 순서다. 목표가는 그날의 종가를 가격 하나로 짚은 것이다. 산식의 기준 예측에 종목팀이 낸 의견을 얹어 정하며, 틀리면 틀린 대로 채점한다.

| 종목 | 종가 | 1일 | 12개월 목표가 | 지금보다 | 1개월 목표가 | 3개월 후 오를 확률 | 12개월 후 오를 확률 | 신뢰도 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
{rows}

## 2. 데스크별 흐름
{chr(10).join(dk)}

## 3. 거시와 유가
미국 10년물 금리는 {t['c'][-1]:.2f}%로 20거래일 동안 {tchg:+.2f}%p 움직였고, WTI는 ${w['c'][-1]:.2f}로 같은 기간 {P(ret(w['c'], 20))} 움직였다 [2]. {'금리가 오르는 동안에는 이익이 먼 미래에 몰린 성장주의 값이 더 크게 깎이는 경향이 있으므로, 신성장·반도체 데스크부터 점검한다.' if tchg > 0.1 else '금리가 내려가는 동안에는 성장주에 유리한 환경이 이어지는 경향이 있으나, 이것만으로 방향을 판단하지는 않는다.' if tchg < -0.1 else '금리 움직임이 크지 않아 거시 쪽에서 판단을 바꿀 신호는 없다.'} 자세한 내용은 거시 리포트와 유가 리포트에 있다.

## 4. 주요 인사 보도
{chr(10).join(f"{p['name']} 관련 보도는 이틀 동안 {p['n']}건이었고, 중심 주제는 {josa(p['topics'][0]['topic'], '이었다', '였다')}." for p in hv) or '이번 실행에서는 보도를 받지 못했다.'} 건수만으로는 방향을 알 수 없어 수치에 바로 넣지 않았고, 담당자가 주가에 닿는다고 판단한 사안만 담당자 의견으로 예측에 반영한다.

## 5. 산식의 성적
최근 500거래일 소급 채점에서 방향 적중률은 {agg['hit']}%, 30% 범위에 든 비율은 {agg['cover']}%였다 [1]. 기준선 대비 값은 {agg['skill']:+.3f}로, 산식만으로는 '가격이 그대로일 것'이라는 예측보다 크게 낫지 않았다. 그래서 회사 목표가에는 종목팀이 직접 낸 목표가를 얹는다. 그것이 산식보다 실제 가격에 가까웠는지는 만기가 오는 대로 성적표에서 따로 센다.

## 출처
"""
    mover = f"{m0[0]['name']} {P(c0)}"
    return publish(f"daily-{day.isoformat()}-{STYLE}", "daily", "AURUM 데일리", f"{up}종목 오르고 {len(R) - up}종목 내린 하루, 가장 크게 움직인 종목은 {mover}", "cio", body,
                   [{"n": 1, "name": "Yahoo Finance", "what": "종목별 일봉", "url": "https://finance.yahoo.com/"}, {"n": 2, "name": "Yahoo Finance", "what": "금리·유가 일봉", "url": "https://finance.yahoo.com/markets/"}],
                   [x[0]["ticker"] for x in R], [{"ticker": x[0]["ticker"], "hz": "12m", "median": x[1]["12m"]["median"], "p_up": x[1]["12m"]["p_up"]} for x in R[:5]], "chairman", reviewer="vc", facts=one_day(m0[0]["name"], m0[2]["c"]))  # CIO가 쓰고 부회장이 검토해 회장이 결재한다 (같은 C-Level끼리는 보고하지 않는다)


BANNED = ["사야 한다", "팔아야 한다", "매수하라", "반드시 오른다", "확실하다", "무조건", "보장", "강력 추천", "급등 임박", "놓치면", "귀추가 주목", "지켜볼 필요가 있다",
          "추이가 관건", "놀라운", "압도적", "혁신적인", "역대급", "대박", "종합적으로 볼 때", "결론적으로", "다양한 측면에서", "기대된다", "에 있어서", "의 그림은", "를 웅변한다", "!"]


def lint(text):
    """voice-style.md A-6 금지 표현 검사. 걸린 표현 목록을 돌려준다."""
    return [b for b in BANNED if b in text]


def personal(s, author, A, heard, tone, head, verdict, day):
    """개인 애널리스트 리포트. 수치는 원장과 수집 자료 그대로, 판단은 작성자 개인의 관점(사내 시뮬레이션 상태)이다.
    verdict: [(단계, 결과, 메모)] 사내 결재 기록(시뮬레이션)."""
    t, nm, cur, px = s["ticker"], s["name"], s["currency"], market.load(s["ticker"])
    L = latest(t)
    if not px or "12m" not in L:
        return None
    c = px["c"]
    y, m = L["12m"], L["1m"]
    yq = y["quant"]
    g_lo, g_hi = quant.guard(m)
    qv = max(-1, min(1, (yq["p_up"] - 50) / 25))
    gap = A["view"] - qv
    more = gap > 0
    r60 = ret(c, 60)
    spx = feeds.macro("SPX")
    s60 = ret(spx["c"], 60) if spx else None
    tend = author["tendency"]
    style = "추세를 따르는 편" if tend["trend"] > 0.25 else "흐름을 거슬러 보는 편" if tend["trend"] < -0.25 else "추세와 역발상 사이에서 균형을 잡는 편"
    t_title = author["title"]
    tt = josa(t_title, "은", "는")
    dirw = "조금 더 낙관적으로" if more else "한 걸음 물러서서"
    title = f"{josa(nm, '이', '가')} 1년 뒤 지금보다 올라 있을 확률, 산식은 {yq['p_up']}%라지만 나는 {dirw} 본다"
    strong = r60 is not None and s60 is not None and r60 > s60
    gap60 = abs(r60 - s60) if r60 is not None and s60 is not None else None
    if gap60 is None:
        first = "최근 석 달의 상대 수익률은 지수 자료가 없어 비교하지 못했다."
    elif more:
        first = (f"석 달 동안 {nm}의 주가는 지수보다 {gap60:.1f}%p 강했고 [1][2], 작성자는 이런 흐름이 조금 더 이어지는 쪽에 무게를 둔다." if strong else
                 f"석 달 동안 {nm}의 주가는 지수보다 {gap60:.1f}%p 약했지만 [1][2], 작성자는 이 낙폭의 일부가 되돌려지는 쪽에 무게를 둔다.")
    else:
        first = (f"석 달 동안 {nm}의 주가는 지수보다 {gap60:.1f}%p 강했다 [1][2]. 그만큼 되돌림이 나올 여지도 커졌다고 본다." if strong else
                 f"석 달 동안 {nm}의 주가는 지수보다 {gap60:.1f}%p 약했고 [1][2], 이 약세가 곧 멈춘다고 볼 근거는 아직 보이지 않는다.")
    desk = {x["ticker"] for x in market_desk(s)}
    news = [h for h in heard if set(h.get("tickers", [])) & ({t} | desk)]
    second = ("둘째, 같은 데스크에서 공유된 소식도 참고했다. " + " ".join(h["text"].rstrip(".") + " [1]." for h in news[:2]) + " 업종 전체의 분위기를 보여 주는 단서이지, 이 종목의 방향을 정하는 근거는 아니다.") if news else         "둘째, 이번 주 사내 회의와 커피챗에서 이 종목과 직접 관련된 새 소식은 나오지 않았다. 그래서 판단은 가격 흐름에 더 기대고 있다."
    counter = ("지수보다 강했던 흐름은 되돌려질 수 있고, 추세를 연장한 산식은 소급 채점에서 오히려 성적이 나빴다." if more else
               "장기 기대수익이라는 사전 가정은 지금까지 소급 채점에서 크게 틀리지 않았고, 신중론이 틀리면 오르는 구간을 놓치게 된다.")
    body = f"""핵심 요약: {tt} {nm}({t})의 12개월 전망을 퀀트 기준 예측(상승 확률 {yq['p_up']}%, 예상 가격 {money(yq['median'], cur)})보다 {dirw} 본다. 근거는 주가 흐름, 사내에서 공유된 소식, 그리고 작성자 자신의 분석 성향 세 가지다. 다만 이 판단은 개인 의견이며 근거 등급은 C다. 회사 예측 원장의 수치는 바꾸지 않는다.

## 1. 들어가며
퀀트 기준 예측은 모든 종목에 같은 장기 기대수익(연 6%)을 더하고, 종목마다 다른 것은 변동성뿐이다. 그렇다면 {nm}에 대해서도 그 가정이 그대로 맞다고 볼 수 있는가? 이 리포트는 그 질문에 대한 담당 수석의 답이다. 산식이 보지 못하는 것을 사람이 보탤 수 있는지 확인하는 것이 개인 리포트의 목적이며, 그 성적은 조정 가동 뒤 원장에서 따로 채점한다.

## 2. 숫자가 말하는 것
{nm}의 종가는 {money(c[-1], cur)}이고, 회사의 12개월 목표가는 {money(y['median'], cur)}다 [1]. 산식이 낸 1개월 상승 확률은 {m['quant']['p_up']}%, 12개월은 {yq['p_up']}%다. 즉 산식은 짧은 기간에서는 방향을 거의 말하지 않고, 긴 기간에서만 오르는 쪽으로 기운다.

{band_table({"1m": m, "12m": y}, cur, ("1m", "12m"))}

## 3. 작성자의 판단과 근거
본 리포트의 판단은 산식보다 {'낙관적으로' if more else '신중하게'} 보는 것이 타당하다는 것이다. 첫째, {first} {second} 셋째, 작성자는 {style}이다. 이 성향은 판단에 영향을 주므로 독자가 감안할 수 있도록 밝혀 둔다. 참고로 이번 주 사내 회의의 결론은 {josa("'" + tone + "'", '이었다', '였다')}.

## 4. 반론
물론 반대로 볼 근거도 있다. {counter} 따라서 이 판단의 확신은 '보통' 이하로 둔다.

## 5. 판단을 바꿀 조건
종가가 재검토선인 {money(g_lo if more else g_hi, cur)}{' 아래로 내려가' if more else ' 위로 올라가'} 닷새 연속 머물면 이 판단을 거두고 산식의 값으로 돌아간다.

## 출처
"""
    hits = lint(body)
    for b in hits:
        body = body.replace(b, "")
    appr = [{"who": author["id"], "step": "기안", "result": "기안", "note": "스크립트가 수집 수치와 작성자 상태로 작성"},
            {"who": author["id"], "step": "자체 퇴고 (금지 표현 검사)", "result": "수정" if hits else "통과", "note": f"금지 표현 {len(hits)}건" + (f": {', '.join(hits)}" if hits else "")}]
    for step, res, note_ in verdict:
        appr.append({"who": head if "과장" in step else "comp_1", "step": ("전결" if "과장" in step and res != "반려" else "검토" if "과장" in step else "협조 (컴플라이언스)") + " (사내 시뮬레이션)", "result": res, "note": f"{step}: {note_}"})  # 개인 리포트는 과장 전결
    appr.sort(key=lambda a: a["step"].startswith("전결"))  # 협조는 중간 경로, 전결이 마지막이다 (오너 지시)
    rid = f"personal-{t.lower()}-{day.isoformat()}-{author['id']}"
    p = DATA / "reports" / "personal" / f"{rid}.json"
    if p.exists():
        return None
    now = now_kst()
    write_json(p, {"id": rid, "kind": "personal", "kind_name": f"개인 리포트 · {t_title}", "title": title, "date": now.date().isoformat(), "published_at": now.isoformat(timespec="minutes"),
                   "author": author["id"], "tickers": [t], "body": body, "disclaimer": DISCLAIMER + " 개인 리포트는 작성자 개인의 관점이며 회사 예측과 다를 수 있습니다.",
                   "sources": [{"n": 1, "name": "Yahoo Finance", "what": f"{nm} 일봉과 예측 원장", "url": px["source"]}, {"n": 2, "name": "Yahoo Finance", "what": "S&P 500 일봉", "url": "https://finance.yahoo.com/markets/"}],
                   "related": [{"ticker": t, "hz": "12m", "median": y["median"], "p_up": y["p_up"]}], "approval": appr, "personal": {"view": A["view"], "quant_view": round(qv, 2), "gap": round(gap, 2)}})
    return rid


def market_desk(s):
    from common import COMPANY
    return [x for x in read_json(COMPANY / "universe.json")["stocks"] if x["desk"] == s["desk"]]


def write_personal(stocks, day):
    """그날 관점이 산식과 가장 크게 벌어진 수석 세 명이 개인 리포트를 낸다. 과장 검토는 사내 시뮬레이션의 결재 결과를 따른다."""
    from common import COMPANY, rng
    st = read_json(DATA / "society" / "state.json")
    rec = read_json(DATA / "society" / "days" / f"{day.isoformat()}.json")
    if not st or not rec or day.weekday() >= 5:
        return []
    roster = {s["id"]: s for s in read_json(COMPANY / "roster.json")["staff"]}
    cand = []
    for s in stocks:
        L = latest(s["ticker"])
        a = st["agents"].get(s["senior"])
        if not a or "12m" not in L:
            continue
        qv = max(-1, min(1, (L["12m"]["p_up"] - 50) / 25))
        cand.append((abs(a["view"] - qv) * (0.5 + roster[s["senior"]]["tendency"]["conviction"]) + st["bonus"].get(s["senior"], 0) / 20, s))
    cand.sort(key=lambda x: -x[0])
    tone = next((m["tone"] for m in reversed(rec["meetings"]) if m["title"] in ("과장급 회의", "실무자 회의")), "중립")
    tone = {"낙관": "조금 낙관 쪽", "신중": "신중론", "중립": "기존 판단 유지"}.get(tone, tone)
    out = []
    for _, s in cand[:3]:
        a, au = st["agents"][s["senior"]], roster[s["senior"]]
        head = f"head_{s['desk']}"
        ok_rate = a["ok"] / max(1, a["ok"] + a["no"])
        first_ok = rng("personal", day.isoformat(), s["ticker"]).random() < ok_rate
        verdict = [("과장 검토", "통과" if first_ok else "반려", "결론과 제목 일치" if first_ok else "반론 절이 약하다는 지적")]
        if not first_ok:
            verdict += [("수정 후 과장 재검토", "통과", "반론 절 보강 확인")]
        verdict += [("컴플라이언스 관문", "통과", "개인 의견 표시와 면책 문구 확인")]
        rid = personal(s, au, a, rec.get("items", []), tone, head, verdict, day)
        if rid:
            out.append(rid)
    return out


def write_all(stocks, desks, bt, day):
    vo, _ = feeds.voices()
    peers = {}
    for s in stocks:
        L = latest(s["ticker"])
        peers.setdefault(s["desk"], []).append((s["ticker"], L["12m"]["p_up"] if "12m" in L else 0))
    rank = [t for t, _ in sorted(((t, p) for v in peers.values() for t, p in v), key=lambda x: -x[1])]
    out = [note({**s, "desk_name": desks[s["desk"]]["name"] + " 데스크"}, bt, peers, vo, rank) for s in stocks if market.load(s["ticker"])]
    out += [oil(stocks, day), macro_rep(stocks), voices_rep(stocks), daily(stocks, desks, bt, vo, day, None)]
    return [x for x in out if x]
