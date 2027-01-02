"""목표가 협의. 종목팀과 퀀트팀이 낮에 낸 목표가를 맞춰 본 뒤 다음 종가의 회사 목표가에 들어간다 (오너 지시 2027-01-02).

- 협의(talk): 에이전트가 스스로 청한다(결정의 quant_ask). 맞춰 볼지, 누구에게 무엇을 물을지는 그 사람의 성격과 판단이 정한다. 청하지 않아도 된다.
- 조정 회의(meet): 낮에 나온 목표가가 산식과 크게 다르거나 사람끼리 크게 갈린 종목이 있는 날에만 열린다. 없으면 열지 않는다.
- 퀀트는 맡은 종목의 목표가와 범위의 폭(width 0.7~1.3배)을 낼 수 있다. 둘 다 house.py 가 다른 의견과 함께 가중해 원장에 넣는다.
회의에서 숫자를 고치지 않는다. 말을 듣고 생각이 바뀐 사람은 다음 판단에서 자기 목표가를 다시 낸다."""
import math

import house
from common import DATA, read_json

QT = ("quant_0", "quant_1", "quant_2")
SLOTS = (10 * 60 + 40, 11 * 60 + 15, 14 * 60 + 10, 15 * 60 + 20, 16 * 60 + 30, 17 * 60 + 20)
GAP = .05  # 산식과 이만큼 다르면 맞춰 본다


CALL = {"적극매수": 2, "매수": 1, "중립": 0, "매도": -1, "적극매도": -2}  # 다섯 단계 (오너 지시 2027-01-02)


def opinion(up, days, sigma):
    """의견을 낸 사람이 없을 때의 투자의견. up: 목표가가 지금보다 몇 % 높은가. 주식이 그 기간에 보통 오르는 만큼(연 6%)을 빼고, 그 종목의 평소 움직임의 8% 를 넘으면 한쪽을, 25% 를 넘으면 적극을 고른다.
    의견일 뿐이며 권유가 아니다 (오너 허락 2027-01-02)"""
    more, step = up - 6 * days / 252, 8 * sigma
    side = "매수" if more >= step else "매도" if more <= -step else "중립"
    return f"적극{side}" if abs(more) >= 25 * sigma and side != "중립" else side


def vote(vs):
    """담당자들이 낸 의견(call)을 무게대로 모은 회사의 의견. 낸 사람이 없으면 None"""
    L = [(CALL[v["call"]], v["w"]) for v in vs if v.get("call") in CALL]
    if not L:
        return None
    x = sum(c * w for c, w in L) / sum(w for _, w in L)
    side = "매수" if x > .2 else "매도" if x < -.2 else "중립"
    return f"적극{side}" if abs(x) >= 1.5 else side  # 적극이 무게로 절반은 되어야 회사의 의견도 적극이다


def quant_of(t):
    """그 종목을 맡은 퀀트."""
    return QT[sum(map(ord, t)) % len(QT)]


def agenda(views, stocks):
    """12개월 목표가가 산식과 크게 다르거나 사람끼리 갈린 종목. 차이가 큰 순서. [{s, quant, sigma, calls, gap}]"""
    out = []
    for s in stocks:
        calls = [v for v in views.get((s["ticker"], "12m"), []) if v.get("target") and v["id"] not in QT]
        b = calls and house.latest(s["ticker"]).get("12m")
        if not b:
            continue
        q, P = b["quant"]["median"], [v["target"] for v in calls]
        gap = max(max(abs(math.log(p / q)) for p in P), math.log(max(P) / min(P)))
        if gap >= GAP:
            out.append({"s": s, "quant": q, "sigma": b["sigma"], "calls": sorted(calls, key=lambda v: -abs(math.log(v["target"] / q))), "gap": gap})
    return sorted(out, key=lambda x: (-x["gap"], x["s"]["ticker"]))


def tasks(stocks, views):
    """퀀트가 오늘 볼 종목 {퀀트 id: {ticker: [종목팀이 낸 목표가와 이유]}}. 산식과 차이가 큰 것부터 네 종목."""
    out = {}
    for x in agenda(views, stocks):
        mine = out.setdefault(quant_of(x["s"]["ticker"]), {})
        if len(mine) < 4:
            mine[x["s"]["ticker"]] = [{"who": v["id"], "target": v["target"], "reason": v["reason"]} for v in x["calls"][:4]]
    return out


def clean(x, i, tickers, script):
    """quant_ask 검사."""
    if isinstance(x, dict) and x.get("ticker") in tickers and len(script(x.get("lines"), 2)) >= 2:
        return {"ticker": x["ticker"], "lines": script(x["lines"], 2)}
    return None


def step(D):
    if D.wd >= 5:
        return
    S, stocks = D.S, D.soc.stocks
    old = read_json(DATA / "society" / "days" / f"{D.day.isoformat()}.json") or {}
    past, since = old.get("events", []), int(old["as_of"][:2]) * 60 + int(old["as_of"][3:5]) if old.get("as_of") else -1  # 지난 갱신까지는 이미 공개했다. 그 뒤의 시각이면 잡는다
    when = lambda ids, dur: next((m for m in SLOTS if m > since and all(D.free(i, m, m + dur) for i in ids)), None)
    money = lambda s, v: ("€" if s["currency"] == "EUR" else "$") + f"{v:,.2f}"
    for i, d in sorted(D.ai.items()):
        ask = d.get("quant_ask")
        s = ask and next((s for s in stocks if s["ticker"] == ask["ticker"]), None)
        you = s and (s["senior"] if i in QT or i == "qh" else quant_of(s["ticker"]))
        tag = s and f"{s['name']} 목표가 협의"
        if not s or i not in S or you not in S or any(e.get("tag") == tag and e["actor"] == i for e in past):
            continue
        m = when((i, you), 8)
        if m:
            D.add(m, "consult", i, you, ask["lines"][0][1], dur=8, tag=tag, dlg=[["A" if w == "me" else "B", x] for w, x in ask["lines"]])
            D.say(m + 8, "업무", f"[목표가 협의] {S[i]['title']} ↔ {S[you]['title']}: {s['name']}", [i, you])
    if any(e.get("title") == "목표가 조정 회의" for e in past):
        return
    L = [x for x in agenda(house.collect(D.day), stocks) if x["s"]["senior"] in S][:3]
    chair = next((i for i in ("qh", "quant_2") if i in S), None)
    if not L or not chair:
        return
    team = [i for i in dict.fromkeys([x["s"]["senior"] for x in L] + [quant_of(x["s"]["ticker"]) for x in L]) if i != chair and i in S]
    m = next((m for m in (15 * 60 + 40, 16 * 60 + 10, 16 * 60 + 50, 17 * 60 + 25) if m > since and D.free(chair, m, m + 20) and sum(D.free(i, m, m + 20) for i in team) >= 2), None)
    if not m:
        return
    team = [i for i in team if D.free(i, m, m + 20)]
    dlg = [["A", f"오늘 나온 목표가 가운데 산식과 차이가 큰 {len(L)}건을 맞춰 봅시다."]]
    for x in L:
        s, v = x["s"], x["calls"][0]
        a, q = s["senior"], quant_of(s["ticker"])
        if a in team:
            mine = next((c for c in x["calls"] if c["id"] == a), None)
            dlg.append([str(team.index(a)), f"{s['name']} 12개월은 {money(s, (mine or v)['target'])}로 봅니다. {(mine or v)['reason'].rstrip('.')}." if mine else f"{s['name']}에서는 {S[v['id']]['title'] if v['id'] in S else '팀원'}의 {money(s, v['target'])}가 산식과 가장 멉니다. 근거는 이렇습니다. {v['reason'].rstrip('.')}."])
        part = abs(math.log(v["target"] / x["quant"])) / x["sigma"] * 100
        dlg.append([str(team.index(q)) if q in team else "A", f"산식은 {money(s, x['quant'])}입니다. 차이는 이 종목이 한 해에 평소 움직이는 폭의 {part:.0f}%쯤이라 " + ("한도에 가깝습니다. 근거가 그만큼 센지 한 번 더 봐 주세요." if part >= 70 else "충분히 나올 수 있는 값입니다.")])
    dlg.append(["A", "숫자는 각자 다시 보고 오늘 안에 내 주세요. 다음 종가의 목표가에 넣고, 만기에 산식과 나란히 채점하겠습니다."])
    D.add(m, "meeting", chair, "score_room", dlg[0][1], dur=20, with_=team, title="목표가 조정 회의", kind="수시", v=2, dlg=dlg)
    D.say(m + 20, "회의", f"[목표가 조정 회의] {', '.join(x['s']['name'] for x in L)}의 12개월 목표가를 종목팀과 퀀트팀이 맞춰 봤다.", [chair] + team)
