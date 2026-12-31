"""회사 판단(하우스 뷰): 퀀트 기준 예측 위에 직원 의견을 위원회 집계로 얹는다.

흐름
  1. 종목팀 직원(Claude 에이전트)이 agents brief 의 forecast_task 를 보고 담당 종목의 1개월·3개월·12개월 방향 의견을 낸다
     (tilt -2~+2, 이유 한 줄). 실제 자료만 근거로 쓴다.
  2. collect(): 그날 의견을 파워 × 비계량 요소(성격·관계)로 가중해 합친다. 파워 = 직급 기본값 + 포상 + 평판.
     성격: 외향·성실은 목소리 크기, 예민한 사람이 지쳐 있으면 확신을 낮춘다. 늘 낙관적인 사람의 상향은 조금 깎고, 신중한 사람의 상향은 조금 높게 친다(하향은 반대).
     관계: 친한 사이가 같은 방향이면 겹친 의견으로 보아 낮추고, 경쟁 상대가 같은 결론이거나 친한데도 다르게 말하면 높인다.
     성격·관계의 영향은 가중치 ±30% 안으로 묶는다. 사람마다 무엇이 얼마나 반영됐는지 원장에 함께 적는다(q, adj, why).
  3. 합친 점수 s(-2~+2)만큼 기대수익을 옮긴다: 연 ±2%p × s (최대 ±4%p). 구간 폭은 기준 예측 그대로.
  4. 원장 data/forecasts/house/<티커>.jsonl 에 추가 전용으로 기록한다. 기준 예측 줄은 그대로 두어 둘을 따로 채점한다.
  5. settle(): 만기가 온 회사 판단 줄마다 의견을 낸 사람의 방향 적중을 정산해 평판·파워를 올리고 내린다.
수치는 모두 이 스크립트가 계산한다(my-company.md §1 ④). 에이전트는 방향과 이유만 낸다.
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
    """그날 결정 파일의 의견을 종목·기간별로 모은다. {(ticker, hz): [{id, tilt, reason, w, q, adj, why}]}"""
    import agents
    day = day or now_kst().date()
    dec = agents.load(day) or {}
    S = {s["id"]: s for s in read_json(COMPANY / "roster.json")["staff"]}
    P = (read_json(REPO / "site" / "api" / "society" / "people.json") or {}).get("people", {})  # 평판·성격·포상 (사내 상태 내보내기)
    rel = (read_json(DATA / "society" / "state.json") or {}).get("rel", {})  # 어제까지 확정된 관계
    out = {}
    for i, d in (dec.get("people") or {}).items():
        for v in d.get("views", []):
            if i in S:
                out.setdefault((v["ticker"], v["hz"]), []).append({"id": i, "tilt": v["tilt"], "reason": v["reason"]})
    if out or now_kst().hour >= 12:  # 에이전트 의견이 먼저다. 에이전트가 돌지 않은 날은 정오부터 산출물만으로 낸다
        import work
        for v in work.views(day):  # 상사의 검사를 통과한 종목 산출물
            vs = out.setdefault((v["ticker"], "12m"), [])
            if v["id"] in S and v["id"] not in {x["id"] for x in vs}:
                vs.append({"id": v["id"], "tilt": v["tilt"], "reason": v["reason"]})
    for vs in out.values():
        factors(vs, S, {i: p.get("traits") for i, p in P.items()}, {i: p.get("stress", 0) for i, p in P.items()}, rel)
        for v in vs:
            p = P.get(v["id"], {})
            v["w"] = round(max(1, S[v["id"]]["power"] + p.get("bonus", 0)) * (0.5 + p.get("rep", 50) / 100) * v["q"], 2)
    return out


def issue(stock, views, now=None):
    """기준 예측 최신 줄에 의견을 얹어 회사 판단 줄을 원장에 추가한다. 같은 기준일·기간이면 다시 내지 않는다."""
    now = now or now_kst()
    t = stock["ticker"]
    p = ROOT / f"{t}.jsonl"
    have = {json.loads(l)["key"] for l in p.read_text(encoding="utf-8").splitlines() if l.strip()} if p.exists() else set()
    last = {}
    for r in quant.read_ledger(t):
        last[r["hz"]] = r
    import improve
    per = PER_TILT * improve.state()["tilt_scale"]  # 만기 성적에 따라 스스로 조정한 반영 폭
    rows = []
    for hz in HZ:
        b, vs = last.get(hz), views.get((t, hz))
        if not b or not vs:
            continue
        key = f"{b['key']}|house"
        if key in have:
            continue
        W = sum(v["w"] for v in vs)
        s = sum(v["w"] * v["adj"] for v in vs) / W
        h = quant.trading_days_between(stock["market"], dt.date.fromisoformat(b["as_of"]), dt.date.fromisoformat(b["target"]))
        shift = max(-2 * per, min(2 * per, s * per)) * h / 252  # 기간에 맞춘 로그수익 이동
        m0, sig = math.log(b["median"] / b["base"]), b["sigma"]
        # 기준 확률에는 과거 상승 빈도가 섞여 있어 다시 계산하지 않고, 이동이 만든 차이만 더한다
        d = (NormalDist().cdf((m0 + shift) / sig) - NormalDist().cdf(m0 / sig)) * 100 if sig > 0 else 0
        p_up = int(min(99, max(1, round(b["p_up"] + d))))
        f = math.exp(shift)
        rows.append({"key": key, "ticker": t, "hz": hz, "label": b["label"], "stage": b["stage"], "kind": "house",
                     "issued_at": now.isoformat(timespec="seconds"), "as_of": b["as_of"], "target": b["target"], "base": b["base"],
                     "median": round(b["median"] * f, 2), "lo": round(b["lo"] * f, 2), "hi": round(b["hi"] * f, 2), "band": b["band"], "p_up": p_up,
                     "sigma": sig, "score": round(s, 2), "baseline": {"median": b["median"], "p_up": b["p_up"]},
                     "views": [{k: v[k] for k in ("id", "tilt", "adj", "w", "q", "why", "reason")} for v in sorted(vs, key=lambda v: -v["w"])]})
    if rows:
        ROOT.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    return rows


def read(t):
    p = ROOT / f"{t}.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def settle(stocks):
    """만기가 온 회사 판단 줄을 정산한다: 방향이 맞은 의견은 평판 +2·파워 +1, 틀린 의견은 평판 -2·파워 -1. 한 줄은 한 번만."""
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
            up = px["c"][idx[r["target"]]] > r["base"]
            for v in r["views"]:
                if v["tilt"] == 0 or v["id"] not in A:
                    continue
                hit = (v["tilt"] > 0) == up
                A[v["id"]]["rep"] = round(min(100, max(0, A[v["id"]].get("rep", 50) + (2 if hit else -2))), 1)
                B[v["id"]] = B.get(v["id"], 0) + (1 if hit else -1)
                log.append({"id": v["id"], "ticker": stock["ticker"], "hz": r["hz"], "hit": hit, "key": r["key"]})
            done.add(r["key"])
    if log:
        write_json(st_p, st)
        write_json(done_p, sorted(done))
    return log


if __name__ == "__main__":
    # 자기 점검: 가중 평균과 이동 상한
    vs = [{"w": 3, "tilt": 2}, {"w": 1, "tilt": -2}]
    s = sum(v["w"] * v["tilt"] for v in vs) / sum(v["w"] for v in vs)
    assert s == 1.0 and max(-2 * PER_TILT, min(2 * PER_TILT, 5 * PER_TILT)) == 2 * PER_TILT
    d = NormalDist().cdf((0.07 + 0.016) / 0.7) - NormalDist().cdf(0.07 / 0.7)
    assert d > 0  # 상향 의견은 상승 확률을 올린다
    print("ok")
