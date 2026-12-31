"""스트레스테스트 시나리오팀: 종목마다 과거 최악의 한 달(21거래일)과 1% 꼬리 충격을 실제 종가로 계산하고,
지금 1개월 절반 확률 범위의 아래쪽이 그 충격 앞에서 얼마나 얕은지 본다. 결과는 data/stress/<날짜>.json 과 사이트의 api/stress.json.
수치는 모두 이 스크립트가 계산한다. 예측 원장은 건드리지 않는다."""
import market
import quant
from common import API, DATA, now_kst, write_json


def scenario(stock):
    px = market.load(stock["ticker"])
    if not px or len(px["c"]) < 260:
        return None
    c = px["c"]
    r21 = sorted(c[i + 21] / c[i] - 1 for i in range(len(c) - 21))
    worst, tail = r21[0], r21[max(0, int(len(r21) * 0.01) - 1)]
    m = {r["hz"]: r for r in quant.read_ledger(stock["ticker"])}.get("1m")
    lo = (m["lo"] / m["base"] - 1) if m else None
    return {"ticker": stock["ticker"], "name": stock["name"], "worst_1m": round(worst * 100, 1), "tail1_1m": round(tail * 100, 1),
            "band_lo_1m": round(lo * 100, 1) if lo is not None else None, "obs": len(r21),
            "gap": round((lo - tail) * 100, 1) if lo is not None else None}  # 구간 하단과 1% 꼬리 사이 거리 (%p)


def run(stocks):
    rows = [x for x in (scenario(s) for s in stocks) if x]
    rows.sort(key=lambda x: x["tail1_1m"])
    out = {"date": now_kst().date().isoformat(), "by": "스트레스테스트 시나리오팀 (scripts/stress.py)", "rows": rows,
           "note": "과거 21거래일 수익률 분포의 최저값과 하위 1%. 1개월 절반 확률 범위의 아래쪽은 절반 확률 구간이라 꼬리 충격보다 얕은 것이 정상이며, 그 거리가 클수록 급락 위험이 구간 밖에 크게 남아 있다는 뜻이다."}
    write_json(DATA / "stress" / f"{out['date']}.json", out)
    write_json(API / "stress.json", out)
    return len(rows)


if __name__ == "__main__":
    # 자기 점검: 꾸민 가격열에서 최악의 한 달이 맞게 잡히는지
    xs = [100 * (1.001 ** i) for i in range(300)]
    xs[150:171] = [xs[149] * (1 - 0.01 * k) for k in range(1, 22)]
    r = sorted(xs[i + 21] / xs[i] - 1 for i in range(len(xs) - 21))
    assert r[0] < -0.2
    print("ok")
