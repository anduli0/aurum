"""예측 오차 진단. 기준 예측이 어떤 조건에서 틀리는지 찾고, 고칠 후보를 표본 밖에서 검증한다.

- 조건: RSI(14), 20거래일 모멘텀, 변동성 국면(최근/평소), 200일 평균과의 거리, 유가·거시(WTI, VIX, 미 10년물 금리, 달러 지수).
- 오차는 표준화 잔차 z = ln(실제/중앙값) / 시그마로 잰다. 산식이 맞다면 어느 조건에서든 평균 0, 발행 범위(30%)에 든 비율 30%다.
- 후보: 앞쪽 절반 표본에서 잰 치우침으로 뒤쪽 절반의 중앙값을 옮겼을 때 오차(핀볼 손실)가 줄면 '개선 후보'다.
- 후보의 채택과 철회는 improve.py 가 정해진 한도 안에서 자동으로 한다(2026-12-31 오너 지시). 산식 자체와 채점 방식은 바꾸지 않는다.
"""
import bisect
import math

import market
import quant
from common import DATA, read_json, write_json

HZ = [("1w", 5), ("1m", 21)]
DAYS = 750
FEATURES = ["RSI(14)", "20일 모멘텀", "변동성 국면", "200일선 거리"]

# 유가·거시 조건 (2026-12-31 오너 지시). (이름, 수집 키, 재는 법, 경계와 이름표, 마지막 이름표)
MACRO = [("유가(WTI) 20일 변화", "WTI", "chg", [(-.08, "-8% 미만"), (0, "-8~0%"), (.08, "0~8%")], "8% 이상"),
         ("VIX 수준", "VIX", "lvl", [(15, "15 미만"), (20, "15~20"), (30, "20~30")], "30 이상"),
         ("미 10년물 금리 20일 변화", "US10Y", "diff", [(-.2, "-0.2%p 미만"), (0, "-0.2~0%p"), (.2, "0~0.2%p")], "0.2%p 이상"),
         ("달러 지수 20일 변화", "DXY", "chg", [(-.02, "-2% 미만"), (0, "-2~0%"), (.02, "0~2%")], "2% 이상")]
_macro = {}


def macro_buckets(day):
    """종목 봉 날짜의 전날까지 나온 유가·거시 값으로만 나눈다. 같은 날 값은 그 종목 장이 끝난 뒤에 정해질 수 있어 쓰지 않는다."""
    out = {}
    for name, key, how, cuts, last in MACRO:
        if key not in _macro:
            m = read_json(DATA / "raw" / "macro" / f"{key}.json", {"d": [], "c": []})
            _macro[key] = (m["d"], m["c"])
        d, c = _macro[key]
        j = bisect.bisect_left(d, day) - 1
        if j < 20 or not c[j] or not c[j - 20]:
            out[name] = None  # 자료가 없으면 메우지 않는다
            continue
        v = c[j] if how == "lvl" else c[j] - c[j - 20] if how == "diff" else c[j] / c[j - 20] - 1
        out[name] = next((lab for cut, lab in cuts if v < cut), last)
    return out


def rsi(c, i, n=14):
    if i < n:
        return None
    g = l = 0.0
    for k in range(i - n + 1, i + 1):
        d = c[k] - c[k - 1]
        g, l = g + max(d, 0), l + max(-d, 0)
    return 100.0 if l == 0 else 100 - 100 / (1 + g / l)


def buckets(c, s, i):
    r = rsi(c, i)
    m20 = c[i] / c[i - 20] - 1 if i >= 20 else None
    ma = sum(c[max(0, i - 199):i + 1]) / len(c[max(0, i - 199):i + 1])
    lg = s.window_sd(i, quant.LONG_N) or 0
    vr = math.sqrt(s.ewma[i]) / lg if lg else None
    return {
        "RSI(14)": None if r is None else "30 미만 (과매도)" if r < 30 else "30~50" if r < 50 else "50~70" if r < 70 else "70 이상 (과매수)",
        "20일 모멘텀": None if m20 is None else "-8% 미만" if m20 < -.08 else "-8~0%" if m20 < 0 else "0~8%" if m20 < .08 else "8% 이상",
        "변동성 국면": None if vr is None else "평소의 0.8배 미만" if vr < .8 else "0.8~1.2배" if vr < 1.2 else "1.2배 이상",
        "200일선 거리": "10% 이상 아래" if c[i] < ma * .9 else "아래 10% 이내" if c[i] < ma else "위 10% 이내" if c[i] < ma * 1.1 else "10% 이상 위",
    }


def rows_for(stock):
    px = market.load(stock["ticker"])
    if not px:
        return []
    s = quant.Series(px)
    c, n, out = s.c, len(s.d), []
    for i in range(max(260, n - 1 - DAYS), n - 1):
        b = {**buckets(c, s, i), **macro_buckets(s.d[i])}
        for hz, h in HZ:
            if i + h >= n:
                continue
            f = quant.baseline_at(s, i, hz, h)
            if not f or not f.get("sigma"):
                continue
            a = c[i + h]
            out.append({"hz": hz, "t": stock["ticker"], "i": i, "z": math.log(a / f["median"]) / f["sigma"], "sig": f["sigma"],
                        "med": f["median"], "a": a, "lo": f["lo"], "hi": f["hi"], "b": b})
    return out


def pin(a, lo, med, hi):
    q = lambda tau, p: max(tau * (a - p), (tau - 1) * (a - p)) / a
    e = (100 - quant.BAND) / 200
    return (q(e, lo) + q(.5, med) + q(1 - e, hi)) / 3


def stats(rs, h):
    n = len(rs)
    if n < 2:
        return None
    m = sum(r["z"] for r in rs) / n
    sd = math.sqrt(sum((r["z"] - m) ** 2 for r in rs) / (n - 1)) or 1
    n_eff = n / h  # 기간이 겹치는 표본을 감안
    return {"n": n, "n_eff": round(n_eff, 1), "bias": round(m, 3), "t": round(m / (sd / math.sqrt(max(1, n_eff))), 2),
            "cover": round(sum(abs(r["z"]) < quant.ZB for r in rs) / n * 100, 1), "hit": round(sum((r["a"] > r["med"]) == (r["z"] > 0) for r in rs) / n * 100, 1)}


def run(stocks):
    allr = [r for s in stocks for r in rows_for(s)]
    out = {"method": f"표준화 잔차 z = ln(실제/중앙값)/시그마. 산식이 맞으면 평균 0, {quant.BAND}% 확률 구간에 든 비율 {quant.BAND}%.", "days": DAYS, "groups": [], "candidates": []}
    for hz, h in HZ:
        R = [r for r in allr if r["hz"] == hz]
        cut = sorted(r["i"] for r in R)[len(R) // 2] if R else 0
        for feat in FEATURES + [m[0] for m in MACRO]:
            vals = sorted({r["b"][feat] for r in R if r["b"][feat]})
            for v in vals:
                g = [r for r in R if r["b"][feat] == v]
                st = stats(g, h)
                if not st:
                    continue
                a, b = [r for r in g if r["i"] < cut], [r for r in g if r["i"] >= cut]
                sa, sb = stats(a, h), stats(b, h)
                row = {"hz": hz, "feature": feat, "bucket": v, **st, "first": sa and sa["bias"], "second": sb and sb["bias"]}
                # 앞쪽 절반의 치우침으로 뒤쪽 절반을 고쳐 보고, 핀볼 손실이 줄었는지 본다
                if sa and sb and sa["n_eff"] >= 15 and sb["n_eff"] >= 15 and abs(sa["t"]) >= 2:
                    k = sa["bias"]
                    before = sum(pin(r["a"], r["lo"], r["med"], r["hi"]) for r in b) / len(b)
                    after = sum(pin(r["a"], r["lo"] * math.exp(k * r["sig"]), r["med"] * math.exp(k * r["sig"]), r["hi"] * math.exp(k * r["sig"])) for r in b) / len(b)
                    row["oos"] = round((1 - after / before) * 100, 2)
                    if after < before and (sb["bias"] > 0) == (k > 0):
                        out["candidates"].append({"hz": hz, "feature": feat, "bucket": v, "shift_sigma": round(k, 3), "oos_gain_pct": row["oos"],
                                                  "n_eff": st["n_eff"], "status": "검증 중"})
                out["groups"].append(row)
    out["candidates"].sort(key=lambda x: -x["oos_gain_pct"])
    write_json(DATA / "diagnostics" / "latest.json", out)
    return out


def narrative(d):
    """성적표 화면에 실을 해설 몇 문장."""
    rs = [g for g in d["groups"] if g["feature"] == "RSI(14)" and g["hz"] == "1m"]
    lines = []
    hot = next((g for g in rs if g["bucket"].startswith("70")), None)
    cold = next((g for g in rs if g["bucket"].startswith("30 미만")), None)
    if hot:
        lines.append(f"RSI가 70 이상이던 날의 1개월 예측은 실제보다 평균 {abs(hot['bias']):.2f} 시그마 {'높았다' if hot['bias'] < 0 else '낮았다'}(유효 표본 {hot['n_eff']:.0f}, t={hot['t']}). "
                     + ("즉 과매수 뒤에는 산식이 기대한 만큼 오르지 않는 경향이 있었다는 뜻이다." if hot["bias"] < 0 else "즉 과매수 뒤에도 흐름이 이어지는 경향이 있었다는 뜻이다."))
    if cold:
        lines.append(f"RSI가 30 미만이던 날은 평균 {cold['bias']:+.2f} 시그마였고, {quant.BAND}% 확률로 잡은 구간에 든 비율은 {cold['cover']}%였다.")
    if d["candidates"]:
        c = d["candidates"][0]
        lines.append(f"표본 밖 검증을 통과한 개선 후보는 {len(d['candidates'])}개다. 가장 효과가 큰 것은 {c['hz']} 기간의 '{c['feature']} {c['bucket']}' 조건에서 중앙값을 {c['shift_sigma']:+.2f} 시그마 옮기는 것으로, 뒤쪽 절반 표본의 오차가 {c['oos_gain_pct']:.1f}% 줄었다. 방법 계약 변경이므로 오너 승인 전에는 원장에 반영하지 않는다.")
    else:
        lines.append("표본 밖 검증을 통과한 개선 후보는 아직 없다. 즉 지금 조건들로는 산식을 고쳐도 나아진다는 증거가 없다.")
    return lines
