"""오너의 다른 관측소(금리, 환율, 한국·미국 증시, 자산시장 종합, 럭셔리)를 자료 출처로 잇는다.

공개된 주소에서 그쪽이 낸 판단(방향, 확신, 국면)만 읽어 온다. 그쪽 판단을 그대로 따르지 않는다: 담당자의 이슈(issues)에 근거의 하나로 들어갈 뿐이다.
금리·환율·한국 증시 관측소는 자기 자료를 따로 내놓지 않아 종합 관측소(market-watcher)가 모아 둔 신호로 읽는다.
기록: data/raw/watchers.json (가장 최근 수집분)"""
import json
import urllib.request

from common import DATA, now_kst, read_json, write_json

PATH = DATA / "raw" / "watchers.json"
HUB = "https://anduli0.github.io/market-watcher/"
SITES = {"FED_WATCHER": ("금리 관측소", "https://anduli0.github.io/fed-watcher/"), "KRW_WATCHER": ("환율 관측소", "https://krw-watcher.onrender.com/"),
         "KOSPI_WATCHER": ("한국 증시 관측소", "https://anduli0.github.io/kospi-watcher/"), "US_WATCHER": ("미국 증시 관측소", "https://anduli0.github.io/us-watcher/")}
DIR = {"UP": "오름", "DOWN": "내림", "NEUTRAL": "중립"}
HZ = {"NOWCAST": "지금", "D5": "5거래일", "1W": "1주", "1M": "1개월", "3M": "3개월", "6M": "6개월", "12M": "12개월", "3Y": "3년", "10Y": "10년"}
WHAT = {"US_POLICY_RATE_PATH": "미국 정책금리", "USD_KRW": "원/달러 환율", "KOSPI200": "코스피200", "US_EQUITY": "미국 증시"}


def _get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "AURUM-research/1.0"}), timeout=30) as r:
        return json.loads(r.read())


def collect():
    now, out, ok, fail = now_kst().isoformat(timespec="seconds"), {"sites": []}, [], []
    def site(name, url, fn):
        try:
            out["sites"].append({"name": name, "url": url, "ok": True, **fn()})
            ok.append(name)
        except Exception as e:
            out["sites"].append({"name": name, "url": url, "ok": False})
            fail.append({"ticker": name, "error": str(e)[:120]})
    def hub():
        s = _get(HUB + "api/v1/state")
        out["regime"] = {"name": s["regime"]["primary_ko"], "confidence": round(s["regime"]["confidence"] * 100), "headline": s["portfolio"]["headline"]}
        out["signals"] = [{"watcher": x["watcher"], "target": x["target"], "hz": x["horizon"], "dir": x["direction"], "confidence": round(x["confidence"] * 100), "move": x.get("expected_move"), "unit": x.get("unit")}
                          for x in s["signals"] if not x.get("stale")]
        return {"as_of": s["as_of_kst"][:16]}
    def us():
        p = _get(SITES["US_WATCHER"][1] + "data/api/v1/market/overview.json")
        out["us"] = {"score": p["pulse"]["score"], "regime": p["pulse"]["regime_ko"], "confidence": round(p["pulse"]["confidence"])}
        return {"as_of": p["as_of"][:16]}
    def lux():
        d = _get("https://anduli0.github.io/gucci-intel-site/api/luxury")
        out["luxury"] = {"date": d["date"], "groups": {g: len(v) for g, v in d["groups"].items()}, "brands": sorted({x["brand"] for v in d["groups"].values() for x in v})[:12]}
        return {"as_of": d["date"]}
    site("자산시장 종합 관측소", HUB, hub)
    site(SITES["US_WATCHER"][0], SITES["US_WATCHER"][1], us)
    site("럭셔리 관측소", "https://anduli0.github.io/gucci-intel-site/", lux)
    for k, (name, url) in SITES.items():  # 종합 관측소를 거쳐 읽는 곳: 신호가 들어왔으면 이어진 것으로 본다
        if k != "US_WATCHER":
            got = any(x["watcher"] == k for x in out.get("signals", []))
            out["sites"].append({"name": name, "url": url, "ok": got, "via": "자산시장 종합 관측소"})
            (ok if got else fail).append(name if got else {"ticker": name, "error": "종합 관측소에 신호가 없음"})
    if not ok:
        raise RuntimeError(f"관측소를 하나도 읽지 못함: {fail[0]['error']}")
    write_json(PATH, {"at": now, **out})
    return {"ok": ok, "fail": fail, "at": now}


def issue(keys=(), title=""):
    """이 자리의 일에 닿는 관측소 신호. keys: issues.MACRO 의 지표 이름들. (무게, 열쇠, 글) 꼴"""
    w, out = read_json(PATH) or {}, []
    want = [k for k, on in (("FED_WATCHER", "US10Y" in keys), ("KRW_WATCHER", {"KRW", "DXY"} & set(keys)), ("US_WATCHER", "SPX" in keys)) if on]
    for k in want:
        s = max((x for x in w.get("signals", []) if x["watcher"] == k), key=lambda x: x["confidence"], default=None)
        if s and s["confidence"] >= 40:
            mv = "" if not (s.get("move") and s["unit"]) else f", 종합 점수 {s['move']}" if s["unit"] == "SCORE" else f", 예상 폭 {s['move']}{ {'BPS': 'bp', 'KRW': '원'}.get(s['unit'], '') }"
            out.append((min(16, 4 + s["confidence"] / 8), f"watch|{k}|{s['dir']}", f"{SITES[k][0]}의 판단: {WHAT.get(s['target'], s['target'])} {HZ.get(s['hz'], s['hz'])} {DIR[s['dir']]}(확신 {s['confidence']}%{mv})"))
    if want and w.get("regime"):
        out.append((8, f"watch|regime|{w['regime']['name']}", f"자산시장 종합 관측소가 보는 국면은 '{w['regime']['name']}'(확신 {w['regime']['confidence']}%)"))
    if "럭셔리" in title and w.get("luxury"):
        x = w["luxury"]
        out.append((8, f"watch|lux|{x['date']}", f"럭셔리 관측소가 {x['date']}에 정리한 소식 {sum(x['groups'].values())}건 ({', '.join(f'{g} {n}건' for g, n in x['groups'].items())})"))
    return out
