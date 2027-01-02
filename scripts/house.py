"""회사 판단(하우스 뷰): 퀀트 기준 예측 위에 직원이 직접 낸 목표가를 얹어 회사의 목표가 하나를 정한다.

흐름
  1. 종목팀 직원(Claude 에이전트)이 agents brief 의 forecast_task 를 보고 담당 종목의 1개월·3개월·12개월 목표가를 한 가격으로 낸다
     (target, 이유 한 줄). 목표가를 내지 않은 의견은 방향(tilt -2~+2)만 쓴다. 실제 자료만 근거로 쓴다.
  2. collect(): 최근 30일 안에 낸 의견 가운데 사람마다 마지막 것을 파워 × 비계량 요소(성격·관계)로 가중해 합친다. 파워 = 직급 기본값 + 포상 + 평판.
     성격: 외향·성실은 목소리 크기, 예민한 사람이 지쳐 있으면 확신을 낮춘다. 늘 낙관적인 사람의 상향은 조금 깎고, 신중한 사람의 상향은 조금 높게 친다(하향은 반대).
     관계: 친한 사이가 같은 방향이면 겹친 의견으로 보아 낮추고, 경쟁 상대가 같은 결론이거나 친한데도 다르게 말하면 높인다.
     성격·관계의 영향은 가중치 ±30% 안으로 묶는다. 사람마다 무엇이 얼마나 반영됐는지 원장에 함께 적는다(q, adj, why).
  3. 회사 목표가 = 기준 예측 × exp(의견이 옮긴 폭의 가중 평균). 한도는 그 기간의 평소 움직임(1 시그마). 방향만 낸 의견은 한 단계에 연 2%p로 친다.
     만기 성적이 쌓이면 의견을 얼마나 믿을지(improve 의 tilt_scale)가 스스로 늘고 준다. 의견이 없는 기간은 앞뒤 기간의 폭을 이어 지그재그를 막는다.
  4. 원장 data/forecasts/house/<티커>.jsonl 에 추가 전용으로 기록한다. 기준 예측 줄은 그대로 두어 둘을 따로 채점한다.
     새 종가가 나올 때 한 번 정하고 그날은 바꾸지 않는다. 낮에 나온 의견은 다음 종가의 목표가에 들어간다 (리포트와 화면의 가격이 하루 안에서 달라지지 않게).
  5. settle(): 만기가 온 의견마다 한 번 정산해 평판·파워를 올리고 내린다. 목표가는 기준 예측보다 실제 가격에 가까웠는지로, 방향 의견은 방향으로 본다.
수치는 모두 이 스크립트가 계산한다(my-company.md §1 ④). 에이전트는 목표가와 이유를 낸다.
"""
import datetime as dt
import json
import math
from statistics import NormalDist

import market
import quant
from common import COMPANY, DATA, ROOT as REPO, now_kst, read_json, write_json

ROOT = DATA / "forecasts" / "house"
HZ = ("1m", "3m", "12m")
PER_TILT = 0.02  # tilt 1 = 기대수익 연 2%p
KEEP = 30        # 한 번 낸 의견이 살아 있는 날수
CURVE = ("1w", "1m", "3m", "6m", "12m", "2y", "3y", "5y")


def factors(vs, S, traits, stress, rel):
    """비계량 요소. 같은 종목·기간의 의견 묶음 vs 에 q(가중 배수), adj(성향을 덜어 낸 의견), why(반영한 이유)를 붙인다."""
    for v in vs:
        i, t = v["id"], traits.get(v["id"]) or {}
        opt, why = (S[i].get("tendency") or {}).get("optimism", 0), []
        q = 1 + 0.2 * (t.get("E", .5) - .5) + 0.2 * (t.get("C", .5) - .5)
        if t.get("N", 0) * stress.get(i, 0) > .2:
            q *= 1 - 0.3 * t["N"] * stress[i]
            why.append("예민한 편인데 지쳐 있어 확신을 낮춰 봄")
        for o in vs:
            x = rel.get("|".join(sorted((i, o["id"])))) if o is not v else None
            if not x or not v["tilt"] or not o["tilt"]:
                continue
            same, name = v["tilt"] * o["tilt"] > 0, S[o["id"]]["title"]
            if same and x["riv"] >= 12:
                q *= 1.08
                why.append(f"경쟁 상대({name})와 같은 결론이라 높여 봄")
            elif same and x["aff"] >= 50:
                q *= 0.92
                why.append(f"친한 사이({name})와 같은 방향이라 낮춰 봄")
            elif not same and x["aff"] >= 50:
                q *= 1.05
                why.append(f"친한 사이({name})인데도 다르게 말해 높여 봄")
        v["q"] = round(max(.7, min(1.3, q)), 3)
        v["adj"] = round(max(-2, min(2, v["tilt"] - 0.3 * opt)), 2) if v["tilt"] else 0
        if v["tilt"] and abs(opt) >= .3:
            more = (v["tilt"] > 0) != (opt > 0)
            why.append(f"평소 {'낙관적' if opt > 0 else '신중한 편'}이라 {'상향' if v['tilt'] > 0 else '하향'}을 {'더 무겁게' if more else '덜어'} 봄")
        v["why"] = why
    return vs


def collect(day=None):
    """최근 KEEP일의 의견을 종목·기간별로 모은다. 사람마다 마지막으로 낸 것. {(ticker, hz): [{id, tilt, target, at, reason, w, q, adj, why}]}"""
    import agents
    import work
    day = day or now_kst().date()
    S = {s["id"]: s for s in read_json(COMPANY / "roster.json")["staff"]}
    P = (read_json(REPO / "site" / "api" / "society" / "people.json") or {}).get("people", {})  # 평판·성격·포상 (사내 상태 내보내기)
    rel = (read_json(DATA / "society" / "state.json") or {}).get("rel", {})  # 어제까지 확정된 관계
    got = {}
    for n in range(KEEP, -1, -1):
        d = day - dt.timedelta(days=n)
        for i, p in ((agents.load(d) or {}).get("people") or {}).items():
            for v in p.get("views") or []:
                if i in S:
                    got[(v["ticker"], v["hz"], i)] = {"id": i, "tilt": v["tilt"], **{k: v[k] for k in ("target", "width") if v.get(k)}, "at": d.isoformat(), "reason": v["reason"].replace("p_up", "상승 확률")}
        for v in work.views(d):  # 상사의 검사를 통과한 종목 산출물. 본인이 직접 낸 의견이 있으면 그것이 먼저다
            if v["id"] in S:
                got.setdefault((v["ticker"], "12m", v["id"]), {"id": v["id"], "tilt": v["tilt"], "at": d.isoformat(), "reason": v["reason"]})
    out = {}
    for (t, hz, _), v in got.items():
        out.setdefault((t, hz), []).append(v)
    for vs in out.values():
        factors(vs, S, {i: p.get("traits") for i, p in P.items()}, {i: p.get("stress", 0) for i, p in P.items()}, rel)
        for v in vs:
            p = P.get(v["id"], {})
            v["w"] = round(max(1, S[v["id"]]["power"] + p.get("bonus", 0)) * (0.5 + p.get("rep", 50) / 100) * v["q"], 2)
    return out


def issue(stock, views, now=None):
    """기준 예측 최신 줄에 의견을 얹어 회사 목표가를 원장에 추가한다. 같은 기준일·기간이면 다시 내지 않는다."""
    now = now or now_kst()
    t = stock["ticker"]
    p = ROOT / f"{t}.jsonl"
    have = {json.loads(l)["key"] for l in p.read_text(encoding="utf-8").splitlines() if l.strip()} if p.exists() else set()
    last = {}
    for r in quant.read_ledger(t):
        last[r["hz"]] = r
    import improve
    trust = improve.state()["tilt_scale"]  # 만기 성적에 따라 스스로 조정한 반영 폭
    old = {r["hz"]: r["median"] for r in read(t)}
    N = NormalDist()
    days = {hz: quant.trading_days_between(stock["market"], dt.date.fromisoformat(last[hz]["as_of"]), dt.date.fromisoformat(last[hz]["target"])) for hz in CURVE if hz in last}
    # 퀀트팀이 본 범위의 폭. 종목 하나에 하나만 두어 기간 사이가 뒤집히지 않게 한다
    W = {v["id"]: v["width"] for hz in HZ for v in views.get((t, hz)) or [] if v.get("width")}
    wide = round(max(.7, min(1.3, sum(W.values()) / len(W))), 2) if W else 1
    views = {k: [v for v in vs if v.get("target") or not v.get("width")] for k, vs in views.items()}  # 폭만 말한 사람은 가격에는 표를 던지지 않은 것이다
    move = {}
    for hz in HZ:
        b, vs = last.get(hz), views.get((t, hz))
        if b and vs:
            pull = lambda v: trust * (math.log(v["target"] / b["median"]) * (v["adj"] / v["tilt"] if v["tilt"] else 1) if v.get("target") else PER_TILT * v["adj"] * days[hz] / 252)
            move[hz] = max(-b["sigma"], min(b["sigma"], sum(v["w"] * pull(v) for v in vs) / sum(v["w"] for v in vs)))
    if not move and wide == 1:
        return []
    line = [(0, 0.0)] + sorted((days[hz], x) for hz, x in move.items())
    rows = []
    for hz in CURVE:
        b, vs = last.get(hz), views.get((t, hz)) or []
        key = b and f"{b['key']}|house"
        if not b or key in have:
            continue
        shift = move[hz] if hz in move else max(-b["sigma"], min(b["sigma"], along(line, days[hz])))
        m0, sig = math.log(b["median"] / b["base"]), b["sigma"]
        # 기준 확률에는 과거 상승 빈도가 섞여 있어 다시 계산하지 않고, 이동이 만든 차이만 더한다
        d = (N.cdf((m0 + shift) / sig) - N.cdf(m0 / sig)) * 100 if sig > 0 else 0
        p_up = int(min(99, max(1, round(b["p_up"] + d))))
        med = round(b["median"] * math.exp(shift), 2)
        B = quant.bands(med, sig * wide)
        rows.append({"key": key, "ticker": t, "hz": hz, "label": b["label"], "stage": b["stage"], "kind": "house",
                     "issued_at": now.isoformat(timespec="seconds"), "as_of": b["as_of"], "target": b["target"], "base": b["base"],
                     "median": med, "lo": B[str(quant.BAND)][0], "hi": B[str(quant.BAND)][1], "band": quant.BAND, "bands": B, "p_up": p_up,
                     "sigma": round(sig * wide, 5), **({"width": wide} if wide != 1 else {}), "shift": round(shift, 4), "baseline": {"median": b["median"], "p_up": b["p_up"]}, "prev_median": old.get(hz) or b.get("prev_median"),
                     "reason": (f"종목팀 의견 {len(vs)}건을 반영해" if vs else "앞뒤 기간의 의견을 이어") + (f" 기준 예측 {b['median']:,.2f}에서 {(math.exp(shift) - 1) * 100:+.1f}% 옮김" if abs(shift) >= .0005 else " 기준 예측과 같게 봄") + (f". 퀀트팀이 범위의 폭을 {wide}배로 봄" if wide != 1 else ""),
                     "views": [{k: v[k] for k in ("id", "tilt", "target", "at", "adj", "w", "q", "why", "reason") if k in v} for v in sorted(vs, key=lambda v: -v["w"])]})
    if rows:
        ROOT.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    return rows


def along(line, h):
    """의견이 옮긴 폭을 기간 사이로 잇는다. 마지막 의견보다 긴 기간은 그 폭을 그대로 둔다."""
    for (h0, x0), (h1, x1) in zip(line, line[1:]):
        if h <= h1:
            return x0 + (x1 - x0) * (h - h0) / (h1 - h0)
    return line[-1][1]


def latest(t):
    """기간별 회사의 예측: 목표가(median)와 범위. 의견을 얹은 회사 판단이 있으면 그 값이고, 없으면 기준 예측이다. 기준 예측은 quant 에 남는다."""
    own, out = {r["key"]: r for r in read(t)}, {}
    for r in quant.read_ledger(t):
        out[r["hz"]] = r
    for hz, r in out.items():
        h = own.get(f"{r['key']}|house")
        x = {**r, **{k: h[k] for k in ("median", "p_up", "sigma", "reason", "prev_median", "views") if k in h}} if h else {**r}
        x["bands"] = quant.bands(x["median"], x["sigma"])
        x["lo"], x["hi"] = x["bands"][str(quant.BAND)]
        x["quant"] = {"median": r["median"], "p_up": r["p_up"]}
        out[hz] = x
    return out


def record(stocks):
    """만기가 온 목표가의 성적 {직원 id: [{ticker, hz, target, actual, quant, closer}]}. 다음 목표가를 낼 때 본인이 본다."""
    out = {}
    for s in stocks:
        px = market.load(s["ticker"])
        idx = {d: k for k, d in enumerate(px["d"])} if px else {}
        for r in read(s["ticker"]):
            for v in r["views"] if r["target"] in idx else ():
                if v.get("target"):
                    a = px["c"][idx[r["target"]]]
                    out.setdefault(v["id"], {})[(r["ticker"], r["hz"], v["at"])] = {"ticker": r["ticker"], "hz": r["hz"], "said": v["at"], "target": v["target"], "actual": a, "quant": r["baseline"]["median"], "closer": abs(v["target"] - a) < abs(r["baseline"]["median"] - a)}
    return {i: list(x.values())[-6:] for i, x in out.items()}


def value_add(stocks):
    """만기가 온 회사 목표가와 같은 날 기준 예측의 평균 오차(%). {기간: (기준, 회사, 건수)}"""
    E = {}
    for s in stocks:
        px = market.load(s["ticker"])
        idx = {d: k for k, d in enumerate(px["d"])} if px else {}
        for r in read(s["ticker"]):
            if r["target"] in idx:
                a = px["c"][idx[r["target"]]]
                E.setdefault(r["hz"], []).append((abs(r["baseline"]["median"] - a) / a, abs(r["median"] - a) / a))
    return {hz: (round(sum(x for x, _ in e) / len(e) * 100, 2), round(sum(y for _, y in e) / len(e) * 100, 2), len(e)) for hz, e in E.items()}


def read(t):
    p = ROOT / f"{t}.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def settle(stocks):
    """만기가 온 의견을 정산한다: 맞은 의견은 평판 +2·파워 +1, 틀린 의견은 평판 -2·파워 -1. 한 의견은 한 번만."""
    st_p = DATA / "society" / "state.json"
    st = read_json(st_p)
    if not st:
        return []
    done_p = ROOT / "_settled.json"
    done = set(read_json(done_p) or [])
    A, B = st.setdefault("agents", {}), st.setdefault("bonus", {})
    log = []
    for stock in stocks:
        px = market.load(stock["ticker"])
        idx = {d: k for k, d in enumerate(px["d"])}
        for r in read(stock["ticker"]):
            if r["key"] in done or r["target"] not in idx:
                continue
            a = px["c"][idx[r["target"]]]
            for v in r["views"]:
                once = f"{v['id']}|{r['ticker']}|{r['hz']}|{v.get('at') or r['as_of']}"  # 같은 의견이 여러 날의 목표가에 들어가도 정산은 한 번
                if (v["tilt"] == 0 and not v.get("target")) or v["id"] not in A or once in done:
                    continue
                done.add(once)
                hit = abs(v["target"] - a) < abs(r["baseline"]["median"] - a) if v.get("target") else (v["tilt"] > 0) == (a > r["base"])
                A[v["id"]]["rep"] = round(min(100, max(0, A[v["id"]].get("rep", 50) + (2 if hit else -2))), 1)
                B[v["id"]] = B.get(v["id"], 0) + (1 if hit else -1)
                log.append({"id": v["id"], "ticker": stock["ticker"], "hz": r["hz"], "hit": hit, "key": r["key"]})
            done.add(r["key"])
    if log:
        write_json(st_p, st)
        write_json(done_p, sorted(done))
    return log


if __name__ == "__main__":
    # 자기 점검: 기간 사이를 잇는 폭
    assert along([(0, 0), (21, .1), (252, .3)], 21) == .1 and along([(0, 0), (252, .3)], 126) == .15 and along([(0, 0), (252, .3)], 756) == .3
    d = NormalDist().cdf((0.07 + 0.016) / 0.7) - NormalDist().cdf(0.07 / 0.7)
    assert d > 0  # 상향 의견은 상승 확률을 올린다
    print("ok")
