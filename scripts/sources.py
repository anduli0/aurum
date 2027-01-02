"""담당자가 스스로 고르는 자료 출처. 출처는 정해 두지 않는다.

- 목록(CATALOG)에는 열쇠 없이 바로 읽을 수 있는 공신력 있는 기관 자료가 있다. 종목 담당자가 자기 데스크, 관심사, 성격에 따라 무엇을 볼지 고르고 이유를 남긴다.
- 직원 에이전트는 목록 밖의 자료도 웹에서 직접 찾아 쓴다: data/sources/decide/<티커>.json
  {"pick": ["fred", ...], "web": [{"name": "자료 이름", "publisher": "낸 곳", "url": "https://...", "fact": "그 자료에서 읽은 사실 한 문장", "why": "고른 이유"}]}
  웹 자료는 원문을 다시 열어 fact 의 숫자가 실제로 있는지 대조하고, 맞지 않으면 버린다.
- SEC EDGAR 는 연락처를 밝힌 요청만 받는다. GitHub Secrets 의 SEC_CONTACT 가 있을 때만 연결하고, 없으면 미연동으로 둔다.
기록: data/raw/sources/<티커>.json"""
import csv
import datetime as dt
import html
import io
import ipaddress
import json
import os
import pathlib
import re
import shutil
import socket
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request

from common import COMPANY, DATA, now_kst, read_json, write_json

ROOT, DECIDE = DATA / "raw" / "sources", DATA / "sources" / "decide"
UA = {"User-Agent": "AURUM-research/1.0 (+https://github.com/anduli0/aurum)", "Accept-Encoding": "identity"}
MAX_PER_RUN = 4  # 5분 실행이 늦어지지 않게 나눠 받는다
# 데스크마다 먼저 닿는 경제지표 (FRED 계열 번호, 이름, 단위). 담당자가 이 가운데 하나를 골라 본다
FRED = {"bigtech": [("DGS10", "미국 10년 국채 금리", "%"), ("NASDAQCOM", "나스닥 종합지수", ""), ("T10YIE", "미국 10년 기대 인플레이션", "%")],
        "growth": [("BAMLH0A0HYM2", "미국 하이일드 회사채 가산금리", "%"), ("VIXCLS", "변동성 지수(VIX)", ""), ("DFII10", "미국 10년 실질금리", "%")],
        "semi": [("IPG3344S", "미국 반도체·전자부품 산업생산지수", ""), ("PCU334413334413", "미국 반도체 생산자물가지수", ""), ("DTWEXBGS", "달러 실효환율지수", "")],
        "consumer": [("RSAFS", "미국 소매판매(백만 달러)", ""), ("UMCSENT", "미시간대 소비자심리지수", ""), ("PCE", "미국 개인소비지출(십억 달러)", "")],
        "health": [("CPIMEDSL", "미국 의료비 물가지수", ""), ("PCU325412325412", "미국 의약품 생산자물가지수", ""), ("DGS10", "미국 10년 국채 금리", "%")]}
FRED_EU = [("DEXUSEU", "유로당 달러 환율", "달러"), ("CP0000EZ19M086NEST", "유로존 소비자물가지수", ""), ("IRLTLT01EZM156N", "유로존 10년 국채 금리", "%")]
TERM = {"semi": ("semiconductor export controls", "반도체 수출통제"), "bigtech": ("artificial intelligence digital platforms", "인공지능·디지털 플랫폼"), "growth": ("artificial intelligence safety", "인공지능 안전"),
        "consumer": ("tariff imported consumer goods", "소비재 관세"), "health": ("prescription drug pricing", "처방약 가격")}
SPONSOR = {"PFE": "Pfizer", "JNJ": "Janssen", "LLY": "Eli Lilly and Company"}

# 사업 담당이 늘 보는 것: 그 회사의 대표 제품(영문 위키백과 문서 이름, 우리말 이름. 문서 이름이 바뀌었으면 새 이름|옛 이름)과 앱(앱스토어 번호, 이름)
PRODUCT = {"AAPL": ("IPhone", "아이폰"), "AMZN": ("Amazon_Prime", "아마존 프라임"), "META": ("Instagram", "인스타그램"), "GOOG": ("Google_Gemini", "구글 제미나이"), "MSFT": ("Microsoft_Copilot", "마이크로소프트 코파일럿"), "NVDA": ("Nvidia_RTX", "엔비디아 RTX"),
           "AMD": ("Ryzen", "라이젠"), "INTC": ("Intel_Core", "인텔 코어"), "MU": ("High_Bandwidth_Memory", "고대역폭 메모리(HBM)"), "TSM": ("TSMC", "TSMC"), "ALAB": ("Astera_Labs", "아스테라랩스"), "ANT": ("Claude_(AI)|Claude_(language_model)", "클로드"),
           "PLTR": ("Palantir|Palantir_Technologies", "팔란티어"), "SPCX": ("Starlink", "스타링크"), "TSLA": ("Tesla_Model_Y", "모델 Y"), "KR": ("Kroger", "크로거"), "COST": ("Costco", "코스트코"), "MC": ("Louis_Vuitton", "루이 비통"), "KER": ("Gucci", "구찌"),
           "OR": ("L'Oréal", "로레알"), "PFE": ("Apixaban", "엘리퀴스(아픽사반)"), "JNJ": ("Daratumumab", "다잘렉스(다라투무맙)"), "LLY": ("Tirzepatide", "마운자로(티르제파타이드)")}
APP = {"AAPL": (1174078549, "애플 TV"), "AMZN": (297606951, "아마존 쇼핑"), "META": (389801252, "인스타그램"), "GOOG": (6477489729, "구글 제미나이"), "MSFT": (541164041, "마이크로소프트 코파일럿"), "ANT": (6473753684, "클로드"), "TSLA": (582007913, "테슬라"),
       "SPCX": (1537177988, "스타링크"), "KR": (403901186, "크로거"), "COST": (535509415, "코스트코"), "MC": (393328150, "세포라")}


def get(url, limit=3_000_000, headers=None):
    with urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **(headers or {})}), timeout=20) as r:
        return r.read(limit).decode("utf-8", "replace")


def _fred(sid, name, unit):
    rows = [r for r in csv.reader(io.StringIO(get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={now_kst().year - 3}-01-01")))][1:]  # 늦게 나오는 통계도 있어 넉넉히 받는다
    v = [(d, float(x)) for d, x in rows if x not in ("", ".")]
    (d0, a), (d1, b) = v[-2], v[-1]
    n = lambda x: f"{x:,.0f}" if abs(x) >= 1000 else f"{x:,.2f}"
    return f"{name}: {d1} 기준 {n(b)}{unit}, 그 전({d0})에는 {n(a)}{unit}였다.", f"https://fred.stlouisfed.org/series/{sid}"


def fred(s):
    L = FRED[s["desk"]]
    return _fred(*L[(sum(map(ord, s["ticker"])) + now_kst().toordinal()) % len(L)])  # 날마다 다른 지표를 본다


def fred_eu(s):
    return _fred(*FRED_EU[(sum(map(ord, s["ticker"])) + now_kst().toordinal()) % len(FRED_EU)])


def _daily(name, make):
    """하루에 한 번만 받아 두고 모든 종목이 같이 쓰는 자료."""
    p = ROOT / "_daily" / f"{name}.json"
    d = read_json(p)
    if not d or d["day"] != now_kst().date().isoformat():
        d = {"day": now_kst().date().isoformat(), "v": make()}
        write_json(p, d)
    return d["v"]


def treasury(s):
    def make():
        rows = []
        for y in (now_kst().year, now_kst().year - 1):  # 연초에는 올해 표가 아직 없다
            try:
                rows = [r for r in csv.reader(io.StringIO(get(f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&_format=csv")))]
            except urllib.error.HTTPError:
                continue
            if len(rows) >= 2:
                break
        h, last = rows[0], rows[1]
        return {"date": last[0], "y2": float(last[h.index("2 Yr")]), "y10": float(last[h.index("10 Yr")]), "m3": float(last[h.index("3 Mo")])}
    v = _daily("treasury", make)
    gap = v["y10"] - v["y2"]
    return (f"미국 국채 금리는 {v['date']} 기준 2년 {v['y2']:.2f}%, 10년 {v['y10']:.2f}%다. 10년에서 2년을 뺀 차이는 {gap:+.2f}%p로, {'긴 금리가 더 높다' if gap > 0 else '짧은 금리가 더 높다(금리 역전)'}.",
            "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve")


def bls(s):
    def make():
        out = {}
        for sid, k in (("CUUR0000SA0", "cpi"), ("LNS14000000", "un")):
            d = json.loads(get(f"https://api.bls.gov/publicAPI/v1/timeseries/data/{sid}"))["Results"]["series"][0]["data"]
            d = [x for x in d if x["period"].startswith("M") and x["period"] != "M13" and x["value"] not in ("-", "")]
            out[k] = [[x["year"], x["periodName"], float(x["value"])] for x in d[:14]]
        return out
    v = _daily("bls", make)
    c, u = v["cpi"], v["un"]
    yoy = next(((c[0][2] / x[2] - 1) * 100 for x in c[1:] if x[1] == c[0][1] and int(x[0]) == int(c[0][0]) - 1), None)
    mon = {"January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6, "July": 7, "August": 8, "September": 9, "October": 10, "November": 11, "December": 12}
    return ((f"미국 소비자물가는 {c[0][0]}년 {mon[c[0][1]]}월에 1년 전보다 {yoy:.1f}% 올랐다. " if yoy is not None else "") + f"실업률은 {u[0][0]}년 {mon[u[0][1]]}월 {u[0][2]:.1f}%다.",
            "https://www.bls.gov/cpi/")


def fedspeech(days=14):
    """연준 누리집에 실린 최근 연설. [{date, who, title, url}] 누가 어떤 제목으로 말했는지까지만 안다."""
    def make():
        import xml.etree.ElementTree as ET
        import email.utils
        out = []
        for x in ET.fromstring(get("https://www.federalreserve.gov/feeds/speeches.xml").lstrip("\ufeff")).iter("item"):
            who, _, title = (x.findtext("title") or "").partition(", ")
            out.append({"date": email.utils.parsedate_to_datetime(x.findtext("pubDate").strip()).date().isoformat(), "who": who, "title": title.strip(), "url": (x.findtext("link") or "").strip()})
        return sorted(out, key=lambda x: x["date"], reverse=True)
    try:
        since = (now_kst().date() - dt.timedelta(days=days)).isoformat()
        return [x for x in _daily("fedspeech", make) if x["date"] >= since and x["url"].startswith("https://www.federalreserve.gov/")]
    except Exception:
        return []


def fedpress(s):
    def make():
        import xml.etree.ElementTree as ET
        import email.utils
        it = ET.fromstring(get("https://www.federalreserve.gov/feeds/press_all.xml").lstrip("\ufeff")).iter("item")
        return sorted((email.utils.parsedate_to_datetime(x.findtext("pubDate")).date().isoformat() for x in it), reverse=True)
    D = _daily("fedpress", make)
    since = (now_kst().date() - dt.timedelta(days=30)).isoformat()
    n = sum(d >= since for d in D)
    return f"연준이 최근 30일 동안 낸 보도자료는 {n}건이고, 가장 최근 것은 {D[0]}자다.", "https://www.federalreserve.gov/newsevents/pressreleases.htm"


def fedreg(s):
    term, ko = TERM[s["desk"]]
    since = (now_kst().date() - dt.timedelta(days=60)).isoformat()
    q = urllib.parse.urlencode({"conditions[term]": term, "conditions[publication_date][gte]": since, "order": "newest", "per_page": 1})
    j = json.loads(get("https://www.federalregister.gov/api/v1/documents.json?" + q))
    n, last = j.get("count", 0), (j.get("results") or [None])[0]
    if not last:
        return f"최근 60일 미국 연방관보에 {ko} 관련 문서는 없다.", "https://www.federalregister.gov/"
    return f"최근 60일 미국 연방관보에 {ko} 관련 문서가 {n}건 실렸다. 가장 최근 것은 {last['publication_date']}자다.", last["html_url"]


def finra(s):
    """하루 공매도 거래 비중. 공매도 잔고가 아니라 그날 거래량 가운데 공매도로 나온 몫이다."""
    d = now_kst().date()
    for _ in range(7):
        d -= dt.timedelta(days=1)
        if d.weekday() >= 5:
            continue
        p = ROOT / "_finra" / f"{d.isoformat()}.json"
        T = read_json(p)
        if not T:
            try:
                txt = get(f"https://cdn.finra.org/equity/regsho/daily/CNMSshvol{d:%Y%m%d}.txt")
            except Exception:
                continue
            want = {x["ticker"] for x in read_json(COMPANY / "universe.json")["stocks"]}
            T = {r[1]: [float(r[2]), float(r[4])] for r in (x.strip().split("|") for x in txt.splitlines()) if len(r) > 4 and r[1] in want}
            for old in (ROOT / "_finra").glob("*.json") if (ROOT / "_finra").exists() else []:
                old.unlink()
            write_json(p, T)
        if s["ticker"] in T:
            a, b = T[s["ticker"]]
            return f"{d.month}월 {d.day}일 장외·시설 거래 가운데 공매도로 나온 몫은 {a / b * 100:.1f}%다.", "https://www.finra.org/finra-data/browse-catalog/short-sale-volume-data"
        return None
    return None


def clinical(s):
    sp = SPONSOR[s["ticker"]]
    j = json.loads(get("https://clinicaltrials.gov/api/v2/studies?" + urllib.parse.urlencode({"query.lead": sp, "filter.overallStatus": "RECRUITING", "countTotal": "true", "pageSize": 1, "fields": "NCTId"})))
    return f"지금 참가자를 모집 중인 {s['name']} 주관 임상시험은 {j['totalCount']}건이다.", "https://clinicaltrials.gov/search?" + urllib.parse.urlencode({"lead": sp, "aggFilters": "status:rec"})


def openfda(s):
    y = now_kst().year
    q = f'recalling_firm:"{SPONSOR[s["ticker"]].split(" and ")[0]}" AND report_date:[{y - 1}0101 TO {y}1231]'
    try:
        n = json.loads(get("https://api.fda.gov/drug/enforcement.json?" + urllib.parse.urlencode({"search": q, "limit": 1})))["meta"]["results"]["total"]
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        n = 0
    return f"{y - 1}년부터 지금까지 FDA에 등록된 의약품 회수는 {n}건이다.", "https://www.accessdata.fda.gov/scripts/ires/index.cfm"


def interest(s):
    """제품에 대한 사람들의 관심: 위키백과 문서를 본 횟수를 한 해 전 같은 4주와 견준다 (연말연시 같은 철의 영향을 뺀다). 산 사람의 수가 아니다.
    위키백과를 보는 사람 자체가 늘고 주는 몫이 커서, 담당 종목들의 가운데 값과 견준 차이로 읽는다."""
    d1 = now_kst().date() - dt.timedelta(days=2)
    p = ROOT / "_interest" / f"{d1.isoformat()}.json"
    T = read_json(p)
    if not T:
        T = {}
        try:  # 그사이 이름이 바뀐 문서는 조회가 새 이름으로 옮겨 가 크게 준 것처럼 보인다: PRODUCT 에 새 이름을 적을 때까지 뺀다
            moved = {x["from"].replace(" ", "_") for x in json.loads(get("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "format": "json", "redirects": 1, "titles": "|".join(v[0].split("|")[0] for v in PRODUCT.values())})))["query"].get("redirects", [])}
        except Exception:
            return None
        for k, (art, _) in PRODUCT.items():
            V = {}
            try:
                for title in [] if art.split("|")[0] in moved else art.split("|"):
                    for x in json.loads(get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{urllib.parse.quote(title, safe='')}/daily/{d1 - dt.timedelta(days=391):%Y%m%d}/{d1:%Y%m%d}"))["items"]:
                        V[x["timestamp"][:8]] = V.get(x["timestamp"][:8], 0) + x["views"]
            except Exception:
                continue
            a, b = ([V[x] for x in (f"{d0 - dt.timedelta(days=n):%Y%m%d}" for n in range(28)) if x in V] for d0 in (d1, d1 - dt.timedelta(days=364)))
            if len(a) > 24 and len(b) > 24:
                T[k] = [sum(a), sum(b)]
        if len(T) < 12:  # 견줄 종목이 모자라면 적어 두지 않고 다음에 다시 받는다
            return None
        for old in (ROOT / "_interest").glob("*.json") if (ROOT / "_interest").exists() else []:
            old.unlink()
        write_json(p, T)
    if s["ticker"] not in T:
        return None
    (art, ko), (a, b) = PRODUCT[s["ticker"]], T[s["ticker"]]
    G = {k: round((x / y - 1) * 100) for k, (x, y) in T.items()}
    g, mid = G[s["ticker"]], sorted(G.values())[len(G) // 2]
    rel = f"{abs(g - mid)}%p {'높다' if g > mid else '낮다'}" if abs(g - mid) >= 8 else "비슷하다"
    return f"영문 위키백과의 {ko} 문서를 최근 4주 동안 본 횟수는 {a:,}회로, 한 해 전 같은 4주{f"보다 {abs(g)}% " + ("많다" if g > 0 else "적다") if g else "와 같다"}. 담당 {len(G)}종목의 가운데 값은 {mid:+d}%였다. 이 제품의 관심은 다른 종목{"과" if rel == "비슷하다" else "보다"} {rel}.", f"https://en.wikipedia.org/wiki/{urllib.parse.quote(art.split('|')[0])}"


def ratings(s):
    """쓰는 사람의 평가: 미국 앱스토어의 별점과 평가 수"""
    i, ko = APP[s["ticker"]]
    r = json.loads(get(f"https://itunes.apple.com/lookup?id={i}&country=us"))["results"]
    if not r or not r[0].get("userRatingCount"):
        return None
    return f"미국 앱스토어에서 {ko} 앱의 평점은 5점 만점에 {r[0]['averageUserRating']:.1f}점, 평가한 사람은 {r[0]['userRatingCount']:,}명이다.", f"https://apps.apple.com/us/app/id{i}"


def sec(s):
    h = {"User-Agent": f"AURUM research {os.environ['SEC_CONTACT']}"}
    M = read_json(ROOT / "_cik.json")
    if not M:
        M = {x["ticker"]: x["cik_str"] for x in json.loads(get("https://www.sec.gov/files/company_tickers.json", headers=h)).values()}
        write_json(ROOT / "_cik.json", {x["ticker"]: M[x["ticker"]] for x in read_json(COMPANY / "universe.json")["stocks"] if x["ticker"] in M})
    cik = M.get(s["ticker"])
    if not cik:
        return None
    r = json.loads(get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", 12_000_000, h))["filings"]["recent"]
    since = (now_kst().date() - dt.timedelta(days=90)).isoformat()
    F = [f for f, d in zip(r["form"], r["filingDate"]) if d >= since]
    last = next(((f, d) for f, d in zip(r["form"], r["filingDate"]) if f in ("10-K", "10-Q", "8-K", "20-F", "6-K")), None)
    return (f"최근 90일 SEC 공시는 {len(F)}건이고, 그 가운데 내부자 거래 신고(Form 4)가 {F.count('4')}건이다." + (f" 가장 최근 주요 공시는 {last[1]}자 {last[0]}다." if last else ""),
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}")


# id: (자료 이름, 낸 곳, 무엇을 보려고, 읽는 함수, 쓸 수 있는 종목인가, 어떤 관심사에 맞는가)
CATALOG = {
    "sec": ("EDGAR 공시", "미국 증권거래위원회(SEC)", "회사가 직접 낸 공시와 내부자 거래 신고", sec, lambda s: s["market"] == "US" and bool(os.environ.get("SEC_CONTACT")), "fin"),
    "fred": ("FRED 경제통계", "세인트루이스 연방준비은행", "이 업종에 먼저 닿는 경제지표", fred, lambda s: s["desk"] in FRED, "macro"),
    "fred_eu": ("FRED 유로존 통계", "세인트루이스 연방준비은행", "유로로 버는 회사에 닿는 환율과 물가", fred_eu, lambda s: s["market"] == "PA", "macro"),
    "treasury": ("국채 수익률 곡선", "미국 재무부", "할인율과 경기 신호", treasury, lambda s: True, "macro"),
    "bls": ("소비자물가와 고용", "미국 노동통계국(BLS)", "소비 여력과 금리 방향", bls, lambda s: True, "macro"),
    "fedpress": ("연준 보도자료", "미국 연방준비제도", "정책과 감독의 움직임", fedpress, lambda s: s["market"] == "US", "risk"),
    "fedreg": ("연방관보", "미국 연방정부", "아직 가격에 덜 비친 규제 변화", fedreg, lambda s: s["desk"] in TERM, "biz"),
    "finra": ("일별 공매도 거래량", "미국 금융산업규제국(FINRA)", "하락에 거는 거래가 늘었는지", finra, lambda s: s["market"] == "US", "risk"),
    "clinical": ("ClinicalTrials.gov", "미국 국립보건원(NIH)", "다음 약이 어디까지 왔는지", clinical, lambda s: s["ticker"] in SPONSOR, "biz"),
    "interest": ("제품 관심도", "위키미디어 재단 조회 통계", "사람들이 이 제품을 전보다 더 찾아보는지", interest, lambda s: s["ticker"] in PRODUCT, "biz"),
    "ratings": ("앱 평점", "애플 앱스토어", "쓰는 사람이 만족하는지", ratings, lambda s: s["ticker"] in APP, "biz"),
    "openfda": ("의약품 회수 기록", "미국 식품의약국(FDA)", "품질 문제로 돈이 새는 곳이 있는지", openfda, lambda s: s["ticker"] in SPONSOR, "risk"),
}
MORE = {"호기심 많음", "분석적", "꼼꼼함", "완벽주의", "끈질김", "모범생"}


def choose(s, p):
    """담당자 p 가 이 종목에 볼 자료를 고른다. 관심사가 맞는 것부터, 꼼꼼하고 호기심 많은 사람일수록 여러 곳을 본다."""
    d = read_json(DECIDE / f"{s['ticker']}.json") or {}
    can = [k for k, v in CATALOG.items() if v[4](s)]
    own = [k for k in d.get("pick", []) if k in can]
    if own:
        return own, "agent"
    t = p.get("tendency") or {}
    like = {"fin": 1.0 if "_fin" in p["id"] else .5, "biz": 1.0 if "_biz" in p["id"] else .6, "risk": .4 + (1 - t.get("risk", .5)) * .7, "macro": .5 + t.get("trend", 0) * .3}
    order = sorted(can, key=lambda k: (-like[CATALOG[k][5]] - (sum(map(ord, p["id"] + k)) % 10) / 50, k))
    return order[: 3 + sum(x in MORE for x in p.get("personality", []))], "self"


def _open_public(url):
    """웹 자료를 연다. https 이고 공개 주소일 때만. 다른 곳으로 넘기면 그 주소도 같은 검사를 거친다."""
    def ok(u):
        h = urllib.parse.urlparse(u)
        if h.scheme != "https" or not h.hostname or h.port not in (None, 443):
            return False
        return all(ipaddress.ip_address(a[4][0]).is_global for a in socket.getaddrinfo(h.hostname, 443))

    class Same(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if not ok(newurl):
                raise ValueError("공개 주소가 아닌 곳으로 넘어감")
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    if not ok(url):
        raise ValueError("공개 https 주소가 아님")
    with urllib.request.build_opener(Same).open(urllib.request.Request(url, headers=UA), timeout=20) as r:
        b = r.read(3_000_000)
        if b[:5] != b"%PDF-":
            return b.decode("utf-8", "replace")
        b += r.read(40_000_000)
    if not shutil.which("pdftotext"):
        raise ValueError("PDF 를 읽는 도구(pdftotext)가 없음")
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "a.pdf"
        p.write_bytes(b)
        return html.escape(subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(p), "-"], capture_output=True, timeout=60, check=True).stdout.decode("utf-8", "replace"))


def numbers(t):
    return {x.replace(",", "").rstrip(".") for x in re.findall(r"\d[\d,]*\.?\d*", t)}


def verify(w):
    """에이전트가 찾아온 웹 자료를 원문과 대조한다. 통과하면 정리한 자료를, 아니면 이유를 돌려준다."""
    if not isinstance(w, dict) or not all(str(w.get(k, "")).strip() for k in ("name", "publisher", "url", "fact")):
        return None, "형식이 맞지 않음"
    import newsroom
    if newsroom.grade("", str(w["url"])) == "옮김":
        return None, "남의 글을 옮긴 곳"
    fact = str(w["fact"])[:300]
    try:
        page = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", _open_public(str(w["url"])))))
    except Exception as e:
        return None, f"원문을 열지 못함: {str(e)[:80]}"
    miss = numbers(fact) - numbers(page)
    if not numbers(fact) or miss:
        return None, f"원문에 없는 숫자 {sorted(miss)}" if miss else "대조할 숫자가 없음"
    return {"id": "web", "name": str(w["name"])[:60], "publisher": str(w["publisher"])[:60], "fact": fact, "url": str(w["url"]), "why": str(w.get("why", ""))[:120]}, None


def collect(stocks):
    now, S = now_kst(), {x["id"]: x for x in read_json(COMPANY / "roster.json")["staff"]}
    at = lambda s: (read_json(ROOT / f"{s['ticker']}.json") or {}).get("at", "")
    due = lambda s: at(s) < (now - dt.timedelta(hours=20)).isoformat(timespec="minutes") or ((DECIDE / f"{s['ticker']}.json").exists() and (read_json(DECIDE / f"{s['ticker']}.json") or {}) != (read_json(ROOT / f"{s['ticker']}.json") or {}).get("decision", {}))
    ok = []
    for s in sorted(filter(due, stocks), key=at)[:MAX_PER_RUN]:
        # 날마다 다른 담당자가 자료를 찾는다: 재무 담당과 사업 담당이 번갈아
        p = S.get(s["team"][1 + now.toordinal() % 2])
        if not p:
            continue
        ids, how = choose(s, p)
        got, miss = [], []
        ids = list(ids) + [k for k in ("interest", "ratings") if k not in ids and CATALOG[k][4](s)]  # 소비자 쪽은 누가 당번이든 늘 본다
        for k in ids:
            name, pub, why, fn, *_ = CATALOG[k]
            try:
                x = fn(s)
                if x:
                    got.append({"id": k, "name": name, "publisher": pub, "fact": x[0], "url": x[1], "why": why})
            except Exception as e:  # 못 읽은 자료는 못 읽었다고 남긴다
                miss.append({"id": k, "name": name, "error": str(e)[:100]})
        d = read_json(DECIDE / f"{s['ticker']}.json") or {}
        for w in d.get("web", [])[:5]:
            x, err = verify(w)
            if x:
                got.append(x)
            else:
                miss.append({"id": "web", "name": str((w or {}).get("name", ""))[:60] if isinstance(w, dict) else "", "error": err})
        write_json(ROOT / f"{s['ticker']}.json", {"at": now.isoformat(timespec="minutes"), "by": p["id"], "how": how, "got": got, "miss": miss, "decision": d})
        ok.append(s["ticker"])
    return {"ok": ok}


def load(ticker):
    return (read_json(ROOT / f"{ticker}.json") or {}).get("got", [])


def linked():
    """상태 화면에 적을 연결 목록."""
    seen = {}
    for p in ROOT.glob("*.json") if ROOT.exists() else []:
        if p.name[0] != "_":
            d = read_json(p)
            for x in d["got"]:
                k = (x["name"], x["publisher"])
                seen[k] = max(seen.get(k, ""), d["at"])
    return seen
