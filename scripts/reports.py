"""예측 리포트 자동 작성. 원장과 수집 자료의 수치로만 쓴다. 발행된 리포트는 고치지 않는다.

- note: 종목별 예측 노트 (23건, 새 종가가 나올 때마다)
- daily: AURUM 데일리 (통합), oil: 유가 리포트, macro: 거시 리포트, voices: 주요 인사 발언 보도 리포트
"""
import math

import feeds
import market
import quant
from common import DATA, DISCLAIMER, HORIZONS, now_kst, read_json, write_json

HZN = {h[0]: h[1] for h in HORIZONS}
P = lambda v: f"{v:+.1f}%"
money = lambda v, cur: f"{'€' if cur == 'EUR' else '$'}{v:,.2f}"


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


def publish(rid, kind, kind_name, title, author, body, sources, tickers=(), related=(), approver="qh", extra=None):
    p = DATA / "reports" / kind / f"{rid}.json"
    if p.exists():
        return None
    now = now_kst()
    write_json(p, {
        "id": rid, "kind": kind, "kind_name": kind_name, "title": title, "date": now.date().isoformat(), "published_at": now.isoformat(timespec="minutes"),
        "author": author, "tickers": list(tickers), "body": body, "disclaimer": DISCLAIMER, "sources": sources, "related": list(related),
        "approval": [{"who": author, "step": "작성 (스크립트 자동 작성, 담당자 명의)", "result": "작성"},
                     {"who": approver, "step": "상급자 확정", "result": "미가동", "note": "3단계 결재선 가동 전"},
                     {"who": "comp_1", "step": "컴플라이언스 관문", "result": "미가동", "note": "2단계 팩트체커 가동 전"}], **(extra or {})})
    return rid


def latest(t):
    return {r["hz"]: r for r in quant.read_ledger(t)}


def note(s, bt, peers, vo):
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
    pr = peers[s["desk"]]
    spx = feeds.macro("SPX")
    s60 = ret(spx["c"], 60) if spx else None
    # 제목: 이 종목에서 지금 가장 두드러진 사실 하나
    if ew > lg * 1.35:
        head = f"흔들림이 평소의 {ew / lg:.1f}배, 구간부터 봐야 할 때"
    elif dd > -4:
        head = f"52주 고점까지 {abs(dd):.1f}%, 오를 확률은 {y['p_up']}%"
    elif pos < 15:
        head = f"52주 저점 부근, 12개월 상승 확률은 {y['p_up']}%"
    elif r60 is not None and s60 is not None and abs(r60 - s60) > 12:
        head = f"석 달 동안 지수를 {abs(r60 - s60):.0f}%p {'앞섰다' if r60 > s60 else '밑돌았다'}, 12개월 상승 확률 {y['p_up']}%"
    elif ew < lg * 0.75 and L["1m"]["early"] is False:
        head = f"평소보다 조용하다, 한 달 구간은 {(m['hi'] / m['lo'] - 1) * 100:.0f}% 폭"
    else:
        head = f"12개월 중앙값 {money(y['median'], cur)}, 상승 확률 {y['p_up']}%"
    rows = "\n".join(f"| {HZN[h]} | {money(L[h]['median'], cur)} | {money(L[h]['lo'], cur)}~{money(L[h]['hi'], cur)} | {L[h]['p_up']}% | {L[h]['conf']}{' (과거 적중 %s%%)' % L[h]['conf_hit'] if L[h].get('conf_hit') else ''} |"
                     for h, *_ in HORIZONS if h in L and h not in ("open", "close"))
    sens = []
    for k, unit, step in (("SPX", "S&P 500이 1% 오른 날", 1), ("SOX", "반도체 지수가 1% 오른 날", 1), ("WTI", "WTI가 1% 오른 날", 1), ("US10Y", "10년물 금리가 0.1%p 오른 날", 0.1), ("DXY", "달러 지수가 1% 오른 날", 1)):
        b = beta(px, k)
        if b:
            eff = b[0] * step * (100 if k == "US10Y" else 1)
            sens.append((k, unit, eff, b[1]))
    sens.sort(key=lambda x: -abs(x[3]))
    srow = "\n".join(f"| {u} | {e:+.2f}% | {r:+.2f} | {'뚜렷함' if abs(r) >= 0.4 else '약함' if abs(r) >= 0.15 else '거의 없음'} |" for _, u, e, r in sens)
    tr = {h: quant.aggregate([r for r in bt.get(t, []) if r["hz"] == h]) for h in ("1w", "1m", "3m", "12m")}
    trow = "\n".join(f"| {HZN[h]} | {a['hit']}% | {a['cover']}% | {a['skill']:+.3f} | {a['n_eff']:.0f} |" for h, a in tr.items() if a.get("n"))
    who_ = [v for v in (vo or {}).get("people", []) if t in v["tickers"] and v["topics"]]
    voice = ""
    if who_:
        voice = "\n## 6. 경영진 발언 보도\n" + "\n".join(
            f"- {v['name']}: 최근 이틀 보도 {v['n']}건, 가장 많은 주제는 {v['topics'][0]['topic']}({v['topics'][0]['share']}%). 보도량은 관심의 크기이지 방향이 아니므로 예측 수치에는 넣지 않았다 [3]." for v in who_) + "\n"
    rk = sorted(pr, key=lambda x: -x[1])
    order = [x[0] for x in rk].index(t) + 1
    body = f"""핵심 요약: {nm}({t})의 12개월 중앙값은 {money(y['median'], cur)}로 기준 종가 {money(y['base'], cur)} 대비 {P((y['median'] / y['base'] - 1) * 100)}, 상승 확률은 {y['p_up']}%다 [1]. 절반의 확률로 {money(y['lo'], cur)}~{money(y['hi'], cur)} 안에서 끝난다고 본다. 한 달 안에서는 {money(m['lo'], cur)}~{money(m['hi'], cur)}가 같은 뜻의 구간이다.

## 1. 지평별 예측
| 지평 | 중앙값 | 50% 구간 | 상승 확률 | 신뢰도 |
| --- | --- | --- | --- | --- |
{rows}
구간을 벗어날 확률도 절반이다. 구간은 가장 그럴듯한 범위이지 상한과 하한이 아니다.

## 2. 지금 주가는 1년 범위의 {pos:.0f}% 지점에 있다
최근 1년의 고점은 {money(hi, cur)}, 저점은 {money(lo, cur)}다 [1]. 고점 대비 {P(dd)}이고, 200일 평균({money(ma, cur)})보다 {abs((last / ma - 1) * 100):.1f}% {'위' if last >= ma else '아래'}에 있다. 수익률은 20거래일 {P(r20) if r20 is not None else '이력 부족'}, 60거래일 {P(r60) if r60 is not None else '이력 부족'}, 250거래일 {P(r250) if r250 is not None else '이력 부족'}다.{f" 같은 60거래일 동안 S&P 500은 {P(s60)} 움직였다 [2]." if s60 is not None else ''}

## 3. 변동성은 최근 {ew:.0f}%, 평소 {lg:.0f}%다
{'최근의 흔들림이 평소보다 커서 짧은 지평의 구간이 상대적으로 넓다. 흔들림이 가라앉으면 구간은 다시 좁아진다.' if ew > lg * 1.1 else '최근의 흔들림이 평소보다 작아 짧은 지평의 구간이 상대적으로 좁다. 조용한 구간 뒤에 변동성이 튀는 경우가 있어, 구간 이탈을 첫 경고로 본다.' if ew < lg * 0.9 else '최근과 평소의 흔들림이 비슷하다. 구간은 평소 폭에 가깝다.'} {josa(pr and s['desk_name'] or '데스크', '은', '는')} {len(pr)}종목이고, 12개월 상승 확률 순위에서 {josa(nm, '은', '는')} {order}위다.

## 4. 무엇에 같이 움직이나
| 상황 | 이 종목의 평균 반응 | 상관 | 관계 |
| --- | --- | --- | --- |
{srow or '| 이력 부족 | - | - | - |'}
최근 250거래일의 일간 자료로 잰 값이다 [1][2]. 같이 움직였다는 뜻이고, 원인이라는 뜻은 아니다.

## 5. 이 산식은 {nm}에서 얼마나 맞았나
| 지평 | 방향 적중 | 50% 구간 포함 | 기준선 대비 | 유효 표본 |
| --- | --- | --- | --- | --- |
{trow or '| 이력 부족 | - | - | - | - |'}
최근 500거래일을 매일 다시 예측해 채점했다. 기준선 대비가 0보다 크면 "가격이 그대로일 것"이라는 예측보다 나았다는 뜻이다. 긴 지평은 기간이 겹쳐 유효 표본이 적고, 그동안의 상승장이 적중률을 끌어올렸을 수 있다. 12개월 상승 확률이 높은 종목이 실제로 더 잘 올랐다는 증거도 아직 없다.
{voice}
## {7 if voice else 6}. 이 예측이 틀렸다고 볼 신호
- 종가가 한 달 안에 {money(m['lo'], cur)} 아래나 {money(m['hi'], cur)} 위에서 닷새 연속 머문다.
- 최근 변동성이 {max(ew, lg) * 1.4:.0f}%를 넘는다. 그때는 구간을 다시 계산한다.
- 실적과 공시가 나온다. 재무 자료는 아직 연동되지 않아 이 노트에 반영하지 않았다.

## 출처
"""
    src = [{"n": 1, "name": "Yahoo Finance", "what": f"{nm} 일봉", "url": px["source"]}, {"n": 2, "name": "Yahoo Finance", "what": "지수·금리·유가 일봉", "url": "https://finance.yahoo.com/markets/"}]
    if voice:
        src.append({"n": 3, "name": "Google 뉴스 검색", "what": "보도 건수와 주제 분류", "url": "https://news.google.com/"})
    return publish(f"note-{t.lower()}-{px['d'][-1]}-b{quant.BAND}", "notes", f"{nm} 예측 노트", f"{nm}: {head}", s["senior"], body, src, [t],
                   [{"ticker": t, "hz": h, "median": L[h]["median"], "p_up": L[h]["p_up"]} for h in ("1m", "3m", "12m")], f"head_{s['desk']}", {"chart": t})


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
    title = f"WTI ${c[-1]:.2f}, 20거래일 {P(r20)}. 한 달 구간은 ${rng_['1m'][0]:.0f}~${rng_['1m'][1]:.0f}"
    row = lambda n, x: f"| {n} | ${x[-1]:.2f} | {P(ret(x, 1))} | {P(ret(x, 5))} | {P(ret(x, 20))} | {P(ret(x, 250))} |"
    body = f"""핵심 요약: WTI는 ${c[-1]:.2f}, 브렌트유는 ${d[-1]:.2f}다 [1]. WTI는 200일 평균 ${ma:.2f}보다 {abs((c[-1] / ma - 1) * 100):.1f}% {'위' if c[-1] >= ma else '아래'}에 있다. 한 달 뒤 절반의 확률로 ${rng_['1m'][0]:.2f}~${rng_['1m'][1]:.2f} 안에 있을 것으로 본다.

## 1. 가격
| 품목 | 최근 | 1일 | 5일 | 20일 | 250일 |
| --- | --- | --- | --- | --- | --- |
{row('WTI', c)}
{row('브렌트유', d)}
{row('휘발유(갤런)', g['c']) if g else ''}

## 2. 수급의 단서: 스프레드와 정제 마진
브렌트유와 WTI의 차이는 ${d[-1] - c[-1]:.2f}이고, 최근 60거래일 평균은 ${sum(x - y for x, y in zip(d[-60:], c[-60:])) / 60:.2f}다 [1]. 차이가 벌어지면 미국 밖의 공급이 더 빠듯하다는 신호로 읽는다.{f" 휘발유 선물로 어림한 정제 마진은 배럴당 ${crack:.2f}다. 마진이 두꺼우면 정유사가 원유를 더 사들일 이유가 생긴다." if crack else ''}

## 3. 예측 구간
| 지평 | 50% 구간 |
| --- | --- |
{chr(10).join(f"| {HZN[h]} | ${a:.2f}~${z:.2f} |" for h, (a, z) in rng_.items())}
방향은 내지 않는다. 유가는 재고 발표와 지정학 뉴스에 급변하고, 과거 가격만으로 방향을 맞힌다는 근거를 확인하지 못했다.

## 4. 커버리지에서 유가와 가장 같이 움직인 종목
| 종목 | WTI 10% 상승 시 평균 반응 | 상관 |
| --- | --- | --- |
{chr(10).join(f"| {s['name']}({s['ticker']}) | {x[0] * 10:+.1f}% | {x[1]:+.2f} |" for s, x in B[:6])}
최근 250거래일 일간 자료다 [1]. {'상관이 모두 0.2를 밑돈다. 지금 커버리지는 유가에 직접 휘둘리는 종목이 거의 없고, 유가는 물가와 금리를 거쳐 돌아서 영향을 준다.' if all(abs(x[1]) < 0.2 for _, x in B[:6]) else '상관이 0.2를 넘는 종목은 유가 급변일에 구간 이탈을 먼저 점검한다.'}

## 5. 다음에 볼 것
- 미국 주간 원유 재고 발표와 OPEC+ 회의. 일정과 재고 자료는 아직 연동되지 않았다.
- 브렌트-WTI 차이가 60일 평균에서 2달러 넘게 벌어지는지.

## 출처
"""
    return publish(f"oil-{w['d'][-1]}", "trends", "유가 리포트", title, "oil_0", body, [{"n": 1, "name": "Yahoo Finance", "what": "WTI·브렌트유·휘발유 선물 일봉", "url": w["source"]}],
                   [s["ticker"] for s, _ in B[:3]], [], "head_macro")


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
    title = f"금리 {x['US10Y'][-1]:.2f}%, 변동성 지수 {vix:.1f}. 커버리지 {len(stocks)}종목 가운데 {len(above)}종목이 200일선 위"
    B = sorted(((s, beta(market.load(s["ticker"]), "US10Y")) for s in stocks), key=lambda z: z[1][1] if z[1] else 0)
    B = [(s, b) for s, b in B if b]
    body = f"""핵심 요약: 미국 10년물 금리는 {x['US10Y'][-1]:.2f}%로 20거래일 동안 {ty:+.2f}%p 움직였다 [1]. 변동성 지수는 {vix:.1f}로 최근 3년 가운데 {pct:.0f}% 지점이다. 커버리지 종목의 {len(above) / len(stocks) * 100:.0f}%가 200일 평균 위에 있다.

## 1. 지표
| 지표 | 최근 | 1일 | 20일 | 250일 |
| --- | --- | --- | --- | --- |
{chr(10).join(rows)}

## 2. 시장이 두려워하는 정도
{'변동성 지수가 낮은 편이다. 보험료가 쌀 때 사고가 나면 충격이 크다. 그래서 조용할수록 반증 조건을 더 자주 확인한다.' if pct < 35 else '변동성 지수가 높은 편이다. 이미 겁을 먹은 시장이라 나쁜 소식의 추가 충격은 상대적으로 작을 수 있다. 다만 구간은 넓게 잡힌다.' if pct > 70 else '변동성 지수는 중간 수준이다. 한쪽으로 기운 신호는 아니다.'}

## 3. 금리에 가장 민감했던 종목
| 종목 | 10년물 0.1%p 상승 시 평균 반응 | 상관 |
| --- | --- | --- |
{chr(10).join(f"| {s['name']}({s['ticker']}) | {b[0] * 10:+.2f}% | {b[1]:+.2f} |" for s, b in B[:4] + B[-3:])}
위 넷은 금리가 오를 때 약했던 종목, 아래 셋은 강했거나 덜 약했던 종목이다. 최근 250거래일의 일간 자료이고 원인을 뜻하지 않는다.

## 4. 200일 평균 위에 있는 종목
{', '.join(f"{s['name']}({s['ticker']})" for s in above) or '없다'}.

## 출처
"""
    return publish(f"macro-{m['SPX']['d'][-1]}", "trends", "거시 리포트", title, "head_macro", body, [{"n": 1, "name": "Yahoo Finance", "what": "지수·금리·환율·원자재 일봉", "url": "https://finance.yahoo.com/markets/"}],
                   [s["ticker"] for s, _ in B[:3]], [], "ce")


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
    sec, src = [], [{"n": 1, "name": "Google 뉴스 검색", "what": "인물별 최근 이틀 보도", "url": "https://news.google.com/"}]
    for p in ppl:
        a = p["topics"][0]
        r = FED if p["name"].startswith("연준") and a["topic"] == "금리·연준" else READ[a["topic"]]
        chg = ""
        if p["name"] in old:
            was = old[p["name"]].get(a["topic"], 0)
            chg = f" 직전 수집 때 이 주제의 비중은 {was}%였다." if abs(a["share"] - was) >= 8 else " 직전 수집과 주제 비중이 비슷하다."
        tone = "부정적 낱말이 더 많았다" if p["tone"] < -0.1 else "긍정적 낱말이 더 많았다" if p["tone"] > 0.1 else "어느 한쪽으로 기울지 않았다"
        ln = []
        for x in p["links"][:3]:
            n = len(src) + 1
            src.append({"n": n, "name": x["source"], "what": f"{p['name']} · {', '.join(x['topics'])} · {x['at'][5:16].replace('T', ' ')}", "url": x["url"]})
            ln.append(f"[{n}]")
        cov = f" 연결 종목: {', '.join(f'{nm[t]}({t})' for t in p['tickers'] if t in nm)}." if any(t in nm for t in p["tickers"]) else ""
        sec.append(f"""## {p['name']}: {a['topic']} 비중 {a['share']}%
최근 이틀 보도 {p['n']}건을 제목으로 분류했다. 많은 순서로 {', '.join(f"{t['topic']} {t['share']}%" for t in p['topics'])}다 [1]. 보도 제목의 어조는 {tone}.{chg}{cov}
- 행간 (가설, 등급 C): {r[0]}.
- 확인할 신호: {r[1]}.
- 원문 보도: {' '.join(ln)}""")
    body = f"""핵심 요약: 추적 인물 {len(ppl)}명의 최근 이틀 보도 {sum(p['n'] for p in ppl)}건에서 가장 많이 나온 주제는 {', '.join(hot)}다 [1]. 이 리포트는 보도 제목을 스크립트로 분류한 것이며, 발언 원문을 읽고 해석한 것이 아니다. 행간 해석은 주제별로 미리 정한 가설이고 근거 등급은 모두 C다. 예측 수치에는 넣지 않는다.

{chr(10).join(sec)}

## 한계
- X와 Threads의 원문은 직접 수집하지 못한다. 두 서비스 모두 공식 수집 통로에 계정 인증이나 비용이 필요하다. 지금은 그 게시물을 다룬 보도로 대신한다.
- 같은 사건을 여러 매체가 다루면 건수가 부풀려진다. 건수는 관심의 크기이지 중요도가 아니다.

## 출처
"""
    day = v["at"][:10]
    return publish(f"voices-{day}", "trends", "주요 인사 발언 보도", f"주요 인사 보도의 중심은 {hot[0]}. {ppl[0]['name']} 등 {len(ppl)}명 추적", "sns_0", body, src,
                   sorted({t for p in ppl for t in p["tickers"] if t in nm}), [], "cio")


def daily(stocks, desks, bt, vo, day, prev_rows):
    R = [(s, latest(s["ticker"]), market.load(s["ticker"])) for s in stocks]
    R = [x for x in R if x[2] and "12m" in x[1]]
    R.sort(key=lambda x: (-x[1]["12m"]["p_up"], -x[1]["12m"]["median"] / x[1]["12m"]["base"]))
    mv = sorted(R, key=lambda x: -abs(ret(x[2]["c"], 1) or 0))
    up = sum((ret(x[2]["c"], 1) or 0) > 0 for x in R)
    top, bot = R[0], R[-1]
    agg = quant.aggregate([r for v in bt.values() for r in v if r["hz"] != "open"])
    w, t = feeds.macro("WTI"), feeds.macro("US10Y")
    rows = "\n".join(f"| {s['name']}({s['ticker']}) | {money(px['c'][-1], s['currency'])} | {P(ret(px['c'], 1))} | {money(L['1m']['lo'], s['currency'])}~{money(L['1m']['hi'], s['currency'])} | {L['3m']['p_up']}% | {L['12m']['p_up']}% | {L['12m']['conf']} |" for s, L, px in R)
    dk = []
    for did, d in desks.items():
        q = [x for x in R if x[0]["desk"] == did]
        if q:
            b = max(q, key=lambda x: x[1]["12m"]["p_up"])
            dk.append(f"- {d['name']}: 20거래일 평균 {P(sum(ret(x[2]['c'], 20) or 0 for x in q) / len(q))}, 12개월 상승 확률 평균 {sum(x[1]['12m']['p_up'] for x in q) / len(q):.0f}%. 가장 높은 종목은 {b[0]['name']}({b[0]['ticker']}) {b[1]['12m']['p_up']}%.")
    hv = [p for p in (vo or {}).get("people", []) if p["topics"]][:3]
    body = f"""핵심 요약: 커버리지 {len(R)}종목 가운데 직전 거래일에 오른 종목은 {up}개다 [1]. 12개월 상승 확률은 {top[0]['name']}({top[0]['ticker']}) {top[1]['12m']['p_up']}%가 가장 높고 {bot[0]['name']}({bot[0]['ticker']}) {bot[1]['12m']['p_up']}%가 가장 낮다. 가장 크게 움직인 종목은 {mv[0][0]['name']}({mv[0][0]['ticker']}) {P(ret(mv[0][2]['c'], 1))}다.

## 1. 전 종목 예측표
| 종목 | 종가 | 1일 | 1개월 50% 구간 | 3개월 상승 확률 | 12개월 상승 확률 | 신뢰도 |
| --- | --- | --- | --- | --- | --- | --- |
{rows}

## 2. 데스크별
{chr(10).join(dk)}

## 3. 거시와 유가
미국 10년물 금리는 {t['c'][-1]:.2f}%, WTI는 ${w['c'][-1]:.2f}다 [2]. 20거래일 동안 금리는 {t['c'][-1] - t['c'][-21]:+.2f}%p, 유가는 {P(ret(w['c'], 20))} 움직였다. 자세한 내용은 거시 리포트와 유가 리포트에 있다.

## 4. 주요 인사 보도
{chr(10).join(f"- {p['name']}: {p['topics'][0]['topic']} 중심, 이틀 동안 {p['n']}건." for p in hv) or '- 이번 실행에서 보도를 받지 못했다.'}

## 5. 산식의 성적
최근 500거래일 소급 채점에서 방향 적중은 {agg['hit']}%, 50% 구간 포함은 {agg['cover']}%다 [1]. 구간 포함률이 50%에 가까울수록 구간의 폭이 정직하다. 기준선 대비는 {agg['skill']:+.3f}이다. 중앙값의 이점은 거의 없고, 이 산식의 쓸모는 구간과 확률에 있다는 뜻이다.

## 출처
""" if w and t else None
    if not body:
        return None
    return publish(f"daily-{day.isoformat()}", "daily", "AURUM 데일리", f"{up}종목 상승, {len(R) - up}종목 하락. 12개월 상승 확률 1위는 {top[0]['name']} {top[1]['12m']['p_up']}%", "cio", body,
                   [{"n": 1, "name": "Yahoo Finance", "what": "종목별 일봉", "url": "https://finance.yahoo.com/"}, {"n": 2, "name": "Yahoo Finance", "what": "금리·유가 일봉", "url": "https://finance.yahoo.com/markets/"}],
                   [x[0]["ticker"] for x in R], [{"ticker": x[0]["ticker"], "hz": "12m", "median": x[1]["12m"]["median"], "p_up": x[1]["12m"]["p_up"]} for x in R[:5]], "vc")


def write_all(stocks, desks, bt, day):
    vo, _ = feeds.voices()
    peers = {}
    for s in stocks:
        L = latest(s["ticker"])
        peers.setdefault(s["desk"], []).append((s["ticker"], L["12m"]["p_up"] if "12m" in L else 0))
    out = [note({**s, "desk_name": desks[s["desk"]]["name"] + " 데스크"}, bt, peers, vo) for s in stocks if market.load(s["ticker"])]
    out += [oil(stocks, day), macro_rep(stocks), voices_rep(stocks), daily(stocks, desks, bt, vo, day, None)]
    return [x for x in out if x]
