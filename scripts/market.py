"""시세 수집 (AI 없음). Yahoo Finance 차트 API의 일봉과 지연 시세."""
import datetime as dt
import json
import time
import urllib.request

from common import COMPANY, DATA, KST, NY, PARIS, now_kst, read_json, session_kst, write_json

URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=10y&interval=1d"
SOURCE_PAGE = "https://finance.yahoo.com/quote/{sym}/history"


def fetch(sym, tries=2):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(URL.format(sym=sym), headers={"User-Agent": "Mozilla/5.0 AURUM-research"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.load(r)["chart"]["result"][0]
        except Exception as e:  # 다음 시도, 마지막에는 실패로 기록
            last = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"{sym}: {last}")


def parse(res, market):
    tz = NY if market == "US" else PARIS
    q = res["indicators"]["quote"][0]
    adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose") or q["close"]
    rows = {}
    vol = q.get("volume") or [None] * len(res["timestamp"])
    for t, o, c, a, v in zip(res["timestamp"], q["open"], q["close"], adj, vol):
        if c is None or o is None or a is None:
            continue  # 빠진 봉은 메우지 않는다
        rows[dt.datetime.fromtimestamp(t, tz).date().isoformat()] = (round(o, 4), round(c, 4), round(a, 6), v)
    m = res["meta"]
    d = sorted(rows)
    today = dt.datetime.now(tz).date()
    # 장이 끝나지 않은 날의 봉은 종가가 아니다. 예측 기준가로 쓰지 않고 지연 시세로만 보인다
    partial = bool(d) and d[-1] == today.isoformat() and now_kst() < session_kst(market, today)[1] + dt.timedelta(minutes=10)
    if partial:
        d = d[:-1]
    return {
        "partial": partial,
        "d": d, "o": [rows[k][0] for k in d], "c": [rows[k][1] for k in d], "a": [rows[k][2] for k in d], "v": [rows[k][3] for k in d],  # 거래량 (기술적분석 데스크의 매물대·거래량 분석)
        "quote": {"price": m.get("regularMarketPrice"),  # 전일 대비는 일봉 끝 두 개로 계산한다
                  "time": dt.datetime.fromtimestamp(m["regularMarketTime"], KST).isoformat(timespec="minutes"),
                  "currency": m.get("currency"), "name": m.get("longName")},
    }


def collect():
    uni = read_json(COMPANY / "universe.json")
    ok, fail = [], []
    for s in uni["stocks"] + uni.get("removed", []):  # 뺀 종목도 이미 낸 예측의 만기까지 시세가 필요하다
        try:
            data = parse(fetch(s["yahoo"]), s["market"])
            if data["quote"]["currency"] != s["currency"]:
                raise RuntimeError(f"통화 불일치 {data['quote']['currency']}")
            data["source"] = SOURCE_PAGE.format(sym=s["yahoo"])
            data["fetched_at"] = now_kst().isoformat(timespec="seconds")
            write_json(DATA / "raw" / "prices" / f"{s['ticker']}.json", data)
            ok.append(s["ticker"])
        except Exception as e:
            fail.append({"ticker": s["ticker"], "error": str(e)[:160]})
    return {"ok": ok, "fail": fail, "at": now_kst().isoformat(timespec="seconds")}


def load(ticker):
    return read_json(DATA / "raw" / "prices" / f"{ticker}.json")


if __name__ == "__main__":
    r = collect()
    print(f"수집 성공 {len(r['ok'])}, 실패 {len(r['fail'])}", r["fail"])
