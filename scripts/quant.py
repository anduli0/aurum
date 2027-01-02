"""Quant: 퀀트 기준 예측, 예측 원장(추가 전용), 채점, 소급 백테스트. 전부 스크립트, AI 없음.

산식은 methodology/forecast.md 에 적는다. 후보(trials.py)가 지난 시세의 검증을 통과하면 improve.py 가 기간별로 바꾸고 기록한다 (2027-01-02 오너 지시).
"""
import datetime as dt
import json
import math
from statistics import NormalDist

from common import (API, COMPANY, DATA, HORIZONS, NY, PARIS, add_trading_days, now_kst, read_json,
                    target_date, todays_session, trading_days_between, write_json)
import market
import trials

BANDS = (30, 10, 5)                   # 발행 범위: 실제 가격이 그 안에서 끝날 확률 % (2027-01-02 오너 지시로 50%를 없애고 좁힘)
BAND = BANDS[0]                       # lo, hi 에 적는 범위
Z = {b: NormalDist().inv_cdf(0.5 + b / 200) for b in BANDS}
ZB = Z[BAND]
NEAR = (5, 10, 20, 30)                # 화면과 글에 쓰는 범위의 전체 폭 %. 5% 범위는 목표가에서 위로 2.5%, 아래로 2.5% 다 (2027-01-02 오너 지시). 30·10·5% 확률 범위는 원장과 채점 안에서만 쓴다
EMP_FROM = 126                        # 이 기간부터 상승 확률에 과거 상승 빈도를 섞는다
DRIFT = 0.06 / 252                    # 일 단위 기대 로그수익 (주식 장기 사전값)
LAMBDA = 0.94                         # EWMA 감쇠
LONG_N = 1260                         # 장기 변동성 창 (약 5년)
EARLY_N = 250                         # 상장 초기 특례 기준
STABLE = 0.01                         # 1개월 이상 기간: 이 폭 미만의 변경은 반영하지 않는다
CONF = ["낮음", "보통", "높음"]


def bands(median, sigma):
    """목표가를 가운데 둔 세 범위 {"30": [아래, 위], "10": ..., "5": ...}."""
    return {str(b): [round(median * math.exp(-z * sigma), 2), round(median * math.exp(z * sigma), 2)] for b, z in Z.items()}


def sigma_of(f):
    """이 예측의 흔들림. 옛 원장에는 시그마가 없어 범위에서 되짚는다."""
    return f.get("sigma") or math.log(f["hi"] / f["lo"]) / (2 * NormalDist().inv_cdf(0.5 + f.get("band", 80) / 200))


def near(f):
    """목표가를 가운데 둔 폭 5·10·20·30% 의 가격과, 실제 가격이 그 안에서 끝날 확률 {"5": [아래, 위, 확률 %]}. 폭 5% 는 ±2.5%"""
    s, N = max(sigma_of(f), 1e-6), NormalDist().cdf
    return {str(k): [round(f["median"] * (1 - k / 200), 2), round(f["median"] * (1 + k / 200), 2), min(99, max(1, round((N(math.log(1 + k / 200) / s) - N(math.log(1 - k / 200) / s)) * 100)))] for k in NEAR}


def landed(o, k=10):
    """성적을 말로: 목표가의 폭 k% 범위 안에서 끝난 비율과 그때 예고한 확률"""
    return f"목표가의 {k}% 범위(±{k / 2:g}%) 안에서 끝난 비율은 {o[f'near{k}']:.0f}%(예고한 확률은 {o[f'say{k}']:.0f}%)" if o.get(f"near{k}") is not None else f"평균 오차는 {o.get('mae')}%"


def guard(f):
    """재검토선: 그 기간에 평소 움직이는 크기(1 시그마)만큼 목표가에서 벗어난 자리. 예측 범위가 아니라, 여기를 넘으면 판단을 다시 본다는 선이다."""
    return round(f["median"] * math.exp(-f["sigma"]), 2), round(f["median"] * math.exp(f["sigma"]), 2)


class Series:
    """한 종목의 가격 이력. 변동성 추정치를 미리 계산해 두고 어느 날짜 기준으로든 O(1)로 꺼낸다."""

    def __init__(self, px):
        self.d, self.c, self.a = px["d"], px["c"], px["a"]
        n = len(self.d)
        # 제공처가 덜 끝난 봉의 시가를 0이나 빈 값으로 줄 때가 있다(2026-12-30 원자재 선물). 그날은 갭이 없는 것으로 본다
        self.o = [o if o and o > 0 else (self.c[i - 1] if i else self.c[0]) for i, o in enumerate(px["o"])]
        r = [0.0] + [math.log(self.a[i] / self.a[i - 1]) for i in range(1, n)]
        g = [0.0] + [math.log(self.o[i] / self.c[i - 1]) for i in range(1, n)]
        self.r = r
        self.ewma = [0.0] * n
        v = sum(x * x for x in r[1:21]) / max(1, min(20, n - 1))
        for i in range(1, n):
            v = LAMBDA * v + (1 - LAMBDA) * r[i] * r[i]
            self.ewma[i] = v
        self._up = {}
        self.sr, self.sr2, self.sg2 = [0.0], [0.0], [0.0]
        for i in range(n):
            self.sr.append(self.sr[-1] + r[i])
            self.sr2.append(self.sr2[-1] + r[i] * r[i])
            self.sg2.append(self.sg2[-1] + g[i] * g[i])

    def window_sd(self, i, n):
        lo = max(1, i + 1 - n)
        k = i + 1 - lo
        if k < 2:
            return None
        m = (self.sr[i + 1] - self.sr[lo]) / k
        return math.sqrt(max(0.0, (self.sr2[i + 1] - self.sr2[lo]) / k - m * m) * k / (k - 1))

    def up_freq(self, i, h):
        """i일까지 끝난 h거래일 창 가운데 오른 비율과 창의 수. 미래 자료는 쓰지 않는다."""
        if h not in self._up:
            u = [0]
            for t in range(len(self.c) - h):
                u.append(u[-1] + (self.c[t + h] > self.c[t]))
            self._up[h] = u
        k = min(i - h + 1, len(self._up[h]) - 1)
        return (self._up[h][k] / k, k) if k >= 250 else (None, 0)

    def gap_sd(self, i):
        lo = max(1, i + 1 - 250)
        k = i + 1 - lo
        return math.sqrt((self.sg2[i + 1] - self.sg2[lo]) / k) if k >= 5 else None


_RULES = None


def rule(hz):
    """이 기간에 스스로 채택한 산식의 이름 (improve.py). 없으면 None"""
    global _RULES
    if _RULES is None:
        import improve
        _RULES = {k: v["name"] for k, v in improve.state().get("rules", {}).items() if v["name"] in trials.CANDS}
    return _RULES.get(hz)


def baseline_at(s, i, hz, h, use=...):
    """i번째 봉 종가 기준, h거래일 뒤의 분포. hz='open'이면 다음 장 시가. use: 쓸 산식 후보의 이름(비우면 채택한 것, None 이면 원래 산식)."""
    base = s.c[i]
    obs = i + 1
    early = obs < EARLY_N
    ew = math.sqrt(s.ewma[i]) if s.ewma[i] > 0 else None
    lg = s.window_sd(i, LONG_N)
    if ew is None or lg is None:
        return None  # 자료 결손: 산출 불가
    if hz == "open":
        sig = s.gap_sd(i) or ew * 0.5
        mean = 0.0
    else:
        w = math.exp(-h / 42)
        sd = w * ew + (1 - w) * lg
        if early:
            sd = max(sd, 0.03)
        sig = sd * math.sqrt(h)
        mean = DRIFT * h
    use = rule(hz) if use is ... else use
    if use and not early and hz != "open":
        sig, mean = trials.CANDS[use][1](s, i, h, sig, mean)
    if early:
        sig *= 1.5
    lvl = 1 if hz in ("open", "close", "1w") else (1 if obs >= 1000 and h <= 252 else 0)
    if early:
        lvl = max(0, lvl - 1)
    p = NormalDist().cdf(mean / sig) if sig > 0 else 0.5
    if hz != "open" and h >= EMP_FROM:  # 중장기: 이 종목이 과거 같은 기간에 실제로 오른 빈도를 섞는다
        pe, k = s.up_freq(i, h)
        if pe is not None:
            w_e = (k / h) / (k / h + 10)
            p = (1 - w_e) * p + w_e * pe
    return {
        "base": round(base, 2), "median": round(base * math.exp(mean), 2),
        "lo": round(base * math.exp(mean - ZB * sig), 2), "hi": round(base * math.exp(mean + ZB * sig), 2), "band": BAND,
        "p_up": int(min(99, max(1, round(p * 100)))), "conf": CONF[lvl], "sigma": round(sig, 5),
        "early": early, **({"rule": use} if use and not early and hz != "open" else {}),
    }


def _pooled():
    """직전 실행의 전 종목 소급 성적 (기간별)."""
    t = read_json(API / "track" / "summary.json", {})
    return {r["hz"]: r for r in t.get("backtest", {}).get("by_hz", [])}


def confidence(s, i, hz, h, early):
    """신뢰도: 같은 산식이 최근 500거래일 동안 방향을 맞힌 비율. 한 종목은 겹치지 않는 표본이 적으므로 전 종목 성적과 섞는다."""
    hh = min(h, 252) if hz != "open" else 0   # 1년 넘는 기간은 채점된 표본이 없어 12개월 성적을 빌리고 한 단계 낮춘다
    hit = n = 0
    step = max(1, hh)
    for j in range(max(300, i - 500), i - step + 1):
        f = baseline_at(s, j, hz, hh)
        if f is None:
            continue
        actual = s.o[j + 1] if hz == "open" else s.c[j + step]
        hit += (f["p_up"] >= 50) == (actual > f["base"])
        n += 1
    if n < 60:
        return "낮음", None
    own, k = hit / n, n / step
    allr = _pooled().get(hz if h <= 252 else "12m", {})
    rate = (own * k + allr.get("hit", 50) / 100 * 10) / (k + 10)
    lvl = 2 if rate >= 0.65 else 1 if rate >= 0.55 else 0
    if not allr.get("enough"):  # 전 종목을 합쳐도 유효 표본이 30 미만이면 '높음'을 주지 않는다
        lvl = min(1, lvl)
    if h > 252 or early:
        lvl = max(0, lvl - 1)
    return CONF[lvl], round(rate * 100, 1)


def facts(s, i, early):
    """핵심 근거 3개: 수집 자료에서 계산한 사실. 출처 [1]."""
    c = s.c
    r20 = c[i] / c[max(0, i - 20)] - 1
    ew = math.sqrt(s.ewma[i] * 252)
    lg = (s.window_sd(i, LONG_N) or 0) * math.sqrt(252)
    hi52, lo52 = max(c[max(0, i - 251):i + 1]), min(c[max(0, i - 251):i + 1])
    out = [
        f"최근 20거래일 종가 수익률 {r20 * 100:+.1f}% [1]. 추세를 연장한 산식은 소급 채점에서 성적이 더 나빠 채택하지 않았고, 기준 예측에는 장기 기대수익(연 6%)만 반영한다.",
        f"연환산 변동성은 최근(EWMA) {ew * 100:.0f}%, 장기 {lg * 100:.0f}%다 [1]. 즉, 짧은 기간의 범위는 최근 값, 긴 기간은 장기 값에 가깝게 잡힌다.",
    ]
    if early:
        out.append(f"상장 후 {i + 1}거래일로 이력이 250거래일 미만이다 [1]. 상장 초기 특례로 구간을 1.5배 넓히고 신뢰도를 한 단계 낮췄다.")
    else:
        out.append(f"52주 고점 대비 {(c[i] / hi52 - 1) * 100:+.1f}%, 저점 대비 {(c[i] / lo52 - 1) * 100:+.1f}% 위치다 [1].")
    return out


def _ledger_path(t):
    return DATA / "forecasts" / f"{t}.jsonl"


def read_ledger(t):
    p = _ledger_path(t)
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def append_ledger(t, rows):
    p = _ledger_path(t)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:  # 추가 전용: 기존 줄은 절대 고치지 않는다
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def forecast_stock(stock, now=None):
    """오늘 기준 예측을 원장에 추가하고, 이번에 낸 행을 돌려준다. 같은 날 다시 돌리면 아무것도 추가하지 않는다."""
    now = now or now_kst()
    px = market.load(stock["ticker"])
    s = Series(px)
    i = len(s.d) - 1
    mk = stock["market"]
    as_of = dt.date.fromisoformat(s.d[i])
    ledger = read_ledger(stock["ticker"])
    keys = {r["key"] for r in ledger}
    last = {}
    for r in ledger:
        last[r["hz"]] = r
    import diagnose
    import improve
    cond = {**diagnose.buckets(s.c, s, i), **diagnose.macro_buckets(s.d[i])}
    sess = todays_session(mk, now)
    rows, notes = [], {}
    for hz, label, days, years in HORIZONS:
        if hz in ("open", "close"):
            if sess is None:
                notes[hz] = "휴장"
                continue
            open_kst = sess[0]
            if now >= open_kst:
                notes[hz] = "이미 개장한 장"
                continue
            tdate = open_kst.astimezone(NY if mk == "US" else PARIS).date()
            if s.d[i] >= tdate.isoformat():
                notes[hz] = "이미 개장한 장"
                continue
            if now >= open_kst - dt.timedelta(minutes=15):
                stage = "지각"
            elif now >= open_kst - dt.timedelta(hours=3):
                stage = "장전 확정"
            else:
                stage = "잠정"
            h = 1 if hz == "close" else 0
            if add_trading_days(mk, as_of, 1) != tdate:
                notes[hz] = "직전 장 종가 대기 (마감 뒤 산출)"
                continue
        else:
            stage = "정기"
            tdate = target_date(mk, as_of, hz)
            h = days or trading_days_between(mk, as_of, tdate)
        key = f"{stock['ticker']}|{hz}|{as_of}|{stage}|b{BAND}"
        if key in keys:
            continue
        f = baseline_at(s, i, hz, h)
        if f is None:
            notes[hz] = "산출 불가"
            continue
        k, tuned = improve.shift(hz, cond)  # 표본 밖 검증을 통과해 스스로 채택한 보정. 이번에 내는 예측부터만 적용한다
        if k:
            m = math.exp(k * f["sigma"])
            f.update({x: round(f[x] * m, 2) for x in ("median", "lo", "hi")}, p_up=int(min(99, max(1, round(NormalDist().cdf(NormalDist().inv_cdf(f["p_up"] / 100) + k) * 100)))), tuned=tuned)
        f["conf"], f["conf_hit"] = confidence(s, i, hz, h, f["early"])
        prev = last.get(hz)
        reason = "첫 예측"
        if prev:
            chg = f["median"] / prev["median"] - 1
            if prev.get("band", 80) != BAND:
                reason = f"예측 범위를 {prev.get('band', 80)}%에서 {'%, '.join(map(str, BANDS))}%로 좁힘 (오너 지시)"
            elif hz not in ("open", "close", "1w") and abs(chg) < STABLE and prev["stage"] == stage and prev.get("rule") == f.get("rule"):
                f.update({k: prev[k] for k in ("median", "lo", "hi", "p_up", "sigma")})
                reason = f"변경 폭 {chg * 100:+.2f}%가 안정화 기준(±1%) 미만이라 직전 수치 유지"
            else:
                reason = f"기준 종가 {prev['base']:.2f} → {f['base']:.2f} 반영, 중앙값 {chg * 100:+.1f}%"
        rows.append({
            "key": key, "ticker": stock["ticker"], "hz": hz, "label": label, "stage": stage, "kind": "quant_baseline",
            "issued_at": now.isoformat(timespec="seconds"), "as_of": as_of.isoformat(), "target": tdate.isoformat(),
            **f, "bands": bands(f["median"], f["sigma"]), "reason": reason, "prev_median": prev["median"] if prev else None,
        })
    append_ledger(stock["ticker"], rows)
    return rows, notes, s


# ---------- 채점 ----------

def score_row(f, actual):
    err = abs(f["median"] - actual) / actual
    rw = abs(f["base"] - actual) / actual
    up = actual > f["base"]
    q = lambda tau, pred: max(tau * (actual - pred), (tau - 1) * (actual - pred)) / actual
    band = f.get("band", 80)
    t_lo = (100 - band) / 200
    z = abs(math.log(actual / f["median"])) / f["sigma"] if f.get("sigma") and band == BAND else None
    return {
        **({f"in{b}": z <= Z[b] for b in BANDS[1:]} if z is not None else {}),
        "band": band, "gap": abs(actual / f["median"] - 1) * 100, "say": [v[2] for v in near(f).values()],
        "err": err, "rw": rw, "hit": (f["p_up"] >= 50) == up, "in": f["lo"] <= actual <= f["hi"],
        "pin": (q(t_lo, f["lo"]) + q(0.5, f["median"]) + q(1 - t_lo, f["hi"])) / 3, "up": up, "p": f["p_up"],
    }


def score_ledger(stock):
    """만기가 된 원장 행을 채점한다. 지각 예측은 채점에서 뺀다."""
    px = market.load(stock["ticker"])
    idx = {d: k for k, d in enumerate(px["d"])}
    out = []
    for f in read_ledger(stock["ticker"]):
        if f["stage"] == "지각" or f["target"] not in idx:
            continue
        k = idx[f["target"]]
        actual = px["o"][k] if f["hz"] == "open" else px["c"][k]
        out.append({"key": f["key"], "hz": f["hz"], "ticker": stock["ticker"], "actual": actual, **score_row(f, actual)})
    return out


BT_HZ = [("open", 1), ("close", 1), ("1w", 5), ("1m", 21), ("3m", 63), ("6m", 126), ("12m", 252)]


def backtest(stock, days=500):
    """소급 산출: 과거 각 날짜에 그날까지의 자료만으로 기준 예측을 냈다면 어땠는지. 원장과 섞지 않는다."""
    s = Series(market.load(stock["ticker"]))
    n = len(s.d)
    out = []
    for i in range(max(30, n - 1 - days), n - 1):
        for hz, h in BT_HZ:
            if i + h >= n:
                continue
            f = baseline_at(s, i, hz, 0 if hz == "open" else h)
            if f is None:
                continue
            actual = s.o[i + 1] if hz == "open" else s.c[i + h]
            out.append({"hz": hz, "ticker": stock["ticker"], "as_of": s.d[i], **score_row(f, actual)})
    return out


def aggregate(rows):
    if not rows:
        return {"n": 0}
    n = len(rows)
    hmap = dict(BT_HZ)
    n_eff = sum(1 / max(1, hmap.get(r["hz"], 1)) for r in rows)  # 기간이 겹치는 표본을 감안
    mae = sum(r["err"] for r in rows) / n
    cov = [r for r in rows if r.get("band", 80) == BAND]  # 범위에 든 비율은 지금 기준으로 낸 예측만 센다
    rw = sum(r["rw"] for r in rows) / n
    return {
        "n": n, "n_eff": round(n_eff, 1), "mae": round(mae * 100, 2), "rw_mae": round(rw * 100, 2),
        "skill": round(1 - mae / rw, 3) if rw > 0 else None,
        "hit": round(sum(r["hit"] for r in rows) / n * 100, 1),
        "cover": round(sum(r["in"] for r in cov) / len(cov) * 100, 1) if cov else None,
        **{f"cover{b}": round(sum(r[f"in{b}"] for r in cov) / len(cov) * 100, 1) if cov and all(f"in{b}" in r for r in cov) else None for b in BANDS[1:]},
        **{f"near{b}": round(sum(r["gap"] <= b / 2 for r in rows) / n * 100, 1) for b in NEAR}, **{f"say{b}": round(sum(r["say"][j] for r in rows) / n, 1) for j, b in enumerate(NEAR)},
        "pin": round(sum(r["pin"] for r in rows) / n * 100, 3),
        "enough": n_eff >= 30,
    }


def calibration(rows):
    bins = {}
    for r in rows:
        b = min(9, r["p"] // 10)
        bins.setdefault(b, []).append(r["up"])
    return [{"bin": f"{b * 10}~{b * 10 + 9}%", "mid": b * 10 + 5, "n": len(v), "freq": round(sum(v) / len(v) * 100, 1)}
            for b, v in sorted(bins.items())]


if __name__ == "__main__":
    uni = read_json(COMPANY / "universe.json")
    for st in uni["stocks"][:3]:
        rows, notes, _ = forecast_stock(st)
        print(st["ticker"], len(rows), notes)
