"""맡은 일에 지금 실제로 벌어지는 일. 회사가 모은 진짜 자료(시세, 거시 지표, 보도, 담당자가 찾아 온 자료, 주요 인사 발언)에서만 읽는다.

of(s, stocks) → [(무게, 표지, 문장)]  무게가 클수록 오늘 그 사람이 판단해야 할 일이 크다. 표지는 같은 이슈인지 가리는 이름이다.
움직임은 크기 그대로가 아니라 그 종목·지표의 평소 하루 폭에 견준다: 늘 5% 움직이는 종목의 5%와, 1% 움직이는 금리의 5%는 다르다."""
import datetime as dt
import statistics

import feeds
import market
from common import API, DATA, now_kst, read_json

MACRO = (("거시 Risk", ("VIX", "SPX")), ("FED", ("US10Y",)), ("지표통계", ("US10Y", "DXY")), ("외환", ("DXY", "KRW")), ("지수", ("SPX", "VIX")), ("선물", ("VIX", "WTI")), ("주식", ("SPX",)),
         ("펀드", ("SPX",)), ("배당", ("US10Y",)), ("부동산", ("US10Y",)), ("섹터·산업", ("SOX", "SPX")), ("인수·합병", ("US10Y", "SPX")), ("유가", ("WTI", "BRENT")), ("원유", ("WTI", "BRENT")), ("에너지", ("WTI", "GAS")),
         ("금·귀금속", ("GOLD", "SILVER")), ("금·가상자산", ("GOLD", "BTC")), ("비트코인", ("BTC",)), ("알트코인", ("ETH", "SOL")), ("온체인", ("BTC", "ETH")), ("기술적분석", ("SPX", "SOX")),
         ("거시과장", ("US10Y", "DXY", "SPX", "WTI", "VIX")), ("수석 이코노미스트", ("US10Y", "DXY", "WTI")), ("야간 지수·금리", ("SPX", "US10Y")), ("야간 반도체", ("SOX",)), ("스트레스테스트", ("VIX",)), ("시나리오", ("VIX",)))
NAME = {"US10Y": "미 10년물 금리", "DXY": "달러 지수", "KRW": "원/달러 환율", "SPX": "S&P 500", "VIX": "VIX", "SOX": "반도체 지수", "WTI": "WTI 유가", "BRENT": "브렌트유", "GAS": "천연가스", "GOLD": "금", "SILVER": "은",
        "BTC": "비트코인", "ETH": "이더리움", "SOL": "솔라나", "RBOB": "휘발유"}
_c = {}


def _move(px):
    """(등락 %, 평소 하루 폭의 몇 배, 날짜). 자료가 없으면 None"""
    c = [x for x in (px or {}).get("c", []) if x]
    if len(c) < 30:
        return None
    r = [(b / a - 1) * 100 for a, b in zip(c[-61:], c[-60:])]
    sd = statistics.pstdev(r[:-1]) or 1
    return r[-1], abs(r[-1]) / sd, px["d"][-1]


def _stale(d):
    return (now_kst().date() - dt.date.fromisoformat(d)).days > 4


def stock(t, name):
    if t in _c:
        return _c[t]
    out, now = [], now_kst()
    px = market.load(t)
    m = _move(px)
    if m and not _stale(m[2]) and m[1] >= .8:
        out.append((min(36, 13 * m[1]), f"{t}|{m[2]}", f"{name} {m[0]:+.1f}% (평소 하루 폭의 {m[1]:.1f}배, {m[2]} 종가)"))
    q = (px or {}).get("quote") or {}
    last = (px or {}).get("c") or [0]
    if q.get("price") and last[-1] and q.get("time", "")[:10] >= (now - dt.timedelta(hours=14)).date().isoformat():  # 장이 열려 있는 동안의 움직임 (야간)
        live = (q["price"] / last[-1] - 1) * 100
        if abs(live) >= 2:
            out.append((min(36, 6 * abs(live)), f"{t}|live{round(live / 2)}", f"{name} 지금 {live:+.1f}% ({q['time'][11:16]} 시세)"))
    ev = read_json(DATA / "raw" / "evidence" / f"{t}.json") or {}
    day1 = (now - dt.timedelta(hours=36)).isoformat()
    for topic, x in (ev.get("news") or {}).items():
        n = sum(l["at"] >= day1 for l in x.get("links", []))
        if n >= 2 and topic in ("규제·소송", "실적·가이던스", "신기술·산업", "오너 활동"):
            out.append((min(14, 4 + 2 * n), f"{t}|{topic}|{max(l['at'] for l in x['links'])[:10]}", f"{name} {topic} 보도가 하루 반 사이 {n}건 이상 나왔다"))
    src = read_json(DATA / "raw" / "sources" / f"{t}.json") or {}
    if src.get("at", "") >= (now - dt.timedelta(hours=30)).isoformat():  # 담당자가 찾아 온 자료. 사람이 고른 웹 자료를 먼저 본다
        got = sorted(src.get("got", []), key=lambda g: g["id"] in ("fred", "fred_eu", "treasury", "bls", "fedpress", "fedreg", "finra", "clinical", "openfda", "sec"))
        for g in got[:2]:
            out.append((9, f"{t}|{g['name']}|{g['fact'][-24:]}", f"{name} 수집 자료 [{g['name']}] {g['fact'][:90]}"))
    _c[t] = sorted(out, reverse=True)
    return _c[t]


def macro(k):
    if k in _c:
        return _c[k]
    m = _move(feeds.macro(k))
    _c[k] = [(min(34, 13 * m[1]), f"{k}|{m[2]}", f"{NAME[k]} {m[0]:+.1f}% (평소 하루 폭의 {m[1]:.1f}배, {m[2]})")] if m and not _stale(m[2]) and m[1] >= .8 else []
    return _c[k]


def industry(desk):
    x = read_json(DATA / "raw" / "industry" / f"{desk}.json") or {}
    if not x.get("n"):
        return []
    tilt, top = (x["pos"] - x["neg"]) / x["n"], (x.get("topics") or [{}])[0]
    turn = bool(x.get("prev")) and isinstance(x["prev"], dict) and x["prev"].get("n") and (x["prev"]["pos"] - x["prev"]["neg"]) * tilt < 0
    return [(min(22, 6 + abs(tilt) * 60 + (8 if turn else 0) + (top.get("share", 0) >= 50) * 5), f"{desk}|{top.get('topic')}|{'+' if tilt > 0 else '-'}",
             f"{x['name']} 산업 보도 {x['n']}건, 밝은 것 {x['pos']}건·어두운 것 {x['neg']}건" + (f", '{top['topic']}'이 {top['share']}%" if top.get("topic") else "") + (". 지난번과 방향이 바뀌었다" if turn else ""))]


def words_of(t=None, words=None):
    """주요 인사의 발언 가운데 이 종목(t)에 닿거나 이 주제(words)를 말한 것. 무게는 파급력이다 (statements.weight)."""
    import statements
    H, out = {"up": "도움", "down": "부담", "mixed": "엇갈림"}, []
    for name, L in statements.load().items():
        for x in L:
            if t and t not in x["hits"] or words and not any(w in x["said"] + x["claim"] + x["reach"] for w in words):
                continue
            out.append((min(30, 8 + 1.6 * statements.weight(x)), f"{name}|{x['claim']}", f"{name}의 말({x['at'][5:].replace('-', '.')}, {x['power']}, {x['did']}): {x['said'].rstrip('.')}. {x['power_why'].rstrip('.')}. {x['reach'].rstrip('.')}." + (f" 이 종목에는 {H[x['hits'][t]]}으로 본다." if t else "")))
    return sorted(out, reverse=True)


def voices(words=None):
    """주요 인사 발언 보도. words: 이 말이 들어간 주제만"""
    out = []
    for p in (read_json(API / "voices.json") or {}).get("people", []):
        for t in p.get("topics", [])[:2]:
            if t["n"] >= 10 and (not words or any(w in t["topic"] for w in words)):
                out.append((min(20, 5 + t["n"] / 5), f"{p['name']}|{t['topic']}", f"{p['name']} 관련 보도 {t['n']}건이 '{t['topic']}'에 몰렸다"))
    return sorted(out, reverse=True)


def figure(t):
    """이 종목에 얽힌 주요 인사(경영진)의 보도. 소송·규제 쪽이거나 어조가 어두우면 무겁게 본다. 주가에 닿는지는 담당자가 판단한다"""
    out = []
    for p in (read_json(API / "voices.json") or {}).get("people", []):
        if t in p.get("tickers", []) and p.get("topics"):
            top, tone = p["topics"][0], p.get("tone") or 0
            c, cw = p.get("community") or {}, ((read_json(API / "voices.json") or {}).get("crowd") or {}).get(t)
            more = (f". 커뮤니티 글은 {c['n']}건, 어조는 {'어두운 쪽' if c['tone'] <= -.2 else '밝은 쪽' if c['tone'] >= .2 else '어느 쪽도 아님'}" if c.get("n") else "") + \
                   (f". StockTwits 최근 {cw['n']}건 가운데 상승 표시 {cw['bull']}건, 하락 표시 {cw['bear']}건" if cw and cw["bull"] + cw["bear"] else "")
            out.append((min(22, 6 + p["n"] / 8 + ("소송" in top["topic"]) * 6 + (tone <= -.2) * 6), f"{p['name']}|{top['topic']}|{'-' if tone <= -.2 else '+' if tone >= .2 else '0'}",
                        f"{p['name']} 관련 보도 {p['n']}건 가운데 '{top['topic']}'이 {top['share']}%, 어조는 {'어두운 쪽' if tone <= -.2 else '밝은 쪽' if tone >= .2 else '어느 쪽도 아님'}" + more))
    return out


def of(s, stocks):
    """이 자리의 담당 업무에 걸린 실제 이슈. 무거운 것부터."""
    name, t, d = {x["ticker"]: x["name"] for x in stocks}, s["title"], s["dept"]
    out = []
    cover = s.get("cover") or ([x["ticker"] for x in stocks] if s["id"] in ("cio", "qh") else [])
    for k in cover:
        out += stock(k, name.get(k, k))[:4 if len(cover) == 1 else 1]
        if len(cover) <= 3:
            out += words_of(k) or figure(k)
    for w, ks in MACRO:
        if t.startswith(w) or (w in t and len(w) > 2):
            out += [x for k in ks for x in macro(k)]
            import watchers
            out += watchers.issue(ks)  # 오너의 다른 관측소가 같은 지표에 낸 판단
            break
    if d == "산업 동향 분석" or s["room"] in ("industry_desk", "sector_desk") or s["rank"] == "과장":
        desk = s.get("desk") or next((k for k, n in (("bigtech", "빅테크"), ("semi", "반도체"), ("growth", "신성장"), ("consumer", "소비재"), ("health", "헬스케어")) if n in t), None)
        out += industry(desk) if desk else [x for k in ("bigtech", "semi", "growth", "consumer", "health") for x in industry(k)][:2]
    if "럭셔리" in t:
        import watchers
        out += watchers.issue(title=t)
    if d == "여론 분석" or s["room"] == "sns_desk":
        k = {"빅테크": ("AI", "반도체", "자금"), "정책": ("관세", "금리", "규제")}
        w_ = next((v for w, v in k.items() if w in t), None)
        out += words_of(words=w_)[:4] or voices(w_)[:3]
    if d == "규제·뉴스":
        out += words_of(words=("규제", "관세", "수출"))[:3] or voices(("규제", "관세", "수출"))[:3]
    if s["room"] == "night_desk" and not out:
        out += sorted((x for z in stocks for x in stock(z["ticker"], z["name"]) if "|live" in x[1]), reverse=True)[:3]
    if s["room"] in ("compliance", "gate_room") or s["id"] == "audit_head":
        out += [x for z in stocks for x in stock(z["ticker"], z["name"]) if "규제·소송" in x[1]][:2]
    return sorted(out, reverse=True)[:5]


def weight(s, stocks):
    """오늘 이 사람에게 걸린 실제 이슈의 무게 (0~60). 가장 큰 것을 온전히, 나머지는 덜어서 더한다."""
    X = of(s, stocks)
    return min(60, sum(w * (1, .5, .3, .2, .1)[k] for k, (w, _, _) in enumerate(X))), X


if __name__ == "__main__":  # 자체 점검: 움직임은 평소 폭에 견준 값이다
    import math
    calm = {"c": [100 * 1.001 ** i * (1.0005 if i % 2 else 1) for i in range(80)] , "d": ["2027-01-01"] * 80}
    calm["c"][-1] = calm["c"][-2] * 1.02
    wild = {"c": [100 * (1.05 if i % 2 else 1) for i in range(80)], "d": ["2027-01-01"] * 80}
    wild["c"][-1] = wild["c"][-2] * 1.02
    assert _move(calm)[1] > 5 > 1 > _move(wild)[1] and math.isclose(_move(calm)[0], 2, abs_tol=.01)
    print("issues ok")
