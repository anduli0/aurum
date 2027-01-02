"""유가·거시 시세와 주요 인사 보도 수집 (AI 없음).

보도는 뉴스 검색 RSS에서 모은다. 기사 제목과 본문은 저장하지 않고 주제, 어조, 매체, 시각, 링크만 남긴다.
"""
import json
import datetime as dt
import email.utils
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import market
import staffing
from common import DATA, KST, now_kst, read_json, write_json

MACRO = {"WTI": ("CL=F", "WTI 원유"), "BRENT": ("BZ=F", "브렌트유"), "RBOB": ("RB=F", "휘발유 선물"), "GAS": ("NG=F", "천연가스"),
         "US10Y": ("^TNX", "미국 10년물 금리"), "DXY": ("DX-Y.NYB", "달러 지수"), "VIX": ("^VIX", "변동성 지수"),
         "SPX": ("^GSPC", "S&P 500"), "SOX": ("^SOX", "필라델피아 반도체 지수"), "KRW": ("KRW=X", "원/달러"), "GOLD": ("GC=F", "금"),
         "SILVER": ("SI=F", "은"), "BTC": ("BTC-USD", "비트코인"), "ETH": ("ETH-USD", "이더리움"), "SOL": ("SOL-USD", "솔라나")}


def collect_macro():
    ok, fail = [], []
    for k, (sym, _) in MACRO.items():
        try:
            d = market.parse(market.fetch(sym), "US")
            write_json(DATA / "raw" / "macro" / f"{k}.json", {**{x: d[x][-800:] for x in ("d", "o", "c", "a")}, "quote": d["quote"], "partial": d["partial"],
                                                              "source": market.SOURCE_PAGE.format(sym=urllib.parse.quote(sym))})
            ok.append(k)
        except Exception as e:
            fail.append({"ticker": k, "error": str(e)[:160]})
    if not ok:
        raise RuntimeError(f"유가·거시 시세를 하나도 받지 못함: {fail[0]['error']}")
    return {"ok": ok, "fail": fail, "at": now_kst().isoformat(timespec="seconds")}


def macro(k):
    return read_json(DATA / "raw" / "macro" / f"{k}.json")


# ---------- 주요 인사 보도 ----------
TOPICS = [  # (주제, 제목에서 찾는 낱말)
    ("금리·연준", r"\bfed\b|interest rate|rate cut|rate hike|\brates\b|inflation|powell|fomc"), ("관세·무역", r"tariff|trade (war|deal|talk)|import dut"),
    ("반도체·수출통제", r"\bchip|semiconductor|export (control|ban|curb)|\bgpu|nvidia|h20|blackwell|rubin"),
    ("AI 안전", r"ai safety|guardrail|misuse|alignment|existential|(\bai\b|claude|chatbot|model).*(safety|risk|danger|warn)|(risk|danger|warn).*\bai\b"), ("규제·소송·청문회", r"lawsuit|\bsue|court|judge|antitrust|regulat|hearing|testif|\bftc\b|\bsec\b|probe|ban\b"),
    ("자금·상장·지분", r"\bipo\b|valuation|funding|raise|stake|shares|stock|invest|billion|votes|bond"), ("전력·데이터센터", r"data cent|power|energy|nuclear|electric grid|capex"),
    ("제품·기술", r"launch|unveil|model|claude|gemini|copilot|grok|gpt|robot|optimus|self-driv|robotaxi|glasses|release"), ("우주·위성", r"spacex|starship|starlink|rocket|satellite|orbit"),
    ("고용·일자리", r"\bjobs?\b|layoff|hiring|workforce|unemploy"), ("안보·전쟁", r"\bwar\b|military|defen[cs]e|pentagon|ukraine|iran|strike|weapon"), ("중국", r"china|chinese|beijing"),
]
POS = re.compile(r"surge|soar|record|boost|win|rall|gain|strong|optimis|bullish|praise|breakthrough|beat|jump|growth", re.I)
NEG = re.compile(r"fall|drop|warn|risk|fear|crash|cut|lawsuit|sue|probe|slump|concern|threat|war|ban|weak|problem|worse|layoff|dangerous|delay|violat", re.I)


def patient(fn, tries=3, rest=8):
    """상대 서버가 혼잡하거나(429, 5xx) 연결이 늦을 때 쉬었다 다시 한다. 막는 답(401, 403, 404)이면 바로 그만둔다."""
    for i in range(tries):
        try:
            return fn()
        except OSError as e:  # URLError, HTTPError, 시간 초과는 모두 OSError 다
            code = getattr(e, "code", None)
            if i == tries - 1 or code is not None and code != 429 and code < 500:
                raise
            time.sleep(rest * (i + 1))


def _rss(q, within="2d", tries=3):
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": q + " when:" + within, "hl": "en-US", "gl": "US", "ceid": "US:en"})
    def get():
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 AURUM-research"}), timeout=20) as r:
            return ET.fromstring(r.read())
    return patient(get, tries)


def classify(title):
    t = title.lower()
    tp = [k for k, rx in TOPICS if re.search(rx, t)] or ["기타"]
    return tp[:3], len(POS.findall(t)) - len(NEG.findall(t))


def _json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "AURUM-research/1.0"}), timeout=20) as r:
        return json.loads(r.read())


def community(q, now):
    """공개 커뮤니티에서 이 사람이 얼마나, 어떤 주제로, 어떤 어조로 이야기되는지. X·Threads 원문을 직접 못 받는 자리를 메운다.
    키 없이 열려 있는 곳만 쓴다(Hacker News 검색, Bluesky 공개 검색). 글 내용은 저장하지 않고 시각, 주소, 주제, 어조만 남긴다."""
    m = re.search(r'"([^"]+)"', q)
    if not m or len(m[1]) < 5:  # "Fed" 같은 짧은 말은 엉뚱한 글이 너무 많이 걸린다
        return None
    name, since, items, bad = urllib.parse.quote(f'"{m[1]}"'), now - dt.timedelta(days=2), [], []
    def add(src, at, url, text):
        if at >= since:
            tp, tone = classify(text or "")
            items.append({"at": at.astimezone(KST).isoformat(timespec="minutes"), "source": src, "url": url, "topics": tp, "tone": tone})
    try:
        for h in _json(f"https://hn.algolia.com/api/v1/search_by_date?query={name}&tags=story&hitsPerPage=50&numericFilters=created_at_i>{int(since.timestamp())}")["hits"]:
            add("Hacker News", dt.datetime.fromtimestamp(h["created_at_i"], dt.timezone.utc), f"https://news.ycombinator.com/item?id={h['objectID']}", h.get("title"))
    except Exception as e:
        bad.append(f"Hacker News: {str(e)[:60]}")
    try:
        for p in _json(f"https://api.bsky.app/xrpc/app.bsky.feed.searchPosts?q={name}&limit=50&sort=latest").get("posts", []):
            add("Bluesky", dt.datetime.fromisoformat(p["record"]["createdAt"].replace("Z", "+00:00")), f"https://bsky.app/profile/{p['author']['handle']}/post/{p['uri'].rsplit('/', 1)[-1]}", p["record"].get("text"))
    except Exception as e:
        bad.append(f"Bluesky: {str(e)[:60]}")
    if len(bad) == 2:
        raise RuntimeError("; ".join(bad))
    items.sort(key=lambda x: x["at"], reverse=True)
    n, cnt, by = len(items), {}, {}
    for x in items:
        by[x["source"]] = by.get(x["source"], 0) + 1
        for t in x["topics"]:
            cnt[t] = cnt.get(t, 0) + 1
    top = sorted((t for t in cnt if t != "기타"), key=lambda t: -cnt[t])[:3]
    return {"n": n, "by": by, "topics": [{"topic": t, "n": cnt[t], "share": round(cnt[t] / n * 100)} for t in top],
            "tone": round(sum((x["tone"] > 0) - (x["tone"] < 0) for x in items) / n, 2) if n else 0, "links": [x for x in items if x["topics"] != ["기타"]][:5], "fail": bad}


def crowd(ticker):
    """StockTwits 의 종목 글 흐름: 글쓴이가 스스로 단 상승·하락 표시를 센다 (최근 30건)."""
    ms = _json(f"https://api.stocktwits.com/api/2/streams/symbol/{ticker}.json")["messages"]
    tag = [((x.get("entities") or {}).get("sentiment") or {}).get("basic") for x in ms]
    return {"n": len(ms), "bull": tag.count("Bullish"), "bear": tag.count("Bearish"), "from": min(x["created_at"] for x in ms) if ms else None}


def collect_voices():
    now, out, fail, cfail, crowds = now_kst(), [], [], [], {}
    for name, group, q, tickers in staffing.WATCHLIST:
        if len(fail) >= 3 and not out:  # 첫 세 사람이 모두 막히면 그 서버가 쉬어야 하는 때다. 더 두드리지 않고 다음 갱신에 다시 간다
            break
        try:
            items = []
            for it in _rss(q, tries=1 if fail and not out else 3).iter("item"):
                title = it.findtext("title") or ""
                at = email.utils.parsedate_to_datetime(it.findtext("pubDate")).astimezone(KST)
                if now - at > dt.timedelta(days=2):
                    continue
                tp, tone = classify(title.rsplit(" - ", 1)[0])
                items.append({"at": at.isoformat(timespec="minutes"), "source": it.findtext("source") or "", "url": it.findtext("link"), "topics": tp, "tone": tone})
            items.sort(key=lambda x: x["at"], reverse=True)
            cnt = {}
            for x in items:
                for t in x["topics"]:
                    cnt[t] = cnt.get(t, 0) + 1
            top = sorted((t for t in cnt if t != "기타"), key=lambda t: -cnt[t])[:4]
            n = len(items)
            out.append({"name": name, "group": group, "tickers": tickers, "n": n,
                        "topics": [{"topic": t, "n": cnt[t], "share": round(cnt[t] / n * 100)} for t in top],
                        "tone": round(sum((x["tone"] > 0) - (x["tone"] < 0) for x in items) / n, 2) if n else 0,
                        "links": [x for x in items if x["topics"] != ["기타"]][:5]})
            try:  # 커뮤니티가 막혀도 보도 수집은 그대로 남는다
                c = community(q, now)
                if c:
                    out[-1]["community"] = c
                    cfail += c.pop("fail")
            except Exception as e:
                cfail.append(f"{name}: {str(e)[:100]}")
            for t in tickers:
                if t not in crowds:
                    try:
                        crowds[t] = crowd(t)
                    except Exception:
                        crowds[t] = None  # 그곳에 없는 종목(비상장 등)
        except Exception as e:
            fail.append({"ticker": name, "error": str(e)[:120]})
        time.sleep(2.5)
    if not out:
        raise RuntimeError(f"상대 서버가 혼잡해 이번에는 받지 못함. 앞서 받은 자료를 그대로 씀: {fail[0]['error']}")
    write_json(DATA / "voices" / f"{now.date().isoformat()}.json", {"at": now.isoformat(timespec="minutes"), "people": out, "fail": fail, "crowd": {t: c for t, c in crowds.items() if c}})
    return {"ok": [x["name"] for x in out], "fail": fail, "at": now.isoformat(timespec="seconds"),
            "community": {"ok": sum("community" in x for x in out), "posts": sum(x.get("community", {}).get("n", 0) for x in out), "crowd": sum(bool(c) for c in crowds.values()), "fail": cfail[:5]}}


def voices():
    """가장 최근 수집분과 그 전날 수집분(없으면 None)."""
    fs = sorted((DATA / "voices").glob("*.json"))
    return (read_json(fs[-1]) if fs else None), (read_json(fs[-2]) if len(fs) > 1 else None)


if __name__ == "__main__":
    print(collect_macro())
    print(collect_voices())


# ---------- 날씨 (Open-Meteo, 키 불필요) ----------
# 서울 본사와 해외 지사 도시. 지나간 시각의 관측·분석값만 화면에 쓴다(앞으로의 예보는 싣지 않는다)
CITIES = {"SEL": (37.57, 126.98, "Asia/Seoul"), "LON": (51.51, -0.09, "Europe/London"), "SIN": (1.28, 103.85, "Asia/Singapore"),
          "PAR": (48.87, 2.33, "Europe/Paris"), "NYC": (40.71, -74.01, "America/New_York"), "FRA": (50.11, 8.68, "Europe/Berlin"),
          "HCM": (10.78, 106.70, "Asia/Ho_Chi_Minh"), "SHA": (31.24, 121.50, "Asia/Shanghai"), "TYO": (35.68, 139.77, "Asia/Tokyo"), "HKG": (22.28, 114.16, "Asia/Hong_Kong"),
          "MUM": (18.93, 72.83, "Asia/Kolkata"), "DXB": (25.20, 55.27, "Asia/Dubai"), "MOW": (55.75, 37.62, "Europe/Moscow"),
          "SFO": (37.79, -122.40, "America/Los_Angeles")}


def collect_weather():
    import json
    ids = list(CITIES)
    q = urllib.parse.urlencode({"latitude": ",".join(str(CITIES[k][0]) for k in ids), "longitude": ",".join(str(CITIES[k][1]) for k in ids),
                                "hourly": "temperature_2m,weather_code,precipitation,cloud_cover,wind_speed_10m", "past_days": 1, "forecast_days": 1, "timezone": "Asia/Seoul"})
    req = urllib.request.Request(f"https://api.open-meteo.com/v1/forecast?{q}", headers={"User-Agent": "AURUM research bot"})
    def get():
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)
    res = patient(get, 3, 5)
    res = res if isinstance(res, list) else [res]
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%dT%H:00")
    out = {"source": "Open-Meteo (https://open-meteo.com/)", "fetched_at": now, "cities": {}}
    for k, x in zip(ids, res):
        hrs = x["hourly"]
        keep = [i for i, t in enumerate(hrs["time"]) if t <= now]  # 지나간 시각만
        out["cities"][k] = {f: [hrs[f][i] for i in keep] for f in ("time", "temperature_2m", "weather_code", "precipitation", "cloud_cover", "wind_speed_10m")}
    write_json(DATA / "raw" / "weather.json", out)
    return len(out["cities"])
