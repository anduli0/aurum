"""회사 판단(하우스 뷰): 퀀트 기준 예측 위에 직원이 직접 낸 목표가를 얹어 회사의 목표가 하나를 정한다.

흐름
  1. 종목팀 직원(Claude 에이전트)이 agents brief 의 forecast_task 를 보고 담당 종목의 1개월·3개월·12개월 목표가를 한 가격으로 낸다
     (target, 이유 한 줄). 목표가를 내지 않은 의견은 방향(tilt -2~+2)만 쓴다. 실제 자료만 근거로 쓴다.
  2. collect(): 최근 30일 안에 낸 의견 가운데 사람마다 마지막 것을 파워 × 비계량 요소(성격·관계)로 가중해 합친다. 파워 = 직급 기본값 + 포상 + 평판.
     성격: 외향·성실은 목소리 크기, 예민한 사람이 지쳐 있으면 확신을 낮춘다. 늘 낙관적인 사람의 상향은 조금 깎고, 신중한 사람의 상향은 조금 높게 친다(하향은 반대).
     관계: 친한 사이가 같은 방향이면 겹친 의견으로 보아 낮추고, 경쟁 상대가 같은 결론이거나 친한데도 다르게 말하면 높인다.
     성격·관계의 영향은 가중치 ±30% 안으로 묶는다. 사람마다 무엇이 얼마나 반영됐는지 원장에 함께 적는다(q, adj, why).
  3. 회사 목표가 = 담당 애널리스트들이 낸 가격의 가중 평균(셈은 기준 예측 × exp(의견이 옮긴 폭의 가중 평균)). 산식은 견줄 기준이고, 평소 움직임의 2.5배보다 먼 값만 거른다.
     만기가 오면 애널리스트의 예측으로 산식도 검증한다(check): 누가 더 가까웠는지, 산식이 어느 쪽으로 치우쳤는지를 퀀트와 모델 검증팀이 받아 본다. 방향만 낸 의견은 한 단계에 연 2%p로 친다.
     만기 성적이 쌓이면 의견을 얼마나 믿을지(improve 의 tilt_scale)가 스스로 늘고 준다. 의견이 없는 기간은 앞뒤 기간의 폭을 이어 지그재그를 막는다.
  4. 원장 data/forecasts/house/<티커>.jsonl 에 추가 전용으로 기록한다. 기준 예측 줄은 그대로 두어 둘을 따로 채점한다.
     새 종가가 나올 때 한 번 정하고, 낮에 나온 의견은 다음 종가의 목표가에 들어간다 (리포트와 화면의 가격이 저마다 달라지지 않게).
     다만 결재선에서 작성자가 상사의 지적이 맞다고 보고 목표가를 고치면 발행 전인 그 리포트와 회사 목표가를 그 자리에서 함께 고친다(retarget, 오너 지시 2027-01-02).
  5. settle(): 만기가 온 의견마다 한 번 정산해 평판·파워를 올리고 내린다. 목표가는 기준 예측보다 실제 가격에 가까웠는지로, 방향 의견은 방향으로 본다.
수치는 모두 이 스크립트가 계산한다(my-company.md §1 ④). 에이전트는 목표가와 이유를 낸다.
"""
import datetime as dt
import json
import math
import re
from statistics import NormalDist

import market
import quant
from common import COMPANY, DATA, ROOT as REPO, now_kst, read_json, write_json

ROOT = DATA / "forecasts" / "house"
HZ = ("1m", "3m", "12m")
PER_TILT = 0.02  # tilt 1 = 기대수익 연 2%p
KEEP = 30        # 한 번 낸 의견이 살아 있는 날수
FAR = 2.5        # 산식의 기준 예측에서 이만큼(그 기간의 평소 움직임의 배수)보다 먼 값은 잘못 쓴 것으로 본다
DRIVERS = ("사업·기술", "수요·공급", "고객·시장 반응", "경영진", "실적·재무", "이미 들어간 기대", "위험")  # 목표가를 옮긴 까닭. 담당자가 저마다 몇 %p 로 보는지 나눠 적는다
CURVE = ("1w", "1m", "3m", "6m", "12m", "2y", "3y", "5y")


def factors(vs, S, traits, stress, rel):
    """비계량 요소. 같은 종목·기간의 의견 묶음 vs 에 q(가중 배수), adj(성향을 덜어 낸 의견), why(반영한 이유)를 붙인다."""
    for v in vs:
        i, t = v["id"], traits.get(v["id"]) or {}
        opt, why = (S[i].get("tendency") or {}).get("optimism", 0), []
        q = 1 + 0.2 * (t.get("E", .5) - .5) + 0.2 * (t.get("C", .5) - .5)
        if t.get("N", 0) * stress.get(i, 0) > .2:
            q *= 1 - 0.3 * t["N"] * stress[i]
            why.append("예민한 편인데 지친 날이라 덜 반영함")
        for o in vs:
            x = rel.get("|".join(sorted((i, o["id"])))) if o is not v else None
            if not x or not v["tilt"] or not o["tilt"]:
                continue
            same, name = v["tilt"] * o["tilt"] > 0, S[o["id"]]["title"]
            if same and x["riv"] >= 12:
                q *= 1.08
                why.append(f"경쟁 상대({name})와 같은 결론이라 더 반영함")
            elif same and x["aff"] >= 50:
                q *= 0.92
                why.append(f"친한 사이({name})와 같은 방향이라 덜 반영함")
            elif not same and x["aff"] >= 50:
                q *= 1.05
                why.append(f"친한 사이({name})인데도 다르게 말해 더 반영함")
        v["q"] = round(max(.7, min(1.3, q)), 3)
        v["adj"] = round(max(-2, min(2, v["tilt"] - 0.3 * opt)), 2) if v["tilt"] else 0
        if v["tilt"] and abs(opt) >= .3:
            more = (v["tilt"] > 0) != (opt > 0)
            why.append(f"평소 {'낙관적' if opt > 0 else '신중한 편'}이라 {'상향' if v['tilt'] > 0 else '하향'} 의견을 {'더' if more else '덜'} 반영함")
        v["why"] = why
    return vs


def graded():
    """만기가 온 목표가의 성적 [{id, ticker, hz, gain, in10, base10, driver}]. gain: 산식보다 얼마나 더 다가갔나(-1~1, 그 기간의 평소 움직임으로 나눈 값)"""
    p = ROOT / "_scores.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def check(rows):
    """애널리스트의 예측으로 산식을 검증한다 {기간: {n, closer: 애널리스트가 산식보다 가까웠던 비율 %, side: 산식에서 옮긴 쪽이 맞았던 비율 %, bias: 산식이 실제보다 낮았던 폭 %(음수면 높았다)}}"""
    G = {}
    for r in rows:
        if "lean" in r:
            G.setdefault(r["hz"], []).append(r)
    return {hz: {"n": len(v), "closer": round(sum(r["gain"] > 0 for r in v) / len(v) * 100), "side": round(sum(r["lean"] * r["real"] > 0 for r in v) / len(v) * 100), "bias": round(sum(r["real"] for r in v) / len(v) * 100, 1)} for hz, v in G.items()}


def skill(rows, key):
    """성적에서 배운 무게 {이름: 배수 0.5~1.8}. 건수가 적으면 1에 가깝다: 열 건이 쌓여야 절반쯤 믿는다.
    AURUM 만의 것: 같은 산식을 쓰는 누구나 할 수 있는 말이 아니라, 우리 사람들의 어떤 통찰이 실제로 맞았는지를 센다 (오너 지시 2027-01-02)"""
    G = {}
    for r in rows:
        if r.get(key):
            G.setdefault(r[key], []).append(.5 * r["gain"] + .25 * (r["in5"] - r["base5"]) + .25 * (r["in20"] - r["base20"]))  # 5% 범위와 20% 범위 안에 들게 했는가도 함께 본다. 산식과 같은 값을 적으면 0이다
    return {k: round(max(.5, min(1.8, 1 + 2 * sum(v) / len(v) * len(v) / (len(v) + 10))), 2) for k, v in G.items()}


def collect(day=None):
    """최근 KEEP일의 의견을 종목·기간별로 모은다. 사람마다 마지막으로 낸 것. {(ticker, hz): [{id, tilt, target, at, reason, w, q, adj, why}]}"""
    import agents
    import work
    day = day or now_kst().date()
    S = {s["id"]: s for s in read_json(COMPANY / "roster.json")["staff"]}
    P = (read_json(REPO / "site" / "api" / "society" / "people.json") or {}).get("people", {})  # 평판·성격·포상 (사내 상태 내보내기)
    rel = (read_json(DATA / "society" / "state.json") or {}).get("rel", {})  # 어제까지 확정된 관계
    got, fixed = {}, revised(day)
    for n in range(KEEP, -1, -1):
        d = day - dt.timedelta(days=n)
        for v in fixed.get(d.isoformat(), []):  # 결재선에서 상사의 지적을 받고 고친 목표가. 그 뒤에 본인이 다시 낸 것이 있으면 그것이 마지막이다
            if v["id"] in S:
                got[(v["ticker"], "12m", v["id"])] = {k: x for k, x in v.items() if k != "ticker"}
        for i, p in ((agents.load(d) or {}).get("people") or {}).items():
            for v in p.get("views") or []:
                if i in S:
                    got[(v["ticker"], v["hz"], i)] = {"id": i, "tilt": v["tilt"], **{k: v[k] for k in ("target", "width", "drivers", "call") if v.get(k)}, "at": d.isoformat(), "reason": v["reason"].replace("p_up", "상승 확률")}
        for v in work.views(d):  # 상사의 검사를 통과한 종목 산출물. 본인이 직접 낸 의견이 있으면 그것이 먼저다
            if v["id"] in S:
                got.setdefault((v["ticker"], "12m", v["id"]), {"id": v["id"], "tilt": v["tilt"], "at": d.isoformat(), "reason": v["reason"]})
    out = {}
    for (t, hz, _), v in got.items():
        out.setdefault((t, hz), []).append(v)
    R = graded()
    who, eye = skill(R, "id"), skill(R, "driver")
    for vs in out.values():
        factors(vs, S, {i: p.get("traits") for i, p in P.items()}, {i: p.get("stress", 0) for i, p in P.items()}, rel)
        for v in vs:
            p = P.get(v["id"], {})
            v["w"] = round(max(1, S[v["id"]]["power"] + p.get("bonus", 0)) * (0.5 + p.get("rep", 50) / 100) * v["q"], 2)
            top = max(v["drivers"], key=lambda k: abs(v["drivers"][k])) if v.get("drivers") else None
            k = who.get(v["id"], 1) * eye.get(top, 1)
            if abs(k - 1) >= .05:
                v["w"] = round(v["w"] * max(.4, min(2.2, k)), 2)
                v["why"] = [*v["why"], f"지난 목표가의 성적과 '{top}'을 본 판단의 성적에 따라 무게를 {k:.1f}배로 봄" if top in eye else f"지난 목표가의 성적에 따라 무게를 {k:.1f}배로 봄"]
    return out


def issue(stock, views, now=None, again=False):
    """기준 예측 최신 줄에 의견을 얹어 회사 목표가를 원장에 추가한다. 같은 기준일·기간이면 다시 내지 않는다.
    again: 결재선에서 작성자가 목표가를 고쳤을 때만. 앞줄은 그대로 두고 고친 줄(|r1, |r2…)을 덧붙인다."""
    import target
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
            far = FAR * b["sigma"]  # 애널리스트들의 판단이 회사 목표가를 정한다. 산식에서 터무니없이 먼 값만 거른다 (오너 지시 2027-01-02: 산식에만 근거하지 않는다)
            move[hz] = max(-far, min(far, sum(v["w"] * pull(v) for v in vs) / sum(v["w"] for v in vs)))
    if not move and wide == 1:
        return []
    line = [(0, 0.0)] + sorted((days[hz], x) for hz, x in move.items())
    rows = []
    for hz in CURVE:
        b, vs = last.get(hz), views.get((t, hz)) or []
        key = b and f"{b['key']}|house"
        if b and again:
            key += f"|r{sum(k.startswith(key + '|r') for k in have) + 1}"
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
                     "median": med, "call": target.vote(vs) or target.opinion((med / b["base"] - 1) * 100, days[hz], sig), "lo": B[str(quant.BAND)][0], "hi": B[str(quant.BAND)][1], "band": quant.BAND, "bands": B, "p_up": p_up,
                     "sigma": round(sig * wide, 5), **({"width": wide} if wide != 1 else {}), "shift": round(shift, 4), "baseline": {"median": b["median"], "p_up": b["p_up"]}, "prev_median": old.get(hz) or b.get("prev_median"),
                     "reason": (f"종목팀 의견 {len(vs)}건을 반영해" if vs else "앞뒤 기간의 의견을 이어") + (f" 기준 예측 {b['median']:,.2f}에서 {(math.exp(shift) - 1) * 100:+.1f}% 옮김" if abs(shift) >= .0005 else " 기준 예측과 같게 봄") + (f". 퀀트팀이 범위의 폭을 {wide}배로 봄" if wide != 1 else ""),
                     **({"drivers": x} if vs and (x := bridge(vs, shift)) else {}),
                     "views": [{k: v[k] for k in ("id", "tilt", "target", "call", "drivers", "doc", "at", "adj", "w", "q", "why", "reason") if k in v} for v in sorted(vs, key=lambda v: -v["w"])]})
    if rows:
        ROOT.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    return rows


def revise(f, target, reason, at):
    """종목 노트의 결재선에서 작성자가 상사의 지적을 듣고 고친 목표가를 적는다. 받을 수 없는 값이면 False."""
    b = latest(f["tickers"][0]).get("12m")
    if not b or not b["base"] / 4 <= target <= b["base"] * 4:
        return False
    g = target / b["quant"]["median"] - 1
    ROOT.mkdir(parents=True, exist_ok=True)
    with (ROOT / "_revised.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"id": f["author"], "ticker": f["tickers"][0], "target": round(target, 2), "tilt": 0 if abs(g) < .01 else (1 if g > 0 else -1) * (2 if abs(g) > .1 else 1), "at": at[:10], "reason": reason, "doc": f["id"]}, ensure_ascii=False) + "\n")
    return True


def retarget(f, target, reason, at):
    """목표가를 고치고 회사 목표가를 바로 다시 낸다. (고치기 전, 고친 뒤)의 기간별 예측을 돌려준다. 받을 수 없으면 None."""
    t, now = f["tickers"][0], dt.datetime.fromisoformat(at)
    old = latest(t)
    stock = next((s for s in read_json(COMPANY / "universe.json")["stocks"] if s["ticker"] == t), None)
    if not stock or not revise(f, target, reason, at) or not issue(stock, collect(now.date()), now, again=True):
        return None
    return old, latest(t)


def swap(text, old, new, cur):
    """글 속의 옛 목표가를 고친 값으로. 가격은 모두, 등락률과 확률은 그 가격이나 기간을 말하는 줄과 문장에서만 바꾼다."""
    from reports import HZN, P, money
    U = lambda L, hz: (L[hz]["median"] / L[hz]["base"] - 1) * 100
    M = {}
    for hz in new:
        if hz in old and hz not in ("open", "close"):
            for a, b in [(old[hz]["median"], new[hz]["median"])] + [(x, y) for k in new[hz]["bands"] for x, y in zip(old[hz]["bands"][k], new[hz]["bands"][k])]:
                M.setdefault(money(a, cur), money(b, cur))
    keep = {money(r["quant"]["median"], cur) for r in new.values()}  # 산식의 기준 예측은 그대로다
    M = {a: b for a, b in M.items() if a != b and a not in keep}
    if not M:
        return text
    rx = re.compile("|".join(re.escape(a) + r"(?!,?\d)" for a in sorted(M, key=len, reverse=True)))
    out = []
    for ln in text.split("\n"):
        hz = next((h for h in new if h in old and ln.startswith(f"| {HZN.get(h)} |")), None)  # 기간별 표의 한 줄
        for bit in ([ln] if ln.startswith("|") else re.split(r"(?<=다\.)(\s+)", ln)):
            k = hz or ("12m" if money(old["12m"]["median"], cur) in bit or re.search(r"12개월|1년 뒤|그때", bit) and "확률" in bit else None)
            if k:
                bit = bit.replace(P(U(old, k)), P(U(new, k)))
                bit = re.sub(rf"(지금 가격보다 |지금보다 ){abs(U(old, k)):.1f}% (높다|낮다)", lambda m: f"{m[1]}{abs(U(new, k)):.1f}% {'높다' if U(new, k) >= 0 else '낮다'}", bit)
                if "확률" in bit or ln.startswith("|"):
                    bit = re.sub(rf"(?<![\d.]){old[k]['p_up']}%", f"{new[k]['p_up']}%", bit)
            out.append(rx.sub(lambda m: M[m[0]], bit))
        out.append("\n")
    return "".join(out[:-1])


def rows(t):
    """기준 예측 키마다 마지막으로 낸 회사 목표가 (고친 줄이 있으면 고친 것)."""
    return {r["key"].split("|house")[0]: r for r in read(t)}


def revised(day):
    p, since, out = ROOT / "_revised.jsonl", (day - dt.timedelta(days=KEEP)).isoformat(), {}
    for l in p.read_text(encoding="utf-8").splitlines() if p.exists() else []:
        v = json.loads(l)
        if since <= v["at"] <= day.isoformat():
            out.setdefault(v["at"], []).append(v)
    return out


def bridge(vs, shift):
    """기준 예측에서 회사 목표가까지의 계단 {까닭: %p}. 담당자들이 나눠 적은 것을 가중 평균하고, 합이 실제로 옮긴 폭과 같게 맞춘다."""
    W, tot = sum(v["w"] for v in vs), (math.exp(shift) - 1) * 100
    D = {k: sum(v["w"] * (v.get("drivers") or {}).get(k, 0) for v in vs) / W for k in DRIVERS}
    s = sum(D.values())
    if not any(D.values()):
        return {}
    if s * tot > 0 and .2 <= tot / s <= 5:  # 한도와 반영 배수로 줄거나 는 만큼 고르게 나눈다
        D = {k: x * tot / s for k, x in D.items()}
    D = {k: round(x, 1) for k, x in D.items() if abs(x) >= .05}
    rest = round(tot - sum(D.values()), 1)
    return {**D, **({"그 밖": rest} if abs(rest) >= .1 else {})}


def along(line, h):
    """의견이 옮긴 폭을 기간 사이로 잇는다. 마지막 의견보다 긴 기간은 그 폭을 그대로 둔다."""
    for (h0, x0), (h1, x1) in zip(line, line[1:]):
        if h <= h1:
            return x0 + (x1 - x0) * (h - h0) / (h1 - h0)
    return line[-1][1]


def latest(t):
    """기간별 회사의 예측: 목표가(median)와 범위. 의견을 얹은 회사 판단이 있으면 그 값이고, 없으면 기준 예측이다. 기준 예측은 quant 에 남는다."""
    own, out = rows(t), {}
    for r in quant.read_ledger(t):
        out[r["hz"]] = r
    for hz, r in out.items():
        h = own.get(r["key"])
        x = {**r, **{k: h[k] for k in ("median", "p_up", "sigma", "reason", "prev_median", "drivers", "views") if k in h}} if h else {**r}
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


def interim(stocks, days, upto):
    """만기를 기다리지 않는 중간 점검: 목표가를 낸 지 days 일 뒤의 종가가, 그때까지 와 있어야 할 자리에 산식보다 가까웠나 [{id, ticker, hz, on, closer, side}].
    짧은 기간의 운이 크게 섞이므로 배우는 데만 쓴다. 평판과 반영 비중은 만기의 성적으로만 바꾼다."""
    out, seen, D = [], set(), dt.date.fromisoformat
    for s in stocks:
        px = market.load(s["ticker"])
        for r in read(s["ticker"]) if px else ():
            a, z = D(r["as_of"]), D(r["target"])
            k = next((k for k, d in enumerate(px["d"]) if (a + dt.timedelta(days=days)).isoformat() <= d <= upto.isoformat() and d < r["target"]), None)
            if k is None:
                continue
            part, c, q = (D(px["d"][k]) - a).days / (z - a).days, px["c"][k], r["baseline"]["median"]
            on = lambda p: r["base"] * (p / r["base"]) ** part  # 그날까지 와 있어야 할 자리
            for v in r["views"]:
                once = (v["id"], r["ticker"], r["hz"], v.get("at"))
                if v.get("target") and once not in seen and abs(v["target"] / q - 1) >= .01:
                    seen.add(once)
                    out.append({"id": v["id"], "ticker": r["ticker"], "hz": r["hz"], "on": px["d"][k], "closer": abs(on(v["target"]) - c) < abs(on(q) - c), "side": (v["target"] > q) == (c > on(q))})
    return out


def value_add(stocks):
    """만기가 온 회사 목표가와 같은 날 기준 예측. {기간: (기준의 평균 오차 %, 회사의 평균 오차 %, 건수, 기준이 10% 범위 안에 든 비율, 회사가 든 비율)}"""
    E = {}
    for s in stocks:
        px = market.load(s["ticker"])
        idx = {d: k for k, d in enumerate(px["d"])} if px else {}
        for r in rows(s["ticker"]).values():
            if r["target"] in idx:
                a = px["c"][idx[r["target"]]]
                E.setdefault(r["hz"], []).append((abs(r["baseline"]["median"] - a) / a, abs(r["median"] - a) / a, abs(a / r["baseline"]["median"] - 1) <= .05, abs(a / r["median"] - 1) <= .05))
    return {hz: (round(sum(x[0] for x in e) / len(e) * 100, 2), round(sum(x[1] for x in e) / len(e) * 100, 2), len(e), round(sum(x[2] for x in e) / len(e) * 100), round(sum(x[3] for x in e) / len(e) * 100)) for hz, e in E.items()}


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
    log, seen = [], []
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
                if v.get("target"):
                    b0, s0 = r["baseline"]["median"], max(r.get("sigma") or .05, .02) * a
                    seen.append({"id": v["id"], "ticker": stock["ticker"], "hz": r["hz"], "at": v.get("at"), "due": r["target"], "lean": round(math.log(v["target"] / b0), 4), "real": round(math.log(a / b0), 4), "gain": round(max(-1, min(1, (abs(b0 - a) - abs(v["target"] - a)) / s0)), 3),
                                 "in5": int(abs(a / v["target"] - 1) <= .025), "base5": int(abs(a / b0 - 1) <= .025), "in20": int(abs(a / v["target"] - 1) <= .1), "base20": int(abs(a / b0 - 1) <= .1), **({"driver": max(v["drivers"], key=lambda k: abs(v["drivers"][k]))} if v.get("drivers") else {})})
                big = abs(math.log(a / r["base"])) >= (r.get("sigma") or 9)  # 평소보다 크게 움직였는가
                idle = v.get("call") == "중립" or not v.get("call") and v.get("target") and abs(v["target"] / r["baseline"]["median"] - 1) < .01
                if idle:  # 아무 예측도 하지 않은 것은 맞힌 것이 아니다. 크게 움직인 종목 앞에서 몸을 사렸으면 잃는다 (오너 지시 2027-01-02)
                    gain = -1 if big else 0
                elif v.get("call"):
                    gain = 1 if (a > r["base"] * 1.005) == v["call"].endswith("매수") and abs(a / r["base"] - 1) > .005 else -1
                    gain = gain * 2 if hit == (gain > 0) else gain  # 방향과 가격이 함께 맞으면 두 배
                    gain += (1 if gain > 0 else -1) if v["call"].startswith("적극") else 0  # 적극은 맞으면 더 얻고 틀리면 더 잃는다
                else:
                    gain = 1 if hit else -1
                A[v["id"]]["rep"] = round(min(100, max(0, A[v["id"]].get("rep", 50) + 2 * gain)), 1)
                B[v["id"]] = B.get(v["id"], 0) + gain
                log.append({"id": v["id"], "ticker": stock["ticker"], "hz": r["hz"], "hit": hit, "key": r["key"]})
            done.add(r["key"])
    if seen:
        with (ROOT / "_scores.jsonl").open("a", encoding="utf-8", newline="\n") as fh:  # 추가 전용
            fh.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in seen)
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
