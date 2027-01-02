"""스스로 고치기 (2026-12-31 오너 지시: 예측과 운영은 자체 데이터로 계속 개선하고 자동으로 굴린다).

예측
  1. diagnose.py 가 매일 어떤 조건에서 틀리는지 재고, 앞쪽 절반에서 찾은 보정이 뒤쪽 절반에서도 오차를 줄이는지 본다.
  2. 사흘 연속 통과하고 이득이 1% 이상, 유효 표본 60 이상인 후보만 절반 크기로 채택한다. 그 뒤 나오는 예측부터 적용하고, 지난 예측은 고치지 않는다.
  3. 채택한 보정도 매일 다시 검사해, 사흘 연속 통과하지 못하면 되돌린다.
회사 판단
  4. 만기가 온 의견이 30건을 넘으면 적중률에 맞춰 의견이 수치를 옮기는 폭을 0.25~1.5배로 조정한다.
산식 (2027-01-02 오너 지시: 확률은 계산한 그대로 쓰고, 범위의 폭은 두고, 정확도를 높일 방법을 스스로 찾는다)
  5. trials.py 의 후보를 매일 지난 시세로 겨루게 한다. 지난 이력을 네 시기로 나눠, 네 시기 모두에서 지금 산식보다 나빠지지 않고 평균 이득이 있는 것만 통과다.
  6. 사흘 연속 통과하면 그 기간의 다음 예측부터 쓰고, 사흘 연속 통과하지 못하면 되돌린다. 지난 예측은 고치지 않는다.
한도: 보정은 한 조건에 0.25 시그마, 동시에 4개까지. 채점 방식과 통과 기준은 스스로 바꾸지 않는다.
기록: data/improve/state.json, data/improve/log.jsonl(추가 전용)"""
import json
import math
from statistics import NormalDist

from common import API, COMPANY, DATA, now_kst, read_json, write_json

ROOT = DATA / "improve"
NEED, MIN_GAIN, MIN_N, SHRINK, CAP, MAX_ON = 3, 1.0, 60, .5, .25, 4
PROB, PRICE, PARTS = .5, .3, 4  # 산식 후보: 확률의 오차를 평균 0.5% 이상, 가운데 값을 바꾸는 후보는 가격의 오차도 0.3% 이상 줄여야 한다. 시기는 넷
HZ = {"1w": 5, "1m": 21, "3m": 63, "6m": 126, "12m": 252}


def state():
    return read_json(ROOT / "state.json") or {"streak": {}, "miss": {}, "active": {}, "tilt_scale": 1.0, "day": None}


def step(st, cands, settled, day):
    """하루치 판단. (새 상태, 바꾼 기록)"""
    log, now = [], {f"{c['hz']}|{c['feature']}|{c['bucket']}": c for c in cands if c["oos_gain_pct"] >= MIN_GAIN and c["n_eff"] >= MIN_N}
    st = {**st, "day": day, "streak": {k: st["streak"].get(k, 0) + 1 for k in now}, "miss": dict(st["miss"]), "active": dict(st["active"])}
    for k, c in sorted(now.items(), key=lambda x: -x[1]["oos_gain_pct"]):
        st["miss"].pop(k, None)
        if k not in st["active"] and st["streak"][k] >= NEED and len(st["active"]) < MAX_ON:
            z = round(max(-CAP, min(CAP, c["shift_sigma"] * SHRINK)), 3)
            st["active"][k] = {"shift": z, "since": day, "gain": c["oos_gain_pct"]}
            log.append({"day": day, "what": "보정 채택", "key": k, "text": f"{c['hz']} 기간, {c['feature']} {c['bucket']} 조건에서 중앙값을 {z:+.2f} 시그마 옮긴다. 표본 밖 오차가 {c['oos_gain_pct']}% 줄었고 {NEED}일 연속 통과했다."})
    for k in list(st["active"]):
        if k not in now:
            st["miss"][k] = st["miss"].get(k, 0) + 1
            if st["miss"][k] >= NEED:
                del st["active"][k], st["miss"][k]
                log.append({"day": day, "what": "보정 철회", "key": k, "text": f"{k.replace('|', ' ')} 보정이 {NEED}일 연속 검사를 통과하지 못해 되돌렸다."})
    if len(settled) >= 30:
        hit = sum(settled) / len(settled)
        new = round(max(.25, min(1.5, 1 + (hit - .5) * 4)), 2)
        if abs(new - st["tilt_scale"]) >= .1:
            log.append({"day": day, "what": "의견 반영 폭 조정", "key": "tilt_scale", "text": f"만기가 온 의견 {len(settled)}건의 적중률이 {hit * 100:.0f}%라 의견이 수치를 옮기는 폭을 {st['tilt_scale']}배에서 {new}배로 바꾼다."})
            st["tilt_scale"] = new
    return st, log


def off(sig, mean, y):
    """(확률의 오차: 목표가의 폭 5·10·20·30% 범위 안에서 끝날 확률과 실제의 차이 제곱, 가격의 오차)"""
    N, gap = NormalDist().cdf, abs(math.exp(y - mean) - 1)
    return sum((N(math.log(1 + k) / sig) - N(math.log(1 - k) / sig) - (gap <= k)) ** 2 * w for k, w in ((.025, 2), (.05, 2), (.10, 2), (.15, 1))), abs(math.exp(mean - y) - 1)


def honest(f, px, s, h):
    """후보가 기준일 뒤의 값을 몰래 쓰지 않는가: 뒤를 잘라 낸 시세로 다시 계산해도 같아야 한다"""
    import quant
    n = len(s.d)
    return all(f(s, i, h, .1, .01) == f(quant.Series({k: v[:i + 1] for k, v in px.items() if isinstance(v, list)}), i, h, .1, .01) for i in (n // 2, n * 3 // 4))


def contest(prices, cands=None):
    """후보마다 기간마다 네 시기의 이득(%)을 잰다. prices: {티커: 시세}. 지금 산식은 아무것도 채택하지 않은 원래 산식이다."""
    import quant
    import trials
    cands, out = cands or trials.CANDS, []
    S = {t: quant.Series(px) for t, px in prices.items() if len(px["d"]) > 520}
    if not S:
        return []
    t0 = max(S, key=lambda t: len(S[t].d))
    fair = {k: honest(f, prices[t0], S[t0], 21) for k, (_, f) in cands.items()}
    for hz, h in HZ.items():
        rows = []
        for t, s in S.items():
            for i in range(260, len(s.d) - h, max(1, h // 5)):
                b = quant.baseline_at(s, i, hz, h, None)
                if b:
                    rows.append((s.d[i], s, i, b["sigma"], quant.DRIFT * h, math.log(s.a[i + h] / s.a[i])))
        rows.sort(key=lambda r: r[0])
        days = sorted({r[0] for r in rows})
        cut = [days[len(days) * k // PARTS] for k in range(1, PARTS)] if len(days) >= PARTS else []
        part = [sum(r[0] >= c for c in cut) for r in rows]
        base = [off(r[3], r[4], r[5]) for r in rows]
        for name, (what, f) in cands.items():
            A, B, moved = [[0, 0] for _ in range(PARTS)], [[0, 0] for _ in range(PARTS)], False
            for r, p, b in zip(rows, part, base):
                sig, mean = f(r[1], r[2], h, r[3], r[4])
                moved = moved or mean != r[4]
                x = off(max(sig, 1e-6), mean, r[5])
                for j in (0, 1):
                    A[p][j] += x[j]
                    B[p][j] += b[j]
            prob, price = ([round((1 - a[j] / b[j]) * 100, 2) if b[j] else 0 for a, b in zip(A, B)] for j in (0, 1))
            ok = fair[name] and len(rows) >= 200 and min(prob) >= 0 and sum(prob) / PARTS >= PROB and (not moved or min(price) >= 0 and sum(price) / PARTS >= PRICE)
            out.append({"hz": hz, "name": name, "what": what, "prob": prob, "price": price if moved else None, "n": len(rows), "ok": bool(ok), "fair": fair[name]})
    return out


def adopt(st, results, day):
    """하루치 산식 판단. 기간마다 가장 나은 통과 후보 하나. (새 상태, 바꾼 기록)"""
    log, won = [], {}
    gain = lambda r: round(sum(r["prob"]) / PARTS + sum(r["price"] or [0]) / PARTS, 2)
    for r in results:
        if r["ok"] and (r["hz"] not in won or gain(r) > gain(won[r["hz"]])):
            won[r["hz"]] = r
    ok, old = {(r["hz"], r["name"]): r for r in results if r["ok"]}, st.get("rule_streak", {})
    st = {**st, "rules": dict(st.get("rules", {})), "rule_miss": dict(st.get("rule_miss", {})), "rule_streak": {f"{h}|{r['name']}": old.get(f"{h}|{r['name']}", 0) + 1 for h, r in won.items()}}
    for hz, r in won.items():
        cur = st["rules"].get(hz)
        if st["rule_streak"][f"{hz}|{r['name']}"] >= NEED and (not cur or cur["name"] != r["name"] and gain(r) >= cur["gain"] + .5):
            st["rules"][hz] = {"name": r["name"], "since": day, "gain": gain(r)}
            log.append({"day": day, "what": "산식 채택", "key": hz, "text": f"{hz} 기간에 새 방법을 쓴다: {r['name']}. {r['what']}. 네 시기 모두에서 확률의 오차가 줄었고 평균 {sum(r['prob']) / PARTS:.1f}% 줄었다."})
    for hz, v in list(st["rules"].items()):
        st["rule_miss"][hz] = 0 if (hz, v["name"]) in ok else st["rule_miss"].get(hz, 0) + 1
        if st["rule_miss"][hz] >= NEED:
            del st["rules"][hz], st["rule_miss"][hz]
            log.append({"day": day, "what": "산식 철회", "key": hz, "text": f"{hz} 기간에 쓰던 방법({v['name']})이 {NEED}일 연속 검증을 통과하지 못해 원래 산식으로 되돌렸다."})
    return st, log


def run(settled=()):
    """하루에 한 번. 새로 정산된 의견(settled: 적중 여부)은 매번 모아 둔다."""
    day, st = now_kst().date().isoformat(), state()
    hits = st.pop("hits", []) + [bool(x) for x in settled]
    log = []
    if st.get("rule_day") != day:
        import market
        res = contest({x["ticker"]: market.load(x["ticker"]) for x in read_json(COMPANY / "universe.json")["stocks"]})
        if res:
            st, more = adopt(st, res, day)
            st["rule_day"] = day
            write_json(ROOT / "trials.json", {"day": day, "rows": res})
            log += more
    if st["day"] != day:
        st, more = step(st, (read_json(DATA / "diagnostics" / "latest.json") or {}).get("candidates", []), hits, day)
        log += more
    st["hits"] = hits[-400:]
    write_json(ROOT / "state.json", st)
    if log:
        with (ROOT / "log.jsonl").open("a", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in log)
    p = ROOT / "log.jsonl"
    rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []
    write_json(API / "improve.json", {"day": day, "active": [{"key": k, **v} for k, v in st["active"].items()], "watch": [{"key": k, "days": n, "need": NEED} for k, n in st["streak"].items() if k not in st["active"]],
                                      "rules": st.get("rules", {}), "rule_streak": st.get("rule_streak", {}), "trials": (read_json(ROOT / "trials.json") or {}).get("rows", []), "need": NEED,
                                      "tilt_scale": st["tilt_scale"], "settled": len(hits), "log": rows[-30:][::-1]})
    return len(log)


def shift(hz, now):
    """지금 조건(now: {이름: 구간})에 걸리는 채택된 보정의 합. (시그마, 적용한 것)"""
    on = [(k, v) for k, v in state()["active"].items() if k.split("|")[0] == hz and now.get(k.split("|")[1]) == k.split("|")[2]]
    return max(-CAP, min(CAP, sum(v["shift"] for _, v in on))), [k for k, _ in on]
