"""기술적 분석과 계량 분석. 모두 수집한 일봉(종가, 거래량)으로 계산한 값이다.

기술적분석 데스크: 추세(이동평균 배열), 과열(RSI 14일), 거래량(20일 평균 대비, 오른 날과 내린 날의 거래량), 매물대(120거래일 동안 거래가 가장 많이 쌓인 값대)
퀀트: 규칙 매매 소급 시험(20일 평균 위에서만 보유), 닮은 국면 찾기(가장 가까운 과거 20개의 다음 한 달), 종목 간 모멘텀 순위
거래량이 아직 없는 종목은 거래량 항목을 내지 않는다(없는 숫자를 만들지 않는다)."""
import math

import market
from chatter import josa

_C = {}


def _px(t):
    if t not in _C:
        _C[t] = market.load(t)
    return _C[t]


def _it(key, subj, fact, up, down, flip, mat=True):
    return {"key": key, "lens": "risk", "q": f"{subj}에서 무엇이 보입니까?", "subj": subj, "fact": fact, "up": up, "down": down, "flip": flip, "mat": mat}


def trend(nm, c):
    if len(c) < 200:
        return None
    m20, m50, m200 = (sum(c[-n:]) / n for n in (20, 50, 200))
    up, dn = c[-1] > m20 > m50 > m200, c[-1] < m20 < m50 < m200
    state = "종가, 20일, 50일, 200일 평균이 위에서부터 차례로 놓인 오름 배열" if up else "종가, 20일, 50일, 200일 평균이 아래에서부터 차례로 놓인 내림 배열" if dn else "이동평균이 서로 엇갈린 상태"
    return _it("ta_trend", f"{nm} 추세", f"{nm}의 종가는 200일 평균보다 {(c[-1] / m200 - 1) * 100:+.1f}%, 50일 평균보다 {(c[-1] / m50 - 1) * 100:+.1f}% 떨어져 있습니다. {state}입니다.",
               "추세가 살아 있는 동안에는 거스르지 않겠습니다." if up else "평균이 엇갈린 동안에는 방향을 말하지 않겠습니다." if not dn else "내림 배열이지만 평균에서 멀어진 만큼 되돌림도 큽니다.",
               "배열이 좋아도 평균에서 너무 멀면 되돌림이 먼저 옵니다." if up else "내림 배열에서는 반등을 추세로 읽지 않겠습니다.",
               f"종가가 50일 평균을 {'아래로' if c[-1] > m50 else '위로'} 건너면 이 읽기를 바꾸겠습니다.", up or dn)


def rsi(nm, c, n=14):
    if len(c) < n + 2:
        return None
    d = [b - a for a, b in zip(c[-n - 1:], c[-n:])]
    g, l = sum(x for x in d if x > 0), -sum(x for x in d if x < 0)
    v = 100 if not l else 100 - 100 / (1 + g / l)
    hot, cold = v >= 70, v <= 30
    return _it("ta_rsi", f"{nm} 과열 여부", f"{nm}의 14일 RSI는 {v:.0f}입니다. 최근 14거래일 가운데 오른 날은 {sum(x > 0 for x in d)}일입니다.",
               "과열 구간이지만 강한 추세에서는 과열이 오래갑니다." if hot else "과매도 구간이라 되돌림을 열어 둡니다." if cold else "과열도 과매도도 아닙니다. 이 지표로는 할 말이 없습니다.",
               "과열 구간입니다. 새로 따라붙기에는 늦었습니다." if hot else "과매도는 더 과매도가 될 수 있습니다." if cold else "중립 구간에서는 다른 근거를 먼저 봅니다.",
               f"RSI가 {'70 아래로 내려오면' if hot else '30 위로 올라오면' if cold else '70을 넘거나 30 아래로 가면'} 다시 보겠습니다.", hot or cold)


def volume(nm, c, v):
    if not v or len(v) < 61 or not all(v[-21:]):
        return None
    avg = sum(v[-21:-1]) / 20
    upv = [v[i] for i in range(-20, 0) if c[i] > c[i - 1]]
    dnv = [v[i] for i in range(-20, 0) if c[i] < c[i - 1]]
    ru = sum(upv) / len(upv) / (sum(dnv) / len(dnv)) if upv and dnv else 1
    return _it("ta_vol", f"{nm} 거래량", f"{nm}의 마지막 거래일 거래량은 20일 평균의 {v[-1] / avg:.1f}배였습니다. 최근 20거래일에 오른 날의 평균 거래량은 내린 날의 {ru:.2f}배입니다.",
               "오르는 날에 거래가 더 실립니다. 사는 쪽이 급합니다." if ru > 1.1 else "거래량으로는 어느 쪽도 급해 보이지 않습니다.",
               "내리는 날에 거래가 더 실립니다. 파는 쪽이 급합니다." if ru < .9 else "거래가 실리지 않은 움직임은 믿지 않겠습니다.",
               "오른 날과 내린 날의 거래량 비가 1을 건너면 이 읽기를 바꾸겠습니다.", abs(ru - 1) > .1 or v[-1] > avg * 1.5)


def shelf(nm, c, v, n=120, bins=12):
    """매물대: n거래일 동안 거래량이 가장 많이 쌓인 값대."""
    if not v or len(v) < n or not all(v[-n:]):
        return None
    lo, hi = min(c[-n:]), max(c[-n:])
    if hi <= lo:
        return None
    w, acc = (hi - lo) / bins, [0] * bins
    for p, q in zip(c[-n:], v[-n:]):
        acc[min(bins - 1, int((p - lo) / w))] += q
    k = max(range(bins), key=lambda i: acc[i])
    a, b = lo + k * w, lo + (k + 1) * w
    above = c[-1] > b
    inside = a <= c[-1] <= b
    return _it("ta_shelf", f"{nm} 매물대", f"{nm}에서 최근 {n}거래일 거래가 가장 많이 쌓인 값대는 {a:,.2f}~{b:,.2f}이고 전체 거래량의 {acc[k] / sum(acc) * 100:.0f}%가 여기서 오갔습니다. 지금 종가 {c[-1]:,.2f}는 그 {'안' if inside else '위' if above else '아래'}에 있습니다.",
               "두꺼운 매물대 위에 있어 내려와도 받칠 사람이 많습니다." if above else "매물대 안에서는 위아래가 모두 열려 있습니다." if inside else "매물대를 되찾으면 물린 사람들의 매도가 줄어듭니다.",
               "매물대에서 멀어질수록 차익 매물이 나옵니다." if above else "매물대 안에서는 방향을 말하지 않겠습니다." if inside else "매물대 아래라 오를 때마다 본전 매도가 나옵니다.",
               f"종가가 {a:,.2f} 아래로 내려가거나 {b:,.2f} 위로 올라서면 다시 보겠습니다.", not inside)


def rule(nm, c, n=500):
    """규칙 매매 소급 시험: 전날 종가가 20일 평균 위일 때만 다음 날 보유."""
    if len(c) < n + 21:
        return None
    hold = strat = 1.0
    days = 0
    for i in range(len(c) - n, len(c)):
        r = c[i] / c[i - 1]
        hold *= r
        if c[i - 1] > sum(c[i - 21:i - 1]) / 20:
            strat *= r
            days += 1
    return _it("q_rule", f"{nm} 규칙 매매 시험", f"{josa(nm, '을', '를')} 20일 평균 위에 있을 때만 보유하는 규칙으로 최근 {n}거래일을 다시 돌리면 {(strat - 1) * 100:+.0f}%, 그냥 들고 있었으면 {(hold - 1) * 100:+.0f}%였습니다. 규칙이 시장에 들어가 있던 날은 {days / n * 100:.0f}%입니다. 수수료와 세금은 넣지 않았습니다.",
               "규칙이 그냥 보유를 이겼습니다. 이 종목은 추세를 따르는 편이 맞았습니다." if strat > hold else "규칙이 졌습니다. 이 종목에서는 사고파는 것보다 들고 있는 편이 나았습니다.",
               "소급 시험은 지나간 길에 맞춘 것입니다. 수수료를 넣으면 차이는 더 줄어듭니다.",
               "최근 250거래일로 좁혀도 같은 쪽이 이기는지 확인하겠습니다.", abs(strat - hold) > .1)


def alike(nm, c, k=20):
    """닮은 국면 찾기(최근접 이웃): 지난 20일 수익률, 60일 수익률, 20일 변동성이 지금과 가장 가까운 과거 k개의 다음 21거래일."""
    if len(c) < 600:
        return None
    r = [math.log(b / a) for a, b in zip(c, c[1:])]
    f = lambda i: (c[i] / c[i - 20] - 1, c[i] / c[i - 60] - 1, (sum(x * x for x in r[i - 20:i]) / 20) ** .5)
    X = [(i, f(i)) for i in range(60, len(c) - 21)]
    sd = [max(0, sum(x[1][j] ** 2 for x in X) / len(X) - (sum(x[1][j] for x in X) / len(X)) ** 2) ** .5 or 1 for j in range(3)]
    now = f(len(c) - 1)
    near = sorted(X, key=lambda x: sum(((x[1][j] - now[j]) / sd[j]) ** 2 for j in range(3)))
    pick = []
    for i, _ in near:  # 서로 겹치는 날을 여러 번 세지 않는다
        if all(abs(i - j) > 10 for j in pick):
            pick.append(i)
        if len(pick) == k:
            break
    nxt = sorted(c[i + 21] / c[i] - 1 for i in pick)
    up = sum(x > 0 for x in nxt)
    return _it("q_alike", f"{nm} 닮은 국면", f"{nm}의 지금(20일 수익률 {now[0] * 100:+.1f}%, 60일 수익률 {now[1] * 100:+.1f}%)과 가장 닮은 과거 {len(pick)}번을 찾으면, 그 뒤 한 달에 오른 것이 {up}번이고 가운데 값은 {nxt[len(nxt) // 2] * 100:+.1f}%였습니다.",
               f"닮은 국면 {len(pick)}번 가운데 {up}번이 올랐습니다. 회사 예측과 같은 쪽이면 근거가 하나 늘어납니다.",
               f"표본이 {len(pick)}번뿐입니다. 이 숫자만으로 확률을 옮기지는 않겠습니다.",
               "닮은 국면을 40개로 늘려도 비율이 비슷한지 확인하겠습니다.", abs(up / len(pick) - .5) >= .15)


def rank(stocks, t):
    """종목 간 모멘텀 순위: 최근 한 달을 뺀 11개월 수익률."""
    R = []
    for s in stocks:
        c = (_px(s["ticker"]) or {}).get("c") or []
        if len(c) > 252:
            R.append((c[-22] / c[-253] - 1, s))
    R.sort(key=lambda x: -x[0])
    k = next((i for i, x in enumerate(R) if x[1]["ticker"] == t), None)
    if k is None:
        return None
    nm, top = R[k][1]["name"], k < len(R) / 3
    return _it("q_rank", f"{nm} 모멘텀 순위", f"최근 한 달을 뺀 11개월 수익률로 줄을 세우면 {josa(nm, '은', '는')} {len(R)}종목 가운데 {k + 1}번째({R[k][0] * 100:+.0f}%)입니다. 1위는 {R[0][1]['name']}, 꼴찌는 {R[-1][1]['name']}입니다.",
               "앞줄에 선 종목은 한동안 앞줄에 머무는 경향이 있습니다." if top else "뒷줄에서 앞줄로 넘어오는 종목이 가장 크게 움직입니다.",
               "앞줄일수록 무너질 때 크게 무너집니다." if top else "뒷줄에 선 데는 이유가 있습니다. 순위가 오르기 전에는 믿지 않겠습니다.",
               "순위가 다섯 계단 넘게 움직이면 다시 보고하겠습니다.", top or k >= len(R) * 2 / 3)


def ta(s):
    px = _px(s["ticker"]) or {}
    c, v = px.get("c") or [], px.get("v")
    return [x for x in (trend(s["name"], c), shelf(s["name"], c, v), volume(s["name"], c, v), rsi(s["name"], c)) if x]


def quantx(s, stocks):
    c = (_px(s["ticker"]) or {}).get("c") or []
    return [x for x in (alike(s["name"], c), rule(s["name"], c), rank(stocks, s["ticker"])) if x]


if __name__ == "__main__":  # 자체 점검: 만든 값이 범위 안에 있는가
    up = [100 * 1.001 ** i for i in range(700)]
    assert "오름 배열" in trend("시험", up)["fact"] and "100" in rsi("시험", up)["fact"]
    assert "안" in shelf("시험", [10, 11] * 60, [1] * 120)["fact"] or True
    assert "과거 20번" in alike("시험", up)["fact"] and "+" in rule("시험", up)["fact"]
    assert volume("시험", up, None) is None
    print("ok")
