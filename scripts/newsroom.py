"""회사와 규제기관이 직접 낸 발표 목록. 사업 담당이 옮겨 쓴 기사가 아니라 원문에서 시작하게 한다 (오너 지시 2027-01-02).

- 회사 누리집의 발표실, 투자자 페이지, 회사가 쓰는 보도자료 배포망, 임상시험 등록처, 리콜 기록을 몇 시간마다 읽어 날짜, 제목, 주소만 적는다. 본문은 저장하지 않는다.
- 누리집이 자동 열람을 막은 곳(테슬라, 화이자 등)은 막힌 것을 돌아가지 않는다. 발표가 나왔다는 사실과 제목만 공시 알림으로 받고(body=False), 내용은 담당자가 열리는 원문을 찾아 읽는다.
- 쓰임: 어느 종목을 먼저 조사할지(business.todo), 출처가 원문인지(grade), 자료철의 공시 항목(evidence.build)
기록: data/raw/sources/_news/<티커>.json. 보기: python scripts/newsroom.py <티커>"""
import datetime as dt
import email.utils
import html
import json
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET

import sources
from common import COMPANY, now_kst, read_json, write_json

ROOT = sources.ROOT / "_news"
MAX_PER_RUN, HOURS, KEEP = 4, 5, 40
TITAN = "https://www.stocktitan.net/rss/news/"
# 티커: [(낸 곳, 목록 주소, 목록이 누리집 화면일 때 글 주소의 모양)]
FEED = {
    "AAPL": [("애플", "https://www.apple.com/newsroom/rss-feed.rss")],
    "MSFT": [("마이크로소프트", "https://blogs.microsoft.com/feed/"), ("마이크로소프트 애저", "https://azure.microsoft.com/en-us/blog/feed/")],
    "GOOG": [("알파벳", "https://abc.xyz/rss/pressrelease.aspx"), ("구글", "https://blog.google/rss/")],
    "META": [("메타", "https://investor.atmeta.com/rss/pressrelease.aspx"), ("메타", "https://about.fb.com/news/feed/")],
    "AMZN": [("아마존", "https://ir.aboutamazon.com/rss/pressrelease.aspx"), ("아마존", "https://www.aboutamazon.com/rss")],
    "NVDA": [("엔비디아", "https://nvidianews.nvidia.com/cats/press_release.xml")],
    "AMD": [("AMD", "https://ir.amd.com/news-events/press-releases/rss")],
    "INTC": [("인텔", "https://www.intc.com/news-events/press-releases/rss")],
    "MU": [("마이크론", "https://investors.micron.com/rss/pressrelease.aspx")],
    "TSM": [("TSMC", "https://pr.tsmc.com/english/latest-news", r"/english/news/\d+")],
    "ALAB": [("아스테라랩스", "https://www.asteralabs.com/feed/"), ("아스테라랩스", TITAN + "ALAB")],
    "ANT": [("앤트로픽", "https://www.anthropic.com/news", r"/news/[a-z0-9]+-[a-z0-9-]+")],
    "PLTR": [("팔란티어", "https://palantir2020ipo.q4web.com/rss/pressrelease.aspx")],
    "SPCX": [("스페이스X", "https://ir.spacex.com/rss/pressrelease.aspx")],
    "TSLA": [("테슬라", TITAN + "TSLA")],
    "KR": [("크로거", "https://ir.kroger.com/rss/pressrelease.aspx")],
    "COST": [("코스트코", "https://investor.costco.com/rss/pressrelease.aspx")],
    "MC": [("LVMH", "https://mfn.se/all/a/lvmh", r'/one/a/[^"]*lvmh[^"]*'), ("크리스챤 디올(LVMH 지배회사)", "https://mfn.se/all/a/christian-dior", r'/one/a/[^"]*christian-dior[^"]*')],
    "KER": [("케링", "https://mfn.se/all/a/kering", r'/one/a/[^"]*kering[^"]*')],
    "OR": [("로레알", "https://www.loreal-finance.com/eng/news", r'[^"]*/eng/press-release/[^"]+')],
    "PFE": [("화이자", TITAN + "PFE")],
    "JNJ": [("존슨앤드존슨", "https://www.investor.jnj.com/rss/pressrelease.aspx")],
    "LLY": [("일라이 릴리", "https://www.prnewswire.com/news/eli-lilly-and-company/", r'/news-releases/[^"]+\.html')],
}
HOME = {"AAPL": "apple.com", "MSFT": "microsoft.com github.blog", "GOOG": "abc.xyz blog.google google.com googleblog.com waymo.com", "META": "atmeta.com fb.com meta.com", "AMZN": "aboutamazon.com amazon.com amazon.science", "NVDA": "nvidia.com", "AMD": "amd.com",
        "INTC": "intc.com intel.com", "MU": "micron.com", "TSM": "tsmc.com", "ALAB": "asteralabs.com", "ANT": "anthropic.com claude.com", "PLTR": "palantir.com palantir2020ipo.q4web.com", "SPCX": "spacex.com starlink.com x.ai", "TSLA": "tesla.com", "KR": "kroger.com", "COST": "costco.com", "MC": "lvmh.com",
        "KER": "kering.com", "OR": "loreal.com loreal-finance.com", "PFE": "pfizer.com", "JNJ": "jnj.com", "LLY": "lilly.com"}
WIRE = "prnewswire.com businesswire.com globenewswire.com mfn.se q4cdn.com"  # 회사가 쓴 발표문을 그대로 싣는 곳
OFFICE = "gov europa.eu gov.uk who.int oecd.org imf.org"
COPY = ("finviz.com webull.com tradingkey.com financialcontent.com fool.com zacks.com stocktitan.net devdiscourse.com investing.com seekingalpha.com benzinga.com marketbeat.com gurufocus.com simplywall.st stockanalysis.com "
        "msn.com aol.com moomoo.com tipranks.com 247wallst.com insidermonkey.com barchart.com ainvest.com streetinsider.com marketscreener.com nasdaq.com finance.yahoo.com kavout.com")  # 남의 글을 옮기거나 간추린 곳
SKIP = re.compile(r"share transactions|voting rights|droits|actions propres|conference call|to (?:present|participate|speak) at|webcast|savings offer", re.I)
MON = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
_M = "(" + "|".join(MON) + ")[a-z]*"


def _host(url, names):
    h = (urllib.parse.urlparse(url).hostname or "").lower()
    return any(h == d or h.endswith("." + d) for d in names.split())


def grade(t, url):
    """출처의 결: 원문(그 회사나 당국이 직접 낸 것) / 보도(직접 취재하거나 조사한 곳) / 옮김(남의 글을 옮기거나 간추린 곳)"""
    return "원문" if _host(url, " ".join((HOME.get(t, ""), WIRE, OFFICE))) else "옮김" if _host(url, COPY) else "보도"


def day(x):
    """글에 적힌 날짜 가운데 마지막 것을 YYYY-MM-DD 로. 없으면 None"""
    L = [(m.start(), m[1], m[2], m[3]) for m in re.finditer(r"\b(20\d\d)[-/.](\d{1,2})[-/.](\d{1,2})", x)]
    L += [(m.start(), m[3], MON[m[1].lower()], m[2]) for m in re.finditer(r"\b" + _M + r"\.? (\d{1,2}), (20\d\d)", x, re.I)]
    L += [(m.start(), m[3], MON[m[2].lower()], m[1]) for m in re.finditer(r"\b(\d{1,2}) " + _M + r"\.? (20\d\d)", x, re.I)]
    for _, y, m, d in sorted(L, key=lambda x: x[0], reverse=True):
        try:
            return dt.date(int(y), int(m), int(d)).isoformat()
        except ValueError:
            continue
    return None


def read_feed(text):
    """RSS 와 Atom [(날짜, 제목, 주소)]"""
    out = []
    for x in ET.fromstring(text.lstrip("﻿").strip().encode()).iter():
        if x.tag.split("}")[-1] not in ("item", "entry"):
            continue
        d = {}
        for c in x:
            d.setdefault(c.tag.split("}")[-1], (c.text or "").strip() or c.get("href") or "")
        when = d.get("pubDate") or d.get("published") or d.get("updated") or ""
        try:
            when = email.utils.parsedate_to_datetime(when).date().isoformat()
        except (ValueError, TypeError):
            when = when[:10]
        out.append((when, d.get("title", ""), d.get("link", "")))
    return out


def _bare(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


def read_page(text, base, pat):
    """발표실 화면 [(날짜, 제목, 주소)]. 앞 글의 끝에서 이 글의 끝까지를 한 덩어리로 보고 그 안의 날짜를 읽는다."""
    out, last = [], 0
    for m in re.finditer(r'(?s)<a\b[^>]*href="(' + pat + r')"[^>]*>(.*?)</a>', text):
        when, last = day(_bare(text[last:m.end()])), m.end()
        title = re.sub(r"^.{0,30}\bET\b ", "", _bare((re.findall(r"(?s)<h\d[^>]*>(.*?)</h\d>", m[2]) or [m[2]])[0]))  # 배포망은 제목 앞에 시각을 붙인다
        if len(title) < 15:  # 단추뿐이면 주소에 적힌 이름을 쓴다
            title = re.sub(r"[-_]+", " ", m[1].rstrip("/").split("/")[-1])
        if when:
            out.append((when, title, urllib.parse.urljoin(base, html.unescape(m[1]))))
    return out


def trials(s):
    """이 회사가 맡은 3상 임상시험 가운데 최근에 기록이 바뀐 것 (미국 임상시험 등록처)"""
    q = urllib.parse.urlencode({"query.lead": sources.SPONSOR[s["ticker"]], "filter.advanced": "AREA[Phase]PHASE3", "sort": "LastUpdatePostDate:desc", "pageSize": 8, "fields": "NCTId,BriefTitle,OverallStatus,LastUpdatePostDate"})
    for x in json.loads(sources.get("https://clinicaltrials.gov/api/v2/studies?" + q))["studies"]:
        p = x["protocolSection"]
        yield p["statusModule"]["lastUpdatePostDateStruct"]["date"], f"{p['identificationModule']['briefTitle']} ({p['statusModule']['overallStatus']})", f"https://clinicaltrials.gov/study/{p['identificationModule']['nctId']}"


def recalls():
    """테슬라 리콜 기록 (미국 도로교통안전국)"""
    for y in (now_kst().year - 1, now_kst().year - 2):
        for m in ("model 3", "model y", "cybertruck"):
            u = "https://api.nhtsa.gov/recalls/recallsByVehicle?" + urllib.parse.urlencode({"make": "tesla", "model": m, "modelYear": y})
            try:
                L = json.loads(sources.get(u))["results"]
            except OSError:  # 그해에 팔지 않은 차는 잘못된 요청으로 답한다
                continue
            for x in L:
                yield "-".join(reversed(x["ReportReceivedDate"].split("/"))), f"Recall {x['NHTSACampaignNumber']}: {x['Component']} ({m} {y})", u


def fetch(s):
    """([발표], [못 읽은 곳])"""
    t, got, miss = s["ticker"], [], []
    page = lambda url, pat: read_page(sources._open_public(url), url, pat[0]) if pat else read_feed(sources._open_public(url))
    jobs = [(who, url, lambda url=url, pat=pat: page(url, pat)) for who, url, *pat in FEED[t]]
    if t in sources.SPONSOR:
        jobs.append(("미국 임상시험 등록처", "https://clinicaltrials.gov/", lambda: trials(s)))
    if t == "TSLA":
        jobs.append(("미국 도로교통안전국", "https://api.nhtsa.gov/", recalls))
    for who, url, fn in jobs:
        try:
            L = [{"at": a, "title": html.unescape(b).split(" | ")[0][:160], "url": c.replace("http://", "https://", 1), "who": who, "body": not url.startswith(TITAN)} for a, b, c in fn() if a and b and c.startswith("http") and not SKIP.search(b) and (not url.startswith(TITAN) or f"/news/{t}/" in c)]  # 공시 알림에는 그 회사를 언급한 남의 발표도 섞인다
            got += L
            if not L:
                miss.append({"who": who, "url": url, "error": "글 목록을 읽지 못함"})
        except Exception as e:  # 못 읽은 곳은 못 읽었다고 남긴다
            miss.append({"who": who, "url": url, "error": str(e)[:80]})
    return got, miss


def collect(stocks):
    now = now_kst()
    at = lambda s: (read_json(ROOT / f"{s['ticker']}.json") or {}).get("at", "")
    ok, bad = [], []
    for s in sorted((s for s in stocks if at(s) < (now - dt.timedelta(hours=HOURS)).isoformat(timespec="minutes")), key=at)[:MAX_PER_RUN]:
        got, miss = fetch(s)
        p = ROOT / f"{s['ticker']}.json"
        old = read_json(p) or {}
        seen = {(x["url"], x["title"]): x for x in old.get("items", []) + got}
        miss = [{**m, "n": 1 + next((o.get("n", 1) for o in old.get("miss", []) if o["url"] == m["url"]), 0)} for m in miss]  # 몇 번 잇달아 못 읽었나
        write_json(p, {"at": now.isoformat(timespec="minutes"), "items": sorted(seen.values(), key=lambda x: x["at"], reverse=True)[:KEEP], "miss": miss})
        ok.append(s["ticker"])
        bad += miss
    return {"ok": ok, "fail": bad}


def load(t, since=""):
    return [x for x in (read_json(ROOT / f"{t}.json") or {}).get("items", []) if x["at"] > since]


if __name__ == "__main__":
    st = next((s for s in read_json(COMPANY / "universe.json")["stocks"] if len(sys.argv) > 1 and s["ticker"] == sys.argv[1].upper()), None)
    if not st:
        sys.exit("쓰는 법: python scripts/newsroom.py <티커>")
    L, miss = fetch(st)
    for x in sorted(L or load(st["ticker"]), key=lambda x: x["at"], reverse=True)[:KEEP]:
        print(x["at"], "|", x["who"], "|", x["title"], "|", x["url"] if x["body"] else "제목만 확인됨. 열리는 원문을 찾을 것")
    for x in miss:
        print("못 읽음:", x["who"], x["url"], x["error"])
