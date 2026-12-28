"""Quant: 퀀트 기준 예측, 예측 원장(추가 전용), 채점, 소급 백테스트. 전부 스크립트, AI 없음.

산식은 methodology/forecast.md 에 적는다. 바꾸려면 오너 승인이 필요하다.
"""
import datetime as dt
import json
import math
from statistics import NormalDist

from common import (COMPANY, DATA, HORIZONS, NY, PARIS, add_trading_days, now_kst, read_json,
                    target_date, todays_session, trading_days_between, write_json)
import market

Z80 = NormalDist().inv_cdf(0.9)      # 80% 구간의 반폭
DRIFT = 0.06 / 252                    # 일 단위 기대 로그수익 (주식 장기 사전값)
LAMBDA = 0.94                         # EWMA 감쇠
LONG_N = 1260                         # 장기 변동성 창 (약 5년)
EARLY_N = 250                         # 상장 초기 특례 기준
STABLE = 0.01                         # 1개월 이상 지평: 이 폭 미만의 변경은 반영하지 않는다
CONF = ["낮음", "보통", "높음"]


class Series:
    """한 종목의 가격 이력. 변동성 추정치를 미리 계산해 두고 어느 날짜 기준으로든 O(1)로 꺼낸다."""

    def __init__(self, px):
        self.d, self.o, self.c, self.a = px["d"], px["o"], px["c"], px["a"]
        n = len(self.d)
        r = [0.0] + [math.log(self.a[i] / self.a[i - 1]) for i in range(1, n)]
        g = [0.0] + [math.log(self.o[i] / self.c[i - 1]) for i in range(1, n)]
        self.r = r
        self.ewma = [0.0] * n
        v = sum(x * x for x in r[1:21]) / max(1, min(20, n - 1))
        for i in range(1, n):
            v = LAMBDA * v + (1 - LAMBDA) * r[i] * r[i]
            self.ewma[i] = v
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

    def gap_sd(self, i):
        lo = max(1, i + 1 - 250)
        k = i + 1 - lo
        return math.sqrt((self.sg2[i + 1] - self.sg2[lo]) / k) if k >= 5 else None


def baseline_at(s, i, hz, h):
    """i번째 봉 종가 기준, h거래일 뒤의 분포. hz='open'이면 다음 장 시가."""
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
    if early:
        sig *= 1.5
    lvl = 1 if hz in ("open", "close", "1w") else (1 if obs >= 1000 and h <= 252 else 0)
    if early:
        lvl = max(0, lvl - 1)
    p = NormalDist().cdf(mean / sig) if sig > 0 else 0.5
    return {
        "base": round(base, 2), "median": round(base * math.exp(mean), 2),
        "lo": round(base * math.exp(mean - Z80 * sig), 2), "hi": round(base * math.exp(mean + Z80 * sig), 2),
        "p_up": int(min(99, max(1, round(p * 100)))), "conf": CONF[lvl], "sigma": round(sig, 5),
        "early": early,
    }


def facts(s, i, early):
    """핵심 근거 3개: 수집 자료에서 계산한 사실. 출처 [1]."""
    c = s.c
    r20 = c[i] / c[max(0, i - 20)] - 1
    ew = math.sqrt(s.ewma[i] * 252)
    lg = (s.window_sd(i, LONG_N) or 0) * math.sqrt(252)
    hi52, lo52 = max(c[max(0, i - 251):i + 1]), min(c[max(0, i - 251):i + 1])
    out = [
        f"최근 20거래일 종가 수익률 {r20 * 100:+.1f}% [1]. 기준 예측은 이 추세를 연장하지 않고 장기 기대수익(연 6%)만 반영한다.",
        f"연환산 변동성은 최근(EWMA) {ew * 100:.0f}%, 장기 {lg * 100:.0f}%다 [1]. 즉, 짧은 지평의 구간은 최근 값, 긴 지평은 장기 값에 가깝게 잡힌다.",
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
    sess = todays_session(mk, now)
    rows, notes = [], {}
    for hz, label, days, years in HORIZONS:
        if hz in ("open", "close"):
            if sess is None:
                notes[hz] = "휴장"
                continue
            open_kst = sess[0]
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
                notes[hz] = "직전 거래일 자료 없음, 산출 불가"
                continue
        else:
            stage = "정기"
            tdate = target_date(mk, as_of, hz)
            h = days or trading_days_between(mk, as_of, tdate)
        key = f"{stock['ticker']}|{hz}|{as_of}|{stage}"
        if key in keys:
            continue
        f = baseline_at(s, i, hz, h)
        if f is None:
            notes[hz] = "산출 불가"
            continue
        prev = last.get(hz)
        reason = "첫 예측"
        if prev:
            chg = f["median"] / prev["median"] - 1
            if hz not in ("open", "close", "1w") and abs(chg) < STABLE and prev["stage"] == stage:
                f.update({k: prev[k] for k in ("median", "lo", "hi", "p_up")})
                reason = f"변경 폭 {chg * 100:+.2f}%가 안정화 기준(±1%) 미만이라 직전 수치 유지"
            else:
                reason = f"기준 종가 {prev['base']:.2f} → {f['base']:.2f} 반영, 중앙값 {chg * 100:+.1f}%"
        rows.append({
            "key": key, "ticker": stock["ticker"], "hz": hz, "label": label, "stage": stage, "kind": "quant_baseline",
            "issued_at": now.isoformat(timespec="seconds"), "as_of": as_of.isoformat(), "target": tdate.isoformat(),
            **f, "reason": reason, "prev_median": prev["median"] if prev else None,
        })
    append_ledger(stock["ticker"], rows)
    return rows, notes, s


# ---------- 채점 ----------

def score_row(f, actual):
    err = abs(f["median"] - actual) / actual
    rw = abs(f["base"] - actual) / actual
    up = actual > f["base"]
    q = lambda tau, pred: max(tau * (actual - pred), (tau - 1) * (actual - pred)) / actual
    return {
        "err": err, "rw": rw, "hit": (f["p_up"] >= 50) == up, "in": f["lo"] <= actual <= f["hi"],
        "pin": (q(0.1, f["lo"]) + q(0.5, f["median"]) + q(0.9, f["hi"])) / 3, "up": up, "p": f["p_up"],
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
    rw = sum(r["rw"] for r in rows) / n
    return {
        "n": n, "n_eff": round(n_eff, 1), "mae": round(mae * 100, 2), "rw_mae": round(rw * 100, 2),
        "skill": round(1 - mae / rw, 3) if rw > 0 else None,
        "hit": round(sum(r["hit"] for r in rows) / n * 100, 1),
        "cover": round(sum(r["in"] for r in rows) / n * 100, 1),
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
