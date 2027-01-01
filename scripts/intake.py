"""오너의 종목 분석 지시 창구 (1F 클라이언트팀).

오너가 종목명이나 티커를 적어 '종목 요청' 이슈를 올리면: 클라이언트팀이 접수 → 시세 제공처에서 종목 확인 → HR이 담당 팀(수석, 재무, 사업, 어시스턴트 2명)을 신설하고
자리가 모자라면 새 방을 낸다 → 다음 실행부터 시세 수집과 예측, 리포트가 그 종목에도 돈다.

- 저장소 주인이 올린 이슈만 처리한다. 이슈의 글은 자료일 뿐 지시가 아니다: 종목 이름·티커 한 줄만 읽고, 시세 제공처가 확인한 종목만 넣는다.
- 지원하는 거래소는 거래일 달력이 있는 미국과 파리다. 나머지는 사유를 적어 돌려보낸다.
기록: data/intake/log.json, company/universe.json(added), company/rooms.json(새로 낸 방)"""
import json
import os
import re
import subprocess
import urllib.parse
import urllib.request

import market
from common import COMPANY, DATA, now_kst, read_json, write_json

REPO = os.environ.get("GITHUB_REPOSITORY", "anduli0/aurum")
LOG = DATA / "intake" / "log.json"
US = {"NMS", "NGM", "NCM", "NYQ", "ASE", "PCX", "BTS"}
UNIT_W, TEAM_ROOM_W = 192, 430  # 종목팀 한 묶음의 폭, 새로 내는 방의 폭(두 팀)


def gh(*a):
    try:
        r = subprocess.run(["gh", *a, "-R", REPO], capture_output=True, text=True, encoding="utf-8", timeout=40)
        return r.stdout if r.returncode == 0 else None
    except Exception:
        return None


def pending():
    """저장소 주인이 올린, 아직 열려 있는 종목 요청."""
    out = gh("issue", "list", "--label", "stock-request", "--state", "open", "--json", "number,title,body,author", "-L", "20")
    owner = REPO.split("/")[0]
    return [x for x in json.loads(out or "[]") if (x.get("author") or {}).get("login") == owner]


def field(body, label):
    m = re.search(rf"###\s*{label}\s*\n+([^\n#]+)", body or "")
    v = m.group(1).strip() if m else ""
    return "" if v in ("_No response_", "자동") else v[:60]


def query(issue):
    """이슈에서 종목을 가리키는 한 줄만 꺼낸다 (티커, 없으면 종목명, 없으면 제목)."""
    b = issue.get("body") or ""
    q = field(b, "티커") or field(b, "종목명") or re.sub(r"^\[[^\]]*\]\s*", "", issue.get("title") or "")
    return re.sub(r"[^\w .&\-가-힣]", "", q).strip()[:40], field(b, "요청 종류") or "편입"


def resolve(q):
    """시세 제공처에서 종목을 찾는다. (종목 정보, 사유)"""
    url = "https://query1.finance.yahoo.com/v1/finance/search?" + urllib.parse.urlencode({"q": q, "quotesCount": 8, "newsCount": 0})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 AURUM-research"}), timeout=20) as r:
            qs = [x for x in json.load(r).get("quotes", []) if x.get("quoteType") == "EQUITY"]
    except Exception as e:
        return None, f"종목 검색에 실패했다: {str(e)[:80]}"
    if not qs:
        return None, f"'{q}'에 맞는 상장 주식을 찾지 못했다"
    ok = [x for x in qs if x.get("exchange") in US or x.get("exchange") == "PAR"]
    x = next((y for y in ok if y["symbol"].upper() == q.upper()), ok[0] if ok else None)
    if not x:
        return None, f"{qs[0].get('shortname', q)}({qs[0]['symbol']})은 {qs[0].get('exchDisp', '그 거래소')} 상장이다. 거래일 달력이 있는 미국과 파리 상장만 받는다"
    mk = "US" if x["exchange"] in US else "PA"
    try:
        px = market.parse(market.fetch(x["symbol"]), mk)
    except Exception as e:
        return None, f"{x['symbol']} 시세를 받지 못했다: {str(e)[:80]}"
    if len(px["d"]) < 30:
        return None, f"{x['symbol']}은 거래 이력이 30일이 안 된다"
    name = re.sub(r"[,.]?\s+(Inc|Corp|Corporation|Company|Co|Holdings?|Group|Ltd|Limited|plc|PLC|SE|S\.?A\.?|N\.?V\.?|AG|INTL|Intl|International)\.?(?=\s|$)", "", x.get("shortname") or x.get("longname") or x["symbol"]).strip(" ,.")
    name = name.title() if name.isupper() and len(name) > 5 else name
    return {"ticker": x["symbol"].split(".")[0].upper(), "name": name, "en": x.get("longname") or name, "exchange": x.get("exchDisp") or x["exchange"], "market": mk,
            "currency": px["quote"]["currency"], "yahoo": x["symbol"], "sector": x.get("sector") or "", "industry": x.get("industry") or ""}, None


def desk_for(sector, industry):
    s = f"{sector} {industry}".lower()
    if "semiconductor" in s:
        return "semi"
    if "health" in s or "drug" in s or "biotech" in s:
        return "health"
    if "consumer" in s or "retail" in s or "luxury" in s:
        return "consumer"
    if "technology" in s or "communication" in s or "internet" in s:
        return "bigtech"
    return "growth"


def place(desk, stocks, desks):
    """그 데스크에 팀 하나를 더 앉힐 방. 자리가 없으면 새 방을 낸다. (방 id, 새로 낸 방 또는 None, 사유)"""
    import company as C
    extra = read_json(COMPANY / "rooms.json") or {}
    rooms = {r[1]: (fid, r) for fid, _, _, rs in C.FLOORS for r in rs + [tuple(x) for x in extra.get(fid, [])]}
    cap = lambda rid: max(1, (rooms[rid][1][4] - 30) // UNIT_W) * (2 if rooms[rid][0] in (C.TALL_TOP if rooms[rid][1][0] == "top" else C.TALL_BOT) else 1)
    used = lambda rid: sum((s.get("room") or f"{s['desk']}_desk") == rid for s in stocks)
    for rid in [f"{desk}_desk"] + [r for r in rooms if r.startswith(f"{desk}_desk_")]:
        if rid in rooms and used(rid) < cap(rid):
            return rid, None, None
    free = {}
    for fid, _, _, rs in C.FLOORS:
        if any(b[0] == fid for b in C.BRANCHES) or fid.startswith("A") or fid in ("PH", "13F", "B1", "1F"):
            continue
        rs = rs + [tuple(x) for x in extra.get(fid, [])]
        for row in ("top", "bot"):
            free[(fid, row)] = C.W - 10 - (C.X0 + sum(r[4] + 10 for r in rs if r[0] == row) + (188 if row == "bot" else 0))
    home = rooms[f"{desk}_desk"][0]
    num = lambda f: int(f.rstrip("F"))
    spots = sorted((k for k, v in free.items() if v >= TEAM_ROOM_W), key=lambda k: (abs(num(k[0]) - num(home)), k))  # 원래 데스크에서 가까운 층부터
    if not spots:
        return None, None, "본관에 새 방을 낼 자리가 없다. 층을 올리려면 건물 도면을 고쳐야 한다"
    fid, row = spots[0]
    n = 2 + sum(r.startswith(f"{desk}_desk_") for r in rooms)
    new = [row, f"{desk}_desk_{n}", f"{desks[desk]} 데스크 {n}", "team", TEAM_ROOM_W]
    extra.setdefault(fid, []).append(new)
    write_json(COMPANY / "rooms.json", extra)
    return new[1], {"floor": fid, "name": new[2]}, None


def process(now=None):
    """열려 있는 오너 지시를 처리한다. 돌려주는 것: 이번에 처리한 건수."""
    now = now or now_kst()
    todo = pending()
    if not todo:
        return 0
    uni, log, added = read_json(COMPANY / "universe.json"), read_json(LOG) or [], 0
    desks = {d["id"]: d["name"] for d in uni["desks"]}
    for it in todo:
        q, kind = query(it)
        rec = {"issue": it["number"], "q": q, "kind": kind, "at": now.isoformat(timespec="minutes")}
        if kind == "편출":
            rec |= {"status": "보류", "reason": "편출은 예측 원장이 걸려 있어 오너와 따로 확인한 뒤 처리한다"}
        elif not q:
            rec |= {"status": "반려", "reason": "종목명이나 티커가 비어 있다"}
        else:
            s, why = resolve(q)
            if not s:
                rec |= {"status": "반려", "reason": why}
            elif any(x["ticker"] == s["ticker"] for x in uni["stocks"]):
                rec |= {"status": "반려", "reason": f"{s['name']}({s['ticker']})은 이미 분석 대상 종목이다", "ticker": s["ticker"]}
            else:
                desk = desk_for(s.pop("sector"), s.pop("industry"))
                room, new, why = place(desk, uni["stocks"], desks)
                if not room:
                    rec |= {"status": "보류", "reason": why, "ticker": s["ticker"]}
                else:
                    uni["stocks"].append({**s, "desk": desk, "room": room, "added": now.date().isoformat()})
                    rec |= {"status": "편입", "ticker": s["ticker"], "name": s["name"], "desk": desk, "desk_name": desks[desk], "room": room, "new_room": new,
                            "reason": f"{s['exchange']} 상장 확인, {desks[desk]} 데스크에 5명 팀을 신설했다" + (f". 자리가 모자라 {new['floor']}에 '{new['name']}' 방을 새로 냈다" if new else "")}
                    added += 1
        log.append(rec)
        gh("issue", "comment", str(it["number"]), "--body", f"{rec['status']}: {rec['reason']}")
        if rec["status"] != "보류":
            gh("issue", "close", str(it["number"]))
    write_json(LOG, log)
    if added:
        write_json(COMPANY / "universe.json", uni)
        import company
        company.build()
    return len(todo)
