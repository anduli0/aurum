"""업무 산출물. 사무실의 보고·결재 장면은 여기서 나온 실제 산출물이 움직인 것이다.

- 보고하러 가는 사람은 들고 갈 것이 있어야 한다: 자기 담당의 실제 자료(시세, 재무제표, 원장, 보도, 거시 지표)로 낸 판단 한 건(주장, 근거, 틀렸다고 볼 조건).
- 상사는 그 산출물을 실제로 검사해 통과시키거나 돌려보낸다. 확률로 정하지 않는다. 돌려받으면 다른 자료로 고친 산출물을 다시 낸다.
- 회의에서 맡은 일은 업무 지시로 남고, 맡은 사람의 다음 산출물이 그 일을 끝낸다.
- 통과한 종목 산출물은 회사 판단(house.py)에 의견으로 들어간다.
기록: data/work/<날짜>.json"""
import datetime as dt

import coach
import habits
import learn
import council
from common import API, DATA, read_json, rng, write_json

ROOT = DATA / "work"


def prior(D):
    """직전 근무일의 산출물과 끝나지 않은 업무 지시."""
    if not hasattr(D, "_prior"):
        d, D._prior = D.day, {"products": [], "orders": []}
        for _ in range(5):
            d -= dt.timedelta(days=1)
            x = read_json(ROOT / f"{d.isoformat()}.json")
            if x and x["products"]:
                D._prior = x
                break
    return D._prior


def make(D, a, used=()):
    """a가 지금 낼 수 있는 산출물 한 건. 맡은 업무 지시가 있으면 그것부터 한다."""
    done = {p.get("order") for p in D.products if p.get("order")}
    o = next((o for o in prior(D)["orders"] if o["who"] == a and o["state"] != "완료" and o["do"] not in done), None)
    j = council.judge(D, a, set(used), want=o and o["key"])
    if not j:
        return None
    pos = j["pos"] if isinstance(j["pos"], str) else j["pos"][sum(map(ord, a + D.day.isoformat())) % len(j["pos"])]
    return {"by": a, "key": j["key"], "subj": j["subj"], "claim": pos, "why": j["why"], "flip": j["flip"], "ticker": j.get("ticker"), "stance": j.get("stance", 0), "mat": bool(j.get("mat")),
            "order": o["do"] if o and j["key"] == o["key"] else None, "ai": j["key"].startswith("ai")}


def check(D, p, b):
    """상사 b가 산출물을 검사한다. (통과 여부, 상사의 말). 기준은 상사의 스타일마다 다르다."""
    st, last = coach.style(b), next((x for x in prior(D)["products"] if x["by"] == p["by"]), None)
    if last and last["why"] == p["why"]:
        return False, "어제와 근거가 한 글자도 다르지 않습니다. 새로 본 자료로 다시 오세요."
    n = sum(ch.isdigit() for ch in p["why"])
    if st == "숫자" and n < 2:
        return False, "근거에 숫자가 없습니다. 얼마나인지 적어 오세요."
    if st == "새로움" and not p["mat"] and not p["order"]:
        return False, "달라진 게 없다는 보고는 한 줄이면 됩니다. 우리 종목에 실제로 닿는 걸 찾아오세요."
    if st == "최악" and not any(ch.isdigit() for ch in p["flip"]):
        return False, "언제 틀렸다고 볼지 숫자가 없습니다. 그 선부터 정해 오세요."
    if st == "직설" and len(p["claim"]) + len(p["why"]) > 150:
        return False, "깁니다. 주장 하나, 근거 하나만 남기세요."
    return True, coach.line(b, 6, p["by"] + p["key"] + D.day.isoformat())


def submit(D, a, b):
    """보고 한 건: 산출물을 만들고 검사받는다. 돌려보내면 고친 것까지 준비한다."""
    mine = {x["key"] for x in D.products if x["by"] == a}  # 하루에 같은 것을 두 번 들고 가지 않는다
    p = make(D, a, mine)
    if not p:
        return True
    if rng("ready", D.day.isoformat(), a, len(D.products)).random() < learn.ready(D, a):  # 교육에서 익힌 대로 내기 전에 스스로 점검한다: 걸릴 것이 보이면 더 나은 자료로 바꿔 간다
        for _ in range(3):
            if check(D, p, b)[0]:
                break
            q = make(D, a, mine | {p["key"]})
            if not q:
                break
            mine, p = mine | {p["key"]}, q
    ok, word = check(D, p, b)
    D.products.append({**p, "to": b, "ok": ok, "word": word, "t": None})
    if not ok:
        seen, ok2 = mine | {p["key"]}, False
        for _ in range(4):  # 지적을 피해 가는 자료를 찾을 때까지. 못 찾으면 바뀐 것이 없다고 정직하게 적는다
            q = make(D, a, seen)
            if not q:
                break
            seen.add(q["key"])
            ok2, w2 = check(D, q, b)
            if ok2:
                break
        else:
            q, w2 = None, None
        if not q or not ok2:
            q, w2 = {**p, "claim": f"{p['subj']}에는 새로 판단할 것이 없다는 결론입니다.", "stance": 0}, "없으면 없다고 쓰는 게 맞습니다. 그대로 둡시다."
        D.products.append({**q, "to": b, "ok": True, "word": w2, "t": None, "again": word})
    return ok


def scene(D, a, b, t, again=None):
    """방금 낸 산출물을 보고 장면의 대사로. [(첫 보고 대사), (재보고 대사)]"""
    ps = [p for p in D.products if p["by"] == a and p["to"] == b and p["t"] is None]
    if not ps:
        return None
    ps[0]["t"] = t
    ASK = ["언제 그 판단을 접겠습니까?", "틀렸다는 걸 무엇으로 알 수 있습니까?", "반대로 볼 조건은 뭡니까?", "어디까지 가면 생각을 바꿉니까?"]
    ask = ASK[sum(map(ord, a + ps[0]["key"])) % len(ASK)]
    out = [[["A", ps[0]["claim"]], ["A", ps[0]["why"]], ["B", coach.line(b, 5, a + ps[0]["key"], q=ask)], ["A", ps[0]["flip"]], ["B", ps[0]["word"]]]]
    out[0] = habits.shape(D.S[a], ps[0], out[0])  # 말하는 순서와 방식은 그 사람의 일하는 방식대로
    if len(ps) > 1:
        ps[1]["t"] = again or t + 19
        out.append([["A", ("제가 틀렸습니다. 다시 봤습니다. " if D.S[a]["strength"] == "틀렸을 때 가장 먼저 인정한다" else "지적하신 곳을 다시 봤습니다. ") + ps[1]["claim"]], ["A", ps[1]["why"]], ["B", ps[1]["word"]]])
    return out


def save(D, cut):
    """지금까지 나온 산출물과 업무 지시를 남긴다. 아직 오지 않은 시각의 것은 싣지 않는다."""
    ps = [{**p, "t": f"{int(p['t']) // 60:02d}:{int(p['t']) % 60:02d}"} for p in D.products if p["t"] is not None and (cut is None or p["t"] + 5 <= cut)]
    old = read_json(ROOT / f"{D.day.isoformat()}.json")
    if old is None:  # 이 기록을 처음 남기는 날: 그 전에 이미 공개된 보고와 회의는 예전 방식이라 산출물로 적지 않는다
        o = read_json(DATA / "society" / "days" / f"{D.day.isoformat()}.json") or {}
        old = {"since": o["as_of"] if o.get("live") else "00:00"}
    since = old.get("since", "00:00")
    ps = [p for p in ps if p["t"] > since]
    keep = {(p["by"], p["t"]) for p in old.get("products", [])}  # 이미 낸 산출물은 바꾸지 않는다
    ps = sorted(old.get("products", []) + [p for p in ps if (p["by"], p["t"]) not in keep], key=lambda p: p["t"])
    closed = {p["order"]: p for p in ps if p.get("order")}
    orders = [{**o, "state": "완료", "result": closed[o["do"]]["claim"] + " " + closed[o["do"]]["why"], "done": D.day.isoformat()} if o["state"] != "완료" and o["do"] in closed else o
              for o in prior(D)["orders"] if o["state"] != "완료" or o.get("done") == D.day.isoformat()]
    have = {(o["who"], o["do"]) for o in orders}
    for m in D.meetings:
        if m["t"][11:16] > since and (cut is None or int(m["t"][11:13]) * 60 + int(m["t"][14:16]) + m["dur"] <= cut):
            orders += [{**o, "from": m["title"], "at": m["t"], "state": "진행"} for o in m.get("orders", []) if (o["who"], o["do"]) not in have]
    x = {"date": D.day.isoformat(), "since": since, "products": ps, "orders": orders[-60:]}
    write_json(ROOT / f"{D.day.isoformat()}.json", x)
    write_json(API / "work" / f"{D.day.isoformat()}.json", x)


def views(day):
    """통과한 종목 산출물 가운데 방향이 있는 것: 회사 판단에 넣을 의견 [{id, ticker, tilt, reason}]"""
    last = {}
    for p in (read_json(ROOT / f"{day.isoformat()}.json") or {}).get("products", []):
        if p["ok"] and p.get("ticker") and p.get("stance"):
            last[(p["by"], p["ticker"])] = {"id": p["by"], "ticker": p["ticker"], "tilt": p["stance"], "reason": p["claim"][:80]}
    return list(last.values())
