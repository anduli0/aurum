"""종목 자료철: 재무제표 수치와 최근 보도로 일곱 항목(회계, 재무, 미시 Risk, 오너 활동, 신기술, 실적, 공시)을 확인하고, 거기서 나오는 인사이트를 만든다.

수치는 Yahoo Finance 재무 시계열, 보도는 뉴스 검색 RSS(제목·본문은 저장하지 않는다). 공시 원문(SEC EDGAR)은 미연동이라 원문이 필요한 항목은 '일부 확인'으로만 적는다.
같은 사실도 사람마다 다르게 읽는다: insight 마다 좋게 보는 읽기(up)와 나쁘게 보는 읽기(down)가 있고, 누가 어느 쪽으로 읽는지는 그 사람의 성향이 정한다."""
import datetime as dt
import email.utils
import json
import re
import time
import urllib.request

import feeds
import sources
import market
import quant
from common import DATA, now_kst, read_json, write_json

ROOT = DATA / "raw" / "evidence"
KEYS = ["OperatingRevenue", "NetIncome", "OperatingIncome", "GrossProfit", "OperatingCashFlow", "FreeCashFlow", "AccountsReceivable", "Inventory", "TotalDebt", "CashAndCashEquivalents",
        "ResearchAndDevelopment", "CapitalExpenditure", "RepurchaseOfCapitalStock"]
URL = "https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{}?type={}&period1=1640995200&period2={}"
NEWS = {"오너 활동": r"\bceo\b|\bcfo\b|chair(man|woman)?\b|founder|insider|buyback|repurchase|stake|board|resign|appoint|arnault|musk|zuckerberg|huang|altman|amodei|karp",
        "실적·가이던스": r"earnings|guidance|outlook|forecast|revenue|quarter|results|sales|profit", "신기술·산업": r"\bai\b|chip|launch|drug|trial|fda|patent|model|robot|technology|platform",
        "규제·소송": r"lawsuit|\bsue|probe|antitrust|regulat|fine\b|court|recall|\bban\b|investigat"}
UNIT = {"USD": "달러", "EUR": "유로", "TWD": "대만달러"}
MAX_PER_RUN = 6  # 한 번 실행에 새로 받는 종목 수. 5분 간격 실행이 늦어지지 않게 나눠 받는다


def fetch(s):
    q = ",".join(p + k for p in ("annual", "quarterly") for k in KEYS)
    req = urllib.request.Request(URL.format(s["yahoo"], q, int(time.time())), headers={"User-Agent": "Mozilla/5.0 AURUM-research"})
    with urllib.request.urlopen(req, timeout=20) as r:
        res = json.load(r)["timeseries"]["result"]
    fin = {}
    for x in res:
        t = x["meta"]["type"][0]
        v = [[y["asOfDate"], y["reportedValue"]["raw"], y.get("currencyCode")] for y in x.get(t) or [] if y]
        if v:
            fin[t] = sorted(v)
    now, news = now_kst(), {k: [] for k in NEWS}
    n = 0
    try:
        for it in feeds._rss(f'"{s["en"]}" stock', "14d").iter("item"):
            title = (it.findtext("title") or "").rsplit(" - ", 1)[0].lower()
            n += 1
            for k, rx in NEWS.items():
                if re.search(rx, title):
                    news[k].append({"at": email.utils.parsedate_to_datetime(it.findtext("pubDate")).isoformat(timespec="minutes"), "source": it.findtext("source") or "", "url": it.findtext("link")})
    except Exception:  # 보도를 못 받아도 재무 수치는 남긴다
        n = -1
    return {"at": now.isoformat(timespec="minutes"), "fin": fin, "news": {k: {"n": len(v), "links": sorted(v, key=lambda x: x["at"], reverse=True)[:3]} for k, v in news.items()}, "news_n": n}


def collect(stocks):
    """하루가 지난 종목부터 새로 받는다."""
    now, ok, fail = now_kst(), [], []
    old = lambda s: (read_json(ROOT / f"{s['ticker']}.json") or {}).get("at", "")
    todo = sorted((s for s in stocks if old(s) < (now - dt.timedelta(hours=20)).isoformat(timespec="minutes")), key=old)
    for s in todo[:MAX_PER_RUN]:
        try:
            write_json(ROOT / f"{s['ticker']}.json", fetch(s))
            ok.append(s["ticker"])
        except Exception as e:  # 못 받은 것은 못 받은 대로 남긴다
            fail.append({"ticker": s["ticker"], "error": str(e)[:120]})
        time.sleep(2)
    return {"ok": ok, "fail": fail, "left": max(0, len(todo) - MAX_PER_RUN)}


def won(v, cur):
    """1,200억 달러, 1조 2,000억 달러"""
    e = round(abs(v) / 1e8)
    t = f"{e // 10000:,}조 {e % 10000:,}억" if e >= 10000 and e % 10000 else f"{e // 10000:,}조" if e >= 10000 else f"{e:,}억"
    return f"{'-' if v < 0 else ''}{t} {UNIT.get(cur, cur)}"


def metrics(t):
    """자료에서 바로 계산되는 값. 없는 것은 넣지 않는다."""
    raw = read_json(ROOT / f"{t}.json")
    if not raw or not raw["fin"]:
        return None
    F, m = raw["fin"], {"at": raw["at"], "news": raw["news"], "news_n": raw["news_n"]}
    a = lambda k: F.get("annual" + k) or []
    g = lambda v: (v[-1][1] / v[-2][1] - 1) * 100 if len(v) > 1 and v[-2][1] > 0 else None
    rev, ni, op = a("OperatingRevenue"), a("NetIncome"), a("OperatingIncome")
    if rev:
        m |= {"fy": rev[-1][0], "cur": rev[-1][2], "rev": rev[-1][1], "rev_g": g(rev)}
        same = lambda k: next((v for d, v, _ in a(k) if d == rev[-1][0]), None)
        prev = lambda k: next((v for d, v, _ in a(k) if len(rev) > 1 and d == rev[-2][0]), None)
        if same("OperatingIncome") is not None:
            m["opm"] = same("OperatingIncome") / rev[-1][1] * 100
            if prev("OperatingIncome") is not None and rev[-2][1]:
                m["opm_p"] = prev("OperatingIncome") / rev[-2][1] * 100
        if same("ResearchAndDevelopment"):
            m |= {"rd": same("ResearchAndDevelopment"), "rd_r": same("ResearchAndDevelopment") / rev[-1][1] * 100}
        if same("CapitalExpenditure"):
            m["capex_r"] = abs(same("CapitalExpenditure")) / rev[-1][1] * 100
        if same("NetIncome") is not None:
            m["ni"] = same("NetIncome")
            if same("OperatingCashFlow") is not None:
                m["cfo"] = same("OperatingCashFlow")
        if same("FreeCashFlow") is not None:
            m["fcf"] = same("FreeCashFlow")
        if same("TotalDebt") is not None and same("CashAndCashEquivalents") is not None:
            m["netdebt"] = same("TotalDebt") - same("CashAndCashEquivalents")
        if same("RepurchaseOfCapitalStock"):
            m["buyback"] = abs(same("RepurchaseOfCapitalStock"))
        m["ar_g"], m["inv_g"] = g(a("AccountsReceivable")), g(a("Inventory"))
    qr, qi = F.get("quarterlyOperatingRevenue") or [], F.get("quarterlyNetIncome") or []
    yago = lambda v: next((x[1] for x in v if v and abs((dt.date.fromisoformat(v[-1][0]) - dt.date.fromisoformat(x[0])).days - 365) < 20), None)
    if qr:
        m |= {"q": qr[-1][0], "qrev": qr[-1][1], "qcur": qr[-1][2]}
        if yago(qr):
            m["qrev_g"] = (qr[-1][1] / yago(qr) - 1) * 100
    if qi and qr and qi[-1][0] == qr[-1][0]:
        m["qni"] = qi[-1][1]
    return m


UD = lambda v: f"{abs(v):.0f}% {'늘었다' if v >= 0 else '줄었다'}" if abs(v) >= .5 else "거의 그대로다"
ym = lambda d: f"{d[:4]}년 {int(d[5:7])}월"


def build(s):
    """자료철 일곱 항목 [{item, state, note, links}]. state: 확인 / 일부 확인 / 확인 못 함"""
    import business
    m, t = metrics(s["ticker"]), s["ticker"]
    st = next((x for x in (read_json(max((DATA / "stress").glob("*.json"), default=DATA / "none.json")) or {}).get("rows", []) if x["ticker"] == t), None)
    risk = f"과거 최악의 한 달은 {st['worst_1m']}%, 하위 1% 충격은 {st['tail1_1m']}%다." if st else ""
    if not m or "rev" not in m:
        no = "제공처에서 재무 수치를 받지 못했다."
        return [{"item": k, "state": "일부 확인" if k.startswith("미시") and risk else "확인 못 함", "note": risk if k.startswith("미시") and risk else no, "links": []}
                for k in ("회계", "재무", "미시 Risk·시나리오", "오너 활동", "신기술·산업", "가이던스와 실적", "공시·트렌드")] + business.rows(s)
    c, N = m["cur"], m["news"]
    rep = lambda k: "보도 수집에 실패해 확인하지 못했다." if m["news_n"] < 0 else f"최근 14일 관련 보도 {N[k]['n']}건을 분류했다." if N[k]["n"] else "최근 14일 관련 보도는 찾지 못했다."
    acc = []
    if "cfo" in m:
        acc.append(f"영업현금흐름 {won(m['cfo'], c)}, 순이익 {won(m['ni'], c)}." + (" 이익보다 현금이 덜 들어왔다." if m["cfo"] < m["ni"] else ""))
    if m.get("ar_g") is not None and m.get("rev_g") is not None:
        acc.append(f"매출채권은 {UD(m['ar_g'])}(매출은 {UD(m['rev_g'])}).")
    fin = [f"{ym(m['fy'])} 결산 매출 {won(m['rev'], c)}" + (f", 전년보다 {UD(m['rev_g'])}." if m.get("rev_g") is not None else ".")]
    if "opm" in m:
        fin.append(f"영업이익률 {m['opm']:.1f}%" + (f"(전년 {m['opm_p']:.1f}%)." if "opm_p" in m else "."))
    if "netdebt" in m:
        fin.append(f"{'순차입금' if m['netdebt'] > 0 else '순현금'} {won(abs(m['netdebt']), c)}.")
    q = f"{ym(m['q'])} 분기 매출 {won(m['qrev'], m['qcur'])}" + (f", 1년 전보다 {UD(m['qrev_g'])}." if "qrev_g" in m else ".") if "q" in m else "분기 수치는 제공처에 없다."
    row = lambda k, ok, note, n=None: {"item": k, "state": ok, "note": note, "links": N[n]["links"] if n else []}
    return [row("회계", "확인" if len(acc) > 1 else "일부 확인" if acc else "확인 못 함", " ".join(acc) or "현금흐름표가 제공처에 없다."),
            row("재무", "확인" if len(fin) > 1 else "일부 확인", " ".join(fin)),
            row("미시 Risk·시나리오", "확인" if risk else "일부 확인", f"{risk} 규제·소송 보도 {N['규제·소송']['n']}건.".strip(), "규제·소송"),
            row("오너 활동", "일부 확인", (f"한 해 자사주 매입 {won(m['buyback'], c)}. " if "buyback" in m else "") + rep("오너 활동") + " 내부자 거래 신고 원문은 보지 못했다.", "오너 활동"),
            row("신기술·산업", "확인" if "rd" in m else "일부 확인", (f"연구개발비 {won(m['rd'], c)}, 매출의 {m['rd_r']:.1f}%. " if "rd" in m else "연구개발비를 따로 밝히지 않는다. ") + rep("신기술·산업"), "신기술·산업"),
            row("가이던스와 실적", "일부 확인", q + " " + rep("실적·가이던스") + " 회사가 낸 전망 원문은 보지 못했다.", "실적·가이던스"),
            next((row("공시·트렌드", "확인", x["fact"]) | {"links": [link(x)]} for x in sources.load(t) if x["id"] == "sec"), official(t) or row("공시·트렌드", "일부 확인", f"공시 원문은 미연동이다. 최근 14일 보도 {max(0, m['news_n'])}건으로 흐름만 봤다."))] + business.rows(s) + beyond(s) + more(t)


def official(t):
    """회사가 직접 낸 발표. 아직 받은 것이 없으면 None"""
    import newsroom
    L = newsroom.load(t, (now_kst().date() - dt.timedelta(days=30)).isoformat())
    return {"item": "공시·트렌드", "state": "확인" if L[0]["body"] else "일부 확인", "note": f"회사와 당국이 최근 30일 동안 직접 낸 발표와 기록은 {len(L)}건이고, 가장 최근 것은 {int(L[0]['at'][5:7])}월 {int(L[0]['at'][8:])}일 {L[0]['who']}에서 나왔다.",
            "links": [{"at": x["at"], "source": x["who"], "url": x["url"]} for x in L[:3]]} if L else None


def link(x):
    return {"at": "", "source": f"{x['name']} · {x['publisher']}", "url": x["url"]}


def beyond(s):
    """재무제표 밖의 것: 산업 보도의 흐름과 섹터의 위치 (industry.py). [{item, state, note, links}]"""
    import industry
    from common import COMPANY
    out, tr = [], industry.trend(s["desk"])
    if tr:
        out.append({"item": "산업 동향", "state": "확인", "note": tr["fact"], "links": []})
    pl = industry.place(s, read_json(COMPANY / "universe.json")["stocks"])
    if pl:
        out.append({"item": "섹터 위치", "state": "확인", "note": pl["fact"], "links": []})
    import technical
    T, Q = technical.ta(s), technical.quantx(s, read_json(COMPANY / "universe.json")["stocks"])
    if T:  # 기술적분석 데스크가 본 것
        out.append({"item": "차트·거래량", "state": "확인" if any(x["key"] in ("ta_vol", "ta_shelf") for x in T) else "일부 확인", "note": " ".join(x["fact"] for x in T[:3]) + ("" if any(x["key"] in ("ta_vol", "ta_shelf") for x in T) else " 거래량은 아직 받지 못해 매물대는 보지 못했습니다."), "links": []})
    if Q:  # 퀀트가 계산한 것
        out.append({"item": "계량 신호", "state": "확인", "note": " ".join(x["fact"] for x in Q[:2]), "links": []})
    return out


def more(t):
    """담당자가 스스로 고른 자료 (sources.py)."""
    return [{"item": x["name"], "state": "확인", "note": x["fact"], "links": [link(x)]} for x in sources.load(t) if x["id"] != "sec"]


def paragraph(s, n):
    """노트 본문에 들어가는 문단과 출처. 재무 자료가 없으면 None."""
    import business
    biz = set(business.parts(s).values())  # 사업은 따로 한 절을 쓴다 (business.section)
    d = {x["item"]: x for x in build(s) if x["item"] not in biz}
    if d["재무"]["state"] == "확인 못 함":
        return None
    q = d["가이던스와 실적"]["note"].split(" 최근 14일")[0]
    lo = [k for k, x in d.items() if x["state"] != "확인"]
    text = (f"{d['재무']['note']} [{n}] {q} [{n}] {d['회계']['note']} [{n}] "
            f"다만 {', '.join(lo)}에 관한 내용은 원문까지 확인하지 못했으므로 이 노트의 근거로 쓰지 않았다.")
    src = [{"n": n, "name": "Yahoo Finance", "what": f"{s['name']} 재무제표 수치", "url": f"https://finance.yahoo.com/quote/{s['yahoo']}/financials"}]
    for x in [x for x in sources.load(s["ticker"]) if x["id"] != "fedpress"][:6]:  # 담당자가 더 찾아본 자료. 저마다 각주를 단다. 보도자료가 몇 건이라는 말은 이 종목의 근거가 아니다
        k = n + len(src)
        src.append({"n": k, "name": f"{x['publisher']} {x['name']}", "what": x["why"], "url": x["url"]})
        text += f" {x['fact']} [{k}]"
    return text, src


def series(s):
    """도표로 그릴 수 있는 실제 숫자. 한 줄이 도표 하나이고 바로 다음 줄이 그것을 읽는 말이다: '::막대 제목 (단위) | 이름 값 | 자료: 출처'
    모양은 막대, 세로막대, 선, 비중, 도넛, 범위, 묶음, 판정 (화면은 views.js 의 graph 가 그린다)."""
    import quant
    from common import COMPANY
    f, out, nm = (read_json(ROOT / f"{s['ticker']}.json") or {}).get("fin") or {}, [], s["name"]
    yr = lambda d: f"{d[:4]}.{int(d[5:7])}"
    cur = lambda L: UNIT.get(L[-1][2], L[-1][2])
    line = lambda kind, title, cells, src, say: out.append(f"::{kind} {title} | " + " | ".join(cells) + f" | 자료: {src}\n{say}")
    n0, fin = lambda v: f"{v / 1e8:,.0f}", "Yahoo Finance 재무제표"
    rev, op, net, cash = (f.get(f"annual{k}") or [] for k in ("OperatingRevenue", "OperatingIncome", "NetIncome", "OperatingCashFlow"))
    if len(rev) > 1:
        a, b = rev[-2][1], rev[-1][1]
        line("세로막대", f"연 매출 (억 {cur(rev)})", [f"{yr(d)} {n0(v)}" for d, v, _ in rev[-4:]], fin, f"매출은 {yr(rev[-2][0])} 결산 {n0(a)}억 {cur(rev)}에서 {yr(rev[-1][0])} 결산 {n0(b)}억 {cur(rev)}로 {'늘었다' if b >= a else '줄었다'}.")
    o = {d: v for d, v, _ in op}
    mg = [(yr(d), f"{o[d] / v * 100:.1f}") for d, v, _ in rev[-4:] if d in o and v]
    if len(mg) > 1:
        line("선", "영업이익률 (%)", [f"{a} {b}" for a, b in mg], fin, f"영업이익률은 {mg[-2][1]}%에서 {mg[-1][1]}%로 움직였다. 매출 100 가운데 영업으로 남긴 몫이다.")
    nt = {d: v for d, v, _ in net}
    both = [(yr(d), v, o[d], nt[d]) for d, v, _ in rev[-3:] if d in o and d in nt]
    if len(both) > 1:
        line("묶음", f"매출, 영업이익, 순이익 (억 {cur(rev)})", [f"{y}: 매출 {n0(a)}, 영업이익 {n0(b)}, 순이익 {n0(c)}" for y, a, b, c in both], fin, f"매출과 이익이 같은 방향으로 움직이는지 본다. {both[-1][0]} 결산의 순이익은 {n0(both[-1][3])}억 {cur(rev)}다.")
    if net and cash and net[-1][0] == cash[-1][0]:
        line("막대", f"{yr(net[-1][0])} 결산의 순이익과 영업현금흐름 (억 {cur(net)})", [f"순이익 {n0(net[-1][1])}", f"영업현금흐름 {n0(cash[-1][1])}"], fin,
             f"이익만큼 현금이 들어왔는지 견준다. 현금이 이익보다 {'많이' if cash[-1][1] >= net[-1][1] else '적게'} 들어왔다.")
    import house
    led = house.latest(s["ticker"])
    hz = [(lab, led[k]) for k, lab in (("1m", "1개월"), ("3m", "3개월"), ("6m", "6개월"), ("12m", "12개월")) if k in led]
    if len(hz) > 1:
        line("범위", f"기간별 목표가와 ±10% 가격 ({UNIT.get(s['currency'], s['currency'])})", [f"{a} {quant.near(r)['20'][0]:.2f}~{r['median']:.2f}~{quant.near(r)['20'][1]:.2f}" for a, r in hz], "AURUM 예측 원장", f"가운데 점이 목표가이고 막대는 그 ±10%다. 실제 가격이 막대 안에서 끝날 확률은 " + ", ".join(f"{a} {quant.near(r)['10'][2]}%" for a, r in hz) + "로 본다. 기간이 길수록 모르는 것이 많아 낮아진다.")
    desk = [x for x in read_json(COMPANY / "universe.json")["stocks"] if x["desk"] == s["desk"]]
    p = [(x["name"], (house.latest(x["ticker"]).get("12m") or {}).get("p_up")) for x in desk]
    p = sorted(((a, b) for a, b in p if b is not None), key=lambda x: -x[1])
    if len(p) > 1 and nm in dict(p):
        line("막대", "같은 과 종목의 12개월 상승 확률 (%)", [f"{a} {b:g}" for a, b in p], "AURUM 예측 원장", f"같은 과 {len(p)}종목 가운데 {nm}의 12개월 상승 확률은 {"가장 높다" if p[0][1] == dict(p)[nm] else "가장 낮다" if p[-1][1] == dict(p)[nm] else f"{[a for a, _ in p].index(nm) + 1}번째로 높다"}.")
    return out


def sentence(x):
    """글말로 적힌 사실을 존댓말로."""
    import voice
    return voice.polite(x)


def insights(s):
    """이 종목에서 물어볼 만한 것들. q: 질문, fact: 계산된 사실, up/down: 같은 사실의 두 가지 읽기, flip: 생각을 바꿀 조건, lens: 누가 잘 묻고 답하는지"""
    m, px, nm = metrics(s["ticker"]) or {}, market.load(s["ticker"]), s["name"]
    out = []
    import industry
    from common import COMPANY
    for x in (industry.trend(s["desk"]), industry.place(s, read_json(COMPANY / "universe.json")["stocks"])):  # 숫자 밖의 것부터: 산업의 분위기와 섹터의 자리
        if x:
            out.append({k: x[k] for k in ("key", "lens", "q", "fact", "up", "down", "flip")})
    add = lambda key, lens, q, fact, up, down, flip: out.append({"key": key, "lens": lens, "q": q, "fact": fact, "up": up, "down": down, "flip": flip})
    L = {x["id"]: x["fact"] for x in sources.load(s["ticker"])}
    if "interest" in L:  # 사는 사람 쪽에서 본 것
        low, same = "%p 낮다" in L["interest"], "비슷하다" in L["interest"]
        add("customer", "growth", "사는 사람들의 반응은 어떻습니까? 숫자에 잡히기 전에 먼저 보이는 것이 있습니까?", sentence(L["interest"]) + (" " + sentence(L["ratings"]) if "ratings" in L else ""),
            "관심이 처져도 이미 쓰는 사람이 떠난 것은 아닙니다. 매출이 버티면 걱정하지 않겠습니다." if low else "유난히 식은 신호는 없습니다. 지금 매출 흐름이 이어진다고 봅니다." if same else "다른 종목보다 찾아보는 사람이 많습니다. 수요가 살아 있다는 쪽에 무게를 둡니다.",
            "찾아보는 사람이 먼저 줄고 매출이 나중에 따라오는 일이 많습니다. 다음 분기를 조심해서 보겠습니다." if low else "관심은 산 사람의 수가 아닙니다. 매출로 이어지는지 확인하기 전에는 점수를 주지 않겠습니다.",
            "다음 분기 매출이 이 흐름과 반대로 나오면 관심도를 근거에서 빼겠습니다.")
    c = px["c"] if px else []
    r = (c[-1] / c[-64] - 1) * 100 if len(c) > 64 else None
    if r is not None and m.get("qrev_g") is not None:
        gap = (m["qrev_g"] > 0) != (r > 0)
        add("price", "growth", f"매출은 {abs(m['qrev_g']):.0f}% {'늘었는데' if m['qrev_g'] > 0 else '줄었는데'} 주가는 석 달 동안 {abs(r):.0f}% {'올랐' if r > 0 else '내렸'}습니다. 시장이 먼저 본 게 뭡니까?",
            f"최근 분기 매출 증가율은 {m['qrev_g']:.0f}%, 석 달 주가는 {r:+.0f}%입니다.",
            "실적이 주가를 아직 못 따라잡은 게 아니라 주가가 실적을 못 따라간 겁니다." if gap and r < 0 else "성장이 이어진다는 쪽에 값이 매겨져 있고, 숫자가 그 값을 받쳐 줍니다.",
            "지금 숫자가 아니라 다음 분기의 둔화를 값에 넣고 있다고 읽습니다." if r < 0 else "좋은 숫자가 이미 값에 들어가 있어서, 같은 숫자가 또 나와도 더 오르긴 어렵습니다.",
            f"다음 분기 매출 증가율이 {m['qrev_g'] / 2:.0f}% 아래로 내려오면 생각을 바꾸겠습니다.")
    if "cfo" in m and m["ni"] > 0:
        k = m["cfo"] / m["ni"] * 100
        add("cash", "cash", "이익이 실제 현금으로 들어왔습니까? 장부에만 있는 이익이면 이야기가 달라집니다.", f"순이익 100을 벌 때 영업현금은 {k:.0f}만큼 들어왔습니다.",
            "현금이 이익보다 많으니 이익의 질은 걱정하지 않습니다." if k >= 100 else "성장하는 회사는 받을 돈과 재고가 먼저 늘어납니다. 아직은 자연스러운 범위로 봅니다.",
            "감가상각이 큰 업종이라 이 비율만으로 안심할 수는 없습니다." if k >= 100 else "모자란 만큼은 아직 받지 못한 돈입니다. 매출을 앞당겨 잡았는지부터 의심해야 합니다.",
            (f"매출채권 증가율이 매출 증가율({m['rev_g']:.0f}%)을 넘어서면 이익의 질을 다시 따져 보겠습니다." if m.get("rev_g") is not None else "매출채권이 매출보다 빨리 늘면 이익의 질을 다시 따져 보겠습니다."))
    if "opm_p" in m:
        d = m["opm"] - m["opm_p"]
        add("margin", "cash", f"영업이익률이 {abs(d):.1f}%p {'올랐' if d >= 0 else '내렸'}습니다. 한 번 있는 일입니까, 체질이 바뀐 겁니까?", f"영업이익률은 {m['opm_p']:.1f}%에서 {m['opm']:.1f}%가 됐습니다.".replace("-0.0%", "0.0%"),
            "매출이 느는 속도를 비용이 못 따라간 결과라, 매출이 버티는 동안은 이어집니다." if d >= 0 else "투자를 앞당겨 쓴 해로 읽습니다. 매출이 따라오면 돌아올 수 있는 폭입니다.",
            "가장 좋은 해를 기준으로 삼으면 안 됩니다. 저는 두 해 평균으로 낮춰 보겠습니다." if d >= 0 else "가격을 올릴 힘이 줄었다는 신호로 읽습니다. 돌아온다고 가정하지 않겠습니다.",
            f"다음 결산에서 영업이익률이 {(m['opm'] + m['opm_p']) / 2:.1f}%를 지나 반대쪽으로 가면 지금 해석을 버리겠습니다.")
    if "rd_r" in m or "capex_r" in m:
        a, b = m.get("rd_r"), m.get("capex_r")
        add("invest", "growth", "번 돈을 어디에 다시 넣고 있습니까? 그 투자가 언제 숫자로 돌아옵니까?", "매출 가운데 " + ", ".join(x for x in (f"{a:.0f}%를 연구개발에" if a else "", f"{b:.0f}%를 설비에" if b else "") if x) + " 썼습니다.",
            "경쟁사가 따라오기 어려운 크기라, 비용이 아니라 진입 장벽으로 봅니다." if (a or 0) + (b or 0) >= 15 else "적게 쓰고도 버는 구조라 불황에 잘 버팁니다.",
            "돌아오는 시점을 회사도 말하지 못합니다. 수요가 식으면 가장 먼저 짐이 됩니다." if (a or 0) + (b or 0) >= 15 else "새로 심는 것이 적습니다. 긴 기간의 확률을 높게 볼 이유를 저는 못 찾았습니다.",
            "투자 비중이 5%p 넘게 늘었는데 매출 증가율이 꺾이면 투자에 대한 이 판단을 다시 보고드리겠습니다.")
    if m.get("netdebt") is not None and m.get("fcf"):
        nd, f = m["netdebt"], m["fcf"]
        add("debt", "cash", "금리가 더 오래 높게 머물면 이 회사는 버팁니까?", f"{'순차입금' if nd > 0 else '순현금'}이 {won(abs(nd), m['cur'])}, 한 해 잉여현금이 {won(f, m['cur'])}입니다.",
            "스스로 버는 현금으로 감당됩니다. 금리는 이 종목의 첫 번째 변수가 아닙니다." if f > 0 else "아직 투자하는 시기라 음수입니다. 시장이 돈을 대 주는 동안은 문제가 되지 않습니다.",
            f"빚을 현금으로 갚는 데 {nd / f:.1f}년이 걸립니다. 그 사이에 좋은 투자 기회를 놓칠 수 있습니다." if f > 0 and nd > 0 else "현금이 많다는 건 쓸 곳을 못 찾았다는 뜻이기도 합니다." if f > 0 else "밖에서 돈을 구해야 하는 회사입니다. 금리가 높으면 주주 몫부터 줄어듭니다.",
            f"잉여현금이 한 해라도 {won(abs(f) / 2, m['cur'])} 아래로 줄면 결론을 다시 쓰겠습니다.")
    if len(c) > 260:
        r21 = sorted(c[i + 21] / c[i] - 1 for i in range(len(c) - 21))
        tail = r21[max(0, int(len(r21) * .01) - 1)] * 100
        after = [c[i + 42] / c[i + 21] - 1 for i in range(len(c) - 42) if c[i + 21] / c[i] - 1 <= tail / 100 * .7]
        up = sum(x > 0 for x in after) / len(after) * 100 if len(after) > 9 else None
        add("tail", "risk", "당신이 틀린다면 어디까지 틀립니까? 그다음 달은 어땠습니까?", f"백 번에 한 번꼴로 한 달에 {tail:.0f}% 넘게 빠졌습니다." + (f" 크게 빠진 다음 달에 오른 비율은 {up:.0f}%였습니다." if up is not None else ""),
            "크게 빠진 뒤에 판단을 접는 것이 가장 비싼 실수였습니다. 그날은 결론이 아니라 이유부터 보겠습니다." if up is None or up >= 50 else "그래도 구간 안에서 움직이는 날이 훨씬 많습니다. 꼬리 때문에 가운데를 옮기진 않겠습니다.",
            "반등을 기대하고 버티자는 말은 못 하겠습니다. 구간 하단이 깨지면 먼저 줄여 말하겠습니다.",
            f"하루에 {abs(tail) / 3:.0f}% 넘게 빠지면 이 답부터 폐기하겠습니다.")
    return out


# ---------- 사람마다 다르게 ----------
def lean(p):
    t = p.get("tendency") or {}
    return t.get("optimism", 0) + .5 * t.get("trend", 0) >= 0


def lens(p):
    i = p["id"]
    return "cash" if "_fin" in i else "growth" if "_biz" in i else None


def pick(items, p, used=(), want=None):
    """이 사람이 꺼낼 만한 것 하나. 담당 분야가 먼저고, 같은 분야라도 사람마다 다른 것을 고른다."""
    left = [x for x in items if x["key"] not in used]
    w = want or lens(p)
    left = [x for x in left if x["lens"] == w] or left
    return left[sum(map(ord, p["id"])) % len(left)] if left else None


OPEN = {"high": ["제 답은 분명합니다.", "이건 자신 있게 말씀드립니다.", "돌려 말하지 않겠습니다."], "low": ["단정하긴 이릅니다만,", "반대로 볼 여지도 남겨 두고 말씀드리면,", "아직 확신은 절반쯤입니다."], "mid": ["제가 본 건 이렇습니다.", "자료를 다시 보고 왔습니다.", ""]}


def answer(x, p):
    """질문에 대한 이 사람의 답. 확신의 강도는 말문을, 낙관·추세 성향은 읽기를, 위험 선호는 조건을 붙이는지를 정한다."""
    t = p.get("tendency") or {}
    o = OPEN["high" if t.get("conviction", .5) > .62 else "low" if t.get("conviction", .5) < .4 else "mid"]
    out = [o[sum(map(ord, p["id"] + x["key"])) % len(o)], x["fact"], x["up"] if lean(p) else x["down"]]
    if t.get("risk", .5) < .6:
        out.append(x["flip"])
    return " ".join(z for z in out if z)


if __name__ == "__main__":
    import sys
    from common import COMPANY
    S = read_json(COMPANY / "universe.json")["stocks"]
    if "all" in sys.argv:
        MAX_PER_RUN = 99
    print(collect(S))
    assert won(1.2e12, "USD") == "1조 2,000억 달러" and won(-5e10, "EUR") == "-500억 유로"
