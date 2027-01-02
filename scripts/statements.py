"""주요 인사의 발언 분석. 보도가 몇 건인지가 아니라 무슨 말을 했고, 얼마나 힘이 있는 말이고, 어디로 번지는지를 본다 (오너 지시 2027-01-02).

- 쓰기: SNS·발언 담당(에이전트)이 공개 원문을 읽고 data/voices/decide/said.json 에
    {"이름": [{"at": "YYYY-MM-DD", "said": 무슨 말을 했나(내 말로, 숫자는 원문 그대로), "claim": 그 말의 요지 한 줄(소제목이 된다), "aim": 무엇을 노린 말로 보는가,
               "power": "결정권|압박|의견", "power_why": 이 사람이 실제로 정할 수 있는 것과 없는 것, "did": "실행|예고|말" (이미 서명하거나 내놓았나, 하겠다고 했나, 말뿐인가), "scope": "나라 밖|경제 전체|한 산업|한 회사", "reach": 누구를 거쳐 어디로 번지는가(문장으로), "when": "바로|몇 주|한 해 넘게",
               "hits": {"티커": "up|down|mixed"}, "watch": 무엇이 나오면 말이 현실이 된 것인가, "url": "https://...", "seen": ["원문 낱말", "원문 낱말"]}]}
- 검사: 원문을 다시 열어 숫자와 seen 이 있는지 본다 (business.py 와 같은 방식). python scripts/statements.py check
- 재기: 발언 뒤 첫 거래일에 관련 종목과 지수가 평소 하루 폭의 몇 배로 움직였는지, 보도가 며칠 전보다 얼마나 늘었고 몇 개 매체로 퍼졌는지는 스크립트가 계산한다
- 쓰임: 주요 인사 리포트(reports.voices_rep), 종목팀이 읽는 오늘의 일(issues)"""
import datetime as dt
import statistics
import sys

import business
import feeds
import market
from common import COMPANY, DATA, now_kst, read_json, write_json

DECIDE, STORE = DATA / "voices" / "decide", DATA / "voices" / "_said"
POWER = {"결정권": 3, "압박": 2, "의견": 1}
DID = {"실행": 1.5, "예고": 1, "말": .6}
SCOPE = {"나라 밖": 4, "경제 전체": 3, "한 산업": 2, "한 회사": 1}
DAYS = 4  # 금요일의 말을 월요일에 읽을 수 있게


def shape(name, x):
    """형식이 맞으면 정리한 것, 아니면 (None, 이유)."""
    T = {s["ticker"] for s in read_json(COMPANY / "universe.json")["stocks"]}
    if not isinstance(x, dict) or not all(str(x.get(k) or "").strip() for k in ("at", "said", "claim", "power_why", "reach", "url")) or x.get("power") not in POWER or x.get("did") not in DID or x.get("scope") not in SCOPE:
        return None, "형식이 맞지 않음"
    from reports import lint
    words = " ".join(str(x.get(k) or "") for k in ("said", "claim", "aim", "power_why", "reach", "watch"))
    if lint(words):
        return None, f"사규에서 쓰지 않는 표현 {lint(words)}"
    import sources
    if sources.numbers(" ".join(str(x.get(k) or "") for k in ("claim", "aim", "power_why", "reach", "watch"))) - sources.numbers(str(x["said"])):
        return None, "said 에 없는 숫자를 해석에 씀"
    return {"name": name, **{k: str(x.get(k) or "").strip()[:n] for k, n in (("at", 10), ("said", 320), ("claim", 60), ("aim", 200), ("power", 4), ("did", 4), ("scope", 8), ("power_why", 200), ("reach", 260), ("when", 8), ("watch", 160), ("url", 400))},
            "hits": {k: v for k, v in (x.get("hits") or {}).items() if k in T and v in ("up", "down", "mixed")}}, None


def check():
    """새로 쓴 발언을 원문과 대조해 쌓는다. 돌려주는 것: 못 받은 것 [(이름, 이유)]"""
    D, ok = read_json(DECIDE / "said.json") or {}, read_json(DECIDE / "_ok.json") or {}
    p = STORE / "said.json"
    old = read_json(p) or {"items": [], "done": []}
    bad, new = [], []
    for name, L in D.items():
        for w in (L if isinstance(L, list) else [])[:3]:
            h = business._hash({"n": name, **w} if isinstance(w, dict) else w)
            if h in old["done"]:
                continue
            x, err = shape(name, w)
            if x:
                _, err = business.verify({"part": "said", "fact": x["said"], "read": "본다.", "name": name, "publisher": "원문", "url": x["url"], "seen": w.get("seen")})
                if err and not (err.startswith("원문을 열지") and h in ok):
                    x = None
            if x:
                new.append({**x, "h": h})
            else:
                bad.append((name, err))
            if x or not str(err).startswith("원문을 열지"):
                old["done"] = (old["done"] + [h])[-200:]
    if new or bad:
        keep = [x for x in old["items"] if (x["name"], x["url"]) not in {(n["name"], n["url"]) for n in new}]
        write_json(p, {"items": (new + keep)[:120], "done": old["done"], "bad": bad})
    return bad


def reaction(x):
    """발언 뒤 첫 거래일에 관련 종목이 얼마나 움직였나 [(티커, 등락 %, 평소 하루 폭의 몇 배, 날짜)]. 아직 장이 열리지 않았으면 빈 목록."""
    out = []
    for t in x["hits"]:
        px = market.load(t)
        k = next((k for k, d in enumerate(px["d"]) if d >= x["at"]), None) if px else None
        if not k or k < 30:
            continue
        r = [(b / a - 1) * 100 for a, b in zip(px["c"][k - 31:k - 1], px["c"][k - 30:k])]
        out.append((t, (px["c"][k] / px["c"][k - 1] - 1) * 100, abs(px["c"][k] / px["c"][k - 1] - 1) * 100 / (statistics.pstdev(r) or 1), px["d"][k]))
    return out


def spread(name):
    """(최근 이틀 보도 수, 그 전 며칠 평균의 몇 배, 커뮤니티 글 수). 얼마나 퍼졌는지를 보는 보조 자료일 뿐이다."""
    F = [read_json(p) or {} for p in sorted((DATA / "voices").glob("20*.json"))[-8:]]
    N = [next((p["n"] for p in f.get("people", []) if p["name"] == name), None) for f in F]
    N = [n for n in N if n is not None]
    c = next((p.get("community") for p in (F[-1].get("people", []) if F else []) if p["name"] == name), None) or {}
    return (N[-1] if N else 0), (N[-1] / statistics.mean(N[:-1]) if len(N) > 2 and statistics.mean(N[:-1]) else None), c.get("n", 0)


def load():
    """{이름: [최근 발언]} 힘이 센 말과 새로운 말이 먼저."""
    since, out = (now_kst().date() - dt.timedelta(days=DAYS)).isoformat(), {}
    for x in (read_json(STORE / "said.json") or {}).get("items", []):
        if x["at"] >= since:
            out.setdefault(x["name"], []).append(x)
    return {k: sorted(v, key=lambda x: -POWER[x["power"]] * DID[x["did"]] * SCOPE[x["scope"]])[:2] for k, v in out.items()}


def weight(x):
    """파급력: 말의 힘 × 이미 한 일인가 × 번지는 넓이 × 실제로 움직인 정도. 보도 건수는 넣지 않는다."""
    R = reaction(x)
    return POWER[x["power"]] * DID[x["did"]] * SCOPE[x["scope"]] * (1 + max(0, min(3, max((r[2] for r in R), default=0)) - 1) / 2)  # 평소의 흔들림을 넘은 만큼만 더한다


if __name__ == "__main__":
    for n, e in check():
        print("못 받음:", n, "|", e)
    D, L = read_json(DECIDE / "said.json") or {}, {x["h"]: x["at"] for x in (read_json(STORE / "said.json") or {}).get("items", [])}
    write_json(DECIDE / "_ok.json", {h: L[h] for n, v in D.items() for w in v if isinstance(w, dict) and (h := business._hash({"n": n, **w})) in L})
    print("확인된 발언:", {k: [x["claim"] for x in v] for k, v in load().items()}, "| 아직 없는 사람:", [p[0] for p in __import__("staffing").WATCHLIST if p[0] not in load()])
