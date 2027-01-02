"""필요한 것은 각자 요청한다. 누가 시켜서가 아니라 그 자리의 책임자나 직원이 필요를 보고 요청을 내고,
받는 부서가 실제 상태를 보고 정하며, 승인된 채용은 명부에 반영된다.

- 규칙으로 보이는 필요: 사람이 있어야 하는 안내 데스크가 비어 있으면 그 건물 책임자가 HR에 인력을 요청한다.
- 직원 에이전트의 요청: 그날 결정의 request ({"kind": "인력|교육|장비|일정", "text": ...}). 인력 요청은 그 방의 평균 스트레스가 50점을 넘을 때만 승인한다.
- 요청과 답은 그날 사내 기록(쪽지, 메신저, 공지)에 남는다 (society.requests).
기록: company/hires.json (채용), data/needs/<날짜>.json (그날 처리한 요청)"""
import datetime as dt

import people
from common import COMPANY, DATA, now_kst, read_json, write_json

PATH = COMPANY / "hires.json"
# 사람이 있어야 돌아가는 방: 비어 있으면 책임자가 HR에 요청한다. (직함들, 부서, 요청자, 사유)
ROLES = {"reception": ([("{room} 매니저", "매니저"), ("{room} 방문객 안내 담당", "매니저")], "행정/서무", None, "안내 데스크가 비어 있습니다. 방문객 접수와 출입 확인을 맡을 사람이 필요합니다."),
         "cafe": ([("{room} 바리스타", "매니저")], "HR", None, "카페 자리를 만들었지만 커피를 내릴 사람이 없습니다. 바리스타가 필요합니다."),
         "kitchen": ([("주방장", "팀장"), ("조리사", "매니저"), ("조리사", "매니저")], "행정/서무", "admin_0", "구내식당에 주방을 들였습니다. 식단을 짜고 조리할 주방장과 조리사가 필요합니다.")}
ROOMS = {"facility_desk": ([("건물관리본부장", "팀장"), ("공간 계획 담당", "매니저"), ("시설·공사 담당", "매니저")], "건물관리", "hr_0", "부서가 커질 때 방을 늘리고 자리를 바꾸는 일을 맡을 조직이 없습니다. 건물관리본부를 신설합니다."),
         "alt_desk": ([("금·가상자산 분석팀장", "팀장"), ("금·귀금속 담당", "애널리스트"), ("비트코인 담당", "애널리스트"), ("알트코인·스테이블코인 담당", "애널리스트"), ("온체인 자료 담당", "애널리스트")],
                      "금·가상자산 분석", "head_macro", "금과 비트코인을 비롯한 코인은 위험 선호와 달러 가치를 가장 먼저 비추는데, 이를 맡아 보는 사람이 없습니다. 거시 데스크에 전담 팀이 필요합니다."),
         "industry_desk": ([("산업 동향 분석팀장", "팀장"), ("빅테크·플랫폼 산업 동향 담당", "애널리스트"), ("반도체 산업 동향 담당", "애널리스트"), ("신성장 산업 동향 담당", "애널리스트"), ("소비재·럭셔리 산업 동향 담당", "애널리스트"), ("헬스케어 산업 동향 담당", "애널리스트")],
                           "산업 동향 분석", "cio", "오너 지시입니다. 지금 종목팀은 재무 숫자만 봅니다. 산업의 흐름과 숫자에 안 잡히는 변화를 읽어 종목팀에 넘길 팀이 필요합니다. 처음 기획에 있던 자리입니다."),
         "sector_desk": ([("섹터 분석팀장", "팀장"), ("섹터 순환 담당", "애널리스트"), ("섹터 상대강도 담당", "애널리스트"), ("섹터 밸류에이션 담당", "애널리스트")],
                         "섹터 분석", "cio", "오너 지시입니다. 종목이 오른 것이 종목의 이유인지 섹터의 이유인지 가려 줄 팀이 없습니다. 섹터의 상대 위치를 날마다 내는 팀이 필요합니다."),
         "night_desk": ([("야간데스크장", "팀장"), ("야간 지수·금리 담당", "애널리스트"), ("야간 반도체 담당", "애널리스트"), ("야간 빅테크 담당", "애널리스트"), ("야간 신성장 담당", "애널리스트"), ("야간 소비재·헬스케어 담당", "애널리스트"), ("야간 뉴스·속보 담당", "애널리스트"), ("야간 예측 점검 담당", "애널리스트")],
                        "미국 야간", "cio", "우리 종목 대부분이 미국에 있는데 장이 열리는 밤을 낮 팀이 번갈아 지키고 있습니다. 밤을 전담할 팀이 필요합니다.")}
# 사람이 있어도 더 뽑아 키우는 팀 (오너 지시)
GROW = {"ta_desk": ([("차트 패턴 분석 담당", "애널리스트"), ("매물대·거래량 분석 담당", "애널리스트"), ("추세·모멘텀 지표 분석 담당", "애널리스트"), ("기술적분석 리서치 어시스턴트", "리서치 어시스턴트")], "기술적분석", "ta_0",
                    "오너 지시입니다. 셋이서 전 종목의 차트를 보는 것은 무리입니다. 차트 패턴, 매물대와 거래량, 추세 지표를 나눠 맡을 사람이 필요합니다."),
        "quant_room": ([("알고리즘 매매 분석 담당 퀀트", "애널리스트"), ("인공지능 매매 분석 담당 퀀트", "애널리스트"), ("머신러닝 분석 담당 퀀트", "애널리스트"), ("계량 종목 분석 담당 퀀트", "애널리스트")], "Quant", "qh",
                       "오너 지시입니다. 지금 퀀트는 집계와 채점만 합니다. 규칙 매매 시험, 닮은 국면 찾기, 종목 간 순위처럼 계량으로 종목을 보는 사람이 필요합니다. 처음 기획에 있던 팀입니다."),
        "scout_desk": ([("신종목발굴 산업 조사 담당", "매니저"), ("신종목발굴 재무 심사 담당", "매니저"), ("신종목발굴 해외 상장 조사 담당", "매니저"), ("신종목발굴 리서치 어시스턴트", "매니저")], "신종목발굴", "scout_0",
                       "둘이서 후보를 찾고 심사 자료까지 만들기에는 손이 모자랍니다. 산업 조사, 재무 심사, 해외 상장 조사를 나눠 맡을 사람이 필요합니다.")}
OWNER = {"인력": "hr_0", "교육": "brief_2", "장비": "admin_0", "일정": "admin_0", "규정": "comp_1"}


LAB_ROOMS, LAB_LIMIT = ("labs", "labs_b", "situation_room"), 50


def lab_load(roster, st, room):
    """연구실 한 곳의 (인원, 평균 스트레스 지수). 사람이 없으면 None"""
    v = [st[i]["stress"] for i, s in roster.items() if s["room"] == room and i in st]
    return (len(v), sum(v) / len(v) * 100) if v else None


def load():
    return read_json(PATH) or []


def workday(d, n=0):
    """d 뒤 n번째 평일 (n=0이면 d가 평일일 때 d)."""
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    for _ in range(n):
        d += dt.timedelta(days=1)
        while d.weekday() >= 5:
            d += dt.timedelta(days=1)
    return d


def slot(now):
    """요청을 낼 날짜와 시각(분). 근무 시간이 남았으면 20분 뒤, 아니면 다음 평일 아침."""
    if now.weekday() < 5 and 9 <= now.hour < 17:
        return now.date(), now.hour * 60 + now.minute + 20
    return workday(now.date() + dt.timedelta(days=1 if now.hour >= 9 else 0)), 9 * 60 + 30


def detect(now=None):
    """새로 생긴 필요를 요청으로 만든다. 돌려주는 것: 새 채용 목록."""
    now = now or now_kst()
    H, new = load(), []
    roster = {s["id"]: s for s in (read_json(COMPANY / "roster.json") or {"staff": []})["staff"]}
    floors = (read_json(COMPANY / "floors.json") or {"floors": []})["floors"]
    asked = {h["room"] for h in H}
    gone = people.teams(now.date())[1]  # HR이 다른 팀과 합쳐 비운 방에는 사람을 뽑지 않는다
    day, at = slot(now)
    for fl in floors:
        for r in fl["rooms"]:
            spec = GROW.get(r["id"]) or (None if r["seats"] else ROOMS.get(r["id"]) or ROLES.get(r["type"]))
            if not spec or r["id"] in asked or r["id"] in gone:
                continue
            roles, dept, boss, why = spec
            boss = boss or ("lab_head" if fl["id"].startswith("A") else "admin_0")
            new += [{"id": f"{r['id']}_f{k}", "title": t.format(room=r["name"]), "rank": rank, "dept": dept, "room": r["id"], "date": day.isoformat(), "at": at + 4 * len({x["room"] for x in new}),
                     "start": workday(day, 1).isoformat(), "by": boss, "where": f"{fl['id']} {r['name']}", "why": why} for k, (t, rank) in enumerate(roles)]
    have_id = {h["id"] for h in H}
    for s in read_json(COMPANY / "universe.json")["stocks"]:  # 오너 지시: 미시 종목팀마다 차트를 보는 사람을 반드시 둔다
        cid = f"{s['ticker'].lower()}_chart"
        if cid not in have_id and s.get("senior") in roster:
            new.append({"id": cid, "title": f"{s['name']} 차트 분석 담당 애널리스트", "rank": "애널리스트", "dept": "RA 미시", "room": roster[s["senior"]]["room"], "desk": s["desk"], "cover": [s["ticker"]], "date": day.isoformat(), "at": at + 30,
                        "start": workday(day, 1).isoformat(), "by": s["senior"], "where": f"{s['name']} 팀", "why": "오너 지시입니다. 종목팀마다 차트와 거래량을 보는 사람이 있어야 합니다. 재무와 사업만으로는 지금 값이 어디에 있는지 말하지 못합니다."})
    import agents
    st = (read_json(DATA / "society" / "state.json") or {}).get("agents", {})
    for room in LAB_ROOMS[2:] if day.weekday() == 2 else ():  # 연구실 I·II는 셋이 한 조라 한 명씩 더하지 않는다 (신설안으로 올린다)  # 본부 HR이 연구소 인사도 맡는다 (오너 지시): 수요일마다 연구실의 부하를 보고 모자라면 뽑는다
        load_ = lab_load(roster, st, room)
        if load_ and load_[1] >= LAB_LIMIT and not any(h["room"] == room and h["date"] >= (day - dt.timedelta(days=30)).isoformat() for h in H + new):
            n = sum(h["room"] == room for h in H + new)
            new.append({"id": f"{room}_h{n}", "title": "연구소 연구원", "rank": "연구원", "dept": "연구소", "room": room, "date": day.isoformat(), "at": at + 40, "start": workday(day, 1).isoformat(), "by": "hr_3", "where": "연구소",
                        "why": f"HR의 주간 연구소 인력 검토에서 상황실 {load_[0]}명의 평균 스트레스 지수가 {load_[1]:.0f}점으로 기준({LAB_LIMIT}점)을 넘었습니다."})
    done = read_json(DATA / "needs" / f"{now.date().isoformat()}.json") or []
    seen = {x["by"] for x in done}
    for i, d in ((agents.load(now.date()) or {}).get("people") or {}).items():
        q = d.get("request")
        if not q or i in seen or i not in roster:
            continue
        s, kind = roster[i], q["kind"]
        if kind == "인사":  # 인사 이야기는 본인이 고른 길(공식, 커피챗, 게시판)로 HR에 간다 (hr.listen)
            continue
        x = {"by": i, "kind": kind, "text": q["text"], "to": OWNER.get(kind, "admin_0"), "at": slot(now)[1]}
        if kind == "인력":
            mates = [st[j]["stress"] for j, m in roster.items() if m["room"] == s["room"] and j in st]
            load_ = sum(mates) / len(mates) * 100 if mates else 0
            recent = any(h["room"] == s["room"] and h["date"] >= (now.date() - dt.timedelta(days=30)).isoformat() for h in H + new)
            x["ok"] = load_ >= 50 and not recent
            x["reply"] = (f"팀 평균 스트레스 지수가 {load_:.0f}점이라 한 명을 뽑겠습니다." if x["ok"] else
                          "지난 30일 안에 같은 팀에 채용이 있었습니다. 새 사람이 자리 잡은 뒤 다시 보겠습니다." if recent else f"팀 평균 스트레스 지수가 {load_:.0f}점으로 기준(50점)에 못 미칩니다. 업무 조정부터 해 보겠습니다.")
            if x["ok"]:
                n = sum(h["room"] == s["room"] for h in H + new)
                new.append({"id": f"{s['room']}_h{n}", "title": f"{s['title'].split(' ')[0]} 지원 담당", "rank": "매니저", "dept": s["dept"], "room": s["room"], "date": now.date().isoformat(), "at": x["at"],
                            "start": workday(now.date(), 1).isoformat(), "by": i, "where": s["title"].split(" ")[0] + " 팀", "why": q["text"]})
        else:
            x["ok"], x["reply"] = True, {"교육": "다음 교육 일정에 넣겠습니다.", "장비": "오늘 안에 처리하겠습니다.", "일정": "일정 조정해 두었습니다.", "규정": "심의 안건으로 올려 검토하겠습니다."}.get(kind, "확인했습니다.")
        done.append(x)
        seen.add(i)
    if done:
        write_json(DATA / "needs" / f"{now.date().isoformat()}.json", done)
    if new:
        schedule(H, new)
        write_json(PATH, H + new)
    return new


CAP = 3  # 하루에 볼 수 있는 채용 건수. 채용 담당이 모든 면접에 들어가고 회의실도 한정돼 있다


def schedule(H, new):
    """채용 일정: 하루에 CAP 건까지만 잡고, 넘치는 건은 다음 근무일로 미룬다. 출근일도 면접 다음 근무일로 따라 옮긴다."""
    key = lambda h: "chart" if h["id"].endswith("_chart") else (h["by"], h["room"])
    load = {}
    for h in H:
        load.setdefault(h["date"], set()).add(key(h))
    for h in new:
        d = dt.date.fromisoformat(h["date"])
        while key(h) not in load.get(d.isoformat(), set()) and len(load.get(d.isoformat(), set())) >= CAP:
            d = workday(d, 1)
        if d.isoformat() != h["date"]:
            h["date"], h["at"], h["start"] = d.isoformat(), 9 * 60 + 30 + 100 * len(load.get(d.isoformat(), set())), workday(d, 1).isoformat()
        load.setdefault(h["date"], set()).add(key(h))


def sync(now=None):
    """필요를 살피고, 출근일이 된 채용이 명부에 없으면 명부를 다시 만든다."""
    now = now or now_kst()
    import works
    works.finish(now)  # 준공한 공사를 층에 반영한다
    new = detect(now)
    have = {s["id"] for s in (read_json(COMPANY / "roster.json") or {"staff": []})["staff"]}
    import company
    R = (read_json(COMPANY / "roster.json") or {"staff": []})["staff"]
    moved = {s["id"] for s in R if s.get("away")} != {t["who"] for t in company.rotations(now.date())}  # 순환 근무가 시작되거나 끝났으면 자리를 다시 놓는다
    R0 = read_json(COMPANY / "roster.json") or {}
    moved = moved or R0.get("moves", 0) != len(people.due(now.date()))  # 오늘 시행되는 인사가 있다
    gone = {s["ticker"] for s in read_json(COMPANY / "universe.json").get("removed", [])}  # 뺀 종목의 팀원은 명부에 없는 것이 맞다
    if moved or any(h["start"] <= now.date().isoformat() and h["id"] not in have and h["id"] not in people.closed(now.date()) and not (h.get("cover") and set(h["cover"]) <= gone) for h in load()):
        import company
        company.build()
    return len(new)
