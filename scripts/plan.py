"""일정표와 주간 업무 계획.

- 정기 회의는 여기서 정하고 society.meetings 가 이 표대로 연다. 그래서 일정표와 실제 회의가 어긋나지 않는다.
- 주간 업무 계획은 과장이 데스크마다 한 주에 한 번 쓴다. 할 일은 종목 자료철에서 아직 다 확인하지 못한 항목과, 담당자의 관심사에 맞는 '생각을 바꿀 조건'에서 나온다.
기록: data/plans/<월요일>.json, 사이트 api/plan.json"""
import datetime as dt

import evidence
from common import API, COMPANY, DATA, is_trading_day, now_kst, read_json, rng, session_kst, write_json

ROOT = DATA / "plans"
DAYS = ["월", "화", "수", "목", "금"]


def last_business_day(d):
    n = d + dt.timedelta(days=1)
    while n.weekday() >= 5:
        n += dt.timedelta(days=1)
    return d.weekday() < 5 and n.month != d.month


def regular(day):
    """그날의 정기 회의 [(제목, 시작 분, 길이, 주재, 방, 참석)]."""
    wd, heads = day.weekday(), ["head_bigtech", "head_growth", "head_consumer", "head_health", "head_semi", "head_macro", "industry_head"]
    labs, out = [f"lab_{i}" for i in range(9)], []
    if wd == 0:
        out.append(("정기 간부회의", 10 * 60 + 55, 30, "chairman", "exec_meeting", ["vc", "cio", "ce", "qh", "hr_0", "audit_head", "lab_head"]))
        out.append(("연구소 정례 회의", 10 * 60 + 30, 30, "lab_head", "lab_meeting", ["lab_deputy"] + labs))
    if (wd == 0 and day.day <= 7) or (wd == 3 and day.day > 21):
        out.append(("연구소 공동 간부회의", 16 * 60, 40, "vc", "board_room", ["cio", "ce", "qh", "lab_head", "lab_deputy", "lab_0", "lab_2"]))
    if wd in (1, 3):
        out.append(("과장급 회의", 11 * 60, 30, "cio", "exec_meeting", heads + ["reg_0", "ta_0", "oil_0", "sns_0"]))
    if wd == 1:
        out.append(("해외 지사 화상 회의", 17 * 60, 30, "lab_deputy", "a3_video", [f"lab_intl_{i}" for i in range(5)] + ["lab_0", "lab_5"]))
    import reform
    return reform.meetings(day, out)  # 간부회의가 바꾼 정기 회의


def deep(day, stocks):
    """낮에 심층 점검할 네 종목. 날짜로 정해지므로 미리 알 수 있다."""
    return rng("deep", day.isoformat()).sample(stocks, 4)


DEEP_AT = (10 * 60 + 50, 11 * 60 + 25, 13 * 60 + 10, 15 * 60)
ROOM = {"bigtech": "f5_meeting", "growth": "f5_meeting", "consumer": "f4_meeting", "health": "f4_meeting", "semi": "semi_meeting"}


def day_plan(day, stocks):
    """그날의 일정표."""
    row = lambda m, title, dur=0, who=None, room=None, n=0, kind="정기": {"m": m, "title": title, "dur": dur, "who": who, "room": room, "n": n, "kind": kind}
    out, wd = [], day.weekday()
    if wd < 5:
        out += [row(420, "데스크별 아침 구호", 2), row(430, "종목팀 아침 보고", 24), row(454, "과장 요약 보고", 36, "cio", "cio_office", 6), row(495, "AURUM 데일리 보고 회의", 9, "cio", "board_room", 7)]
        out += [row(m, t, d, w, r, len(a) + 1) for t, m, d, w, r, a in regular(day)]
        out += [row(DEEP_AT[k], f"{s['name']} 심층 점검", 25, s["senior"], ROOM[s["desk"]], 6, "심층") for k, s in enumerate(deep(day, stocks))]
    if wd == 2:
        out += [row(13 * 60 + 30, "실무자 회의", 35, None, "board_room", 13), row(15 * 60 + 30, "연구소 공동 실무자회의", 35, "lab_deputy", "lab_meeting", 11), row(16 * 60 + 30, "사내 교육", 45, "brief_2", "edu_room", 17, "교육")]
        if day.day <= 7:
            out.append(row(11 * 60 + 20, "신종목 후보 실무자 검토", 30, "scout_0", "f3_meeting", 6))
    if wd == 4:
        out.append(row(17 * 60 + 5, "주간 오차 분석 회의", 30, "qh", "score_room", 5))
    if day == next(d for d in (dt.date(day.year, 1, k) for k in range(2, 9)) if d.weekday() < 5):
        out.append(row(9 * 60 + 10, f"{day.year}년 시무식", 18, "chairman", "event_hall", 0, "행사"))
    import society
    if day.isoformat() in society.OCCASIONS:
        out.append(row(16 * 60 + 30, f"{society.OCCASIONS[day.isoformat()][0]} 인사", 0, None, None, 0, "행사"))
    if last_business_day(day):
        out.append(row(18 * 60 + 20, "이달의 직원 시상식", 20, "chairman", "event_hall", 0, "행사"))
    for mk, nm in (("PA", "파리"), ("US", "미국")):
        if wd < 5:
            if is_trading_day(mk, day):
                o = session_kst(mk, day)[0]
                out.append(row(o.hour * 60 + o.minute, f"{nm} 장 개장", kind="시장"))
            else:
                out.append(row(9 * 60, f"{nm} 장 휴장", kind="시장"))
    if is_trading_day("US", day):
        out.append(row(22 * 60 + 15, "미국 개장 전 야간 회의", 12, None, "f3_meeting", 8, "야간"))
    return sorted(out, key=lambda x: x["m"])


def weekly(now=None):
    """이번 주(주말이면 다음 주) 업무 계획. 이미 쓴 주는 그대로 둔다."""
    now = now or now_kst()
    d = now.date()
    mon = d - dt.timedelta(days=d.weekday()) + dt.timedelta(days=7 if d.weekday() >= 5 else 0)
    p = ROOT / f"{mon.isoformat()}.json"
    if p.exists():
        return read_json(p)
    uni = read_json(COMPANY / "universe.json")
    S = {s["id"]: s for s in read_json(COMPANY / "roster.json")["staff"]}
    first = max(0, d.weekday()) if mon <= d else 0  # 주 중간에 쓰면 남은 날에만 배정한다
    rows = []
    for desk in uni["desks"]:
        k = 0
        for s in (x for x in uni["stocks"] if x["desk"] == desk["id"]):
            fin, biz = s["team"][1], s["team"][2]
            todo = [x for x in evidence.build(s) if x["state"] != "확인"]
            if todo:
                x = todo[(mon.toordinal() + k) % len(todo)]
                who = biz if x["item"] in ("오너 활동", "신기술·산업", "공시·트렌드") else fin
                rows.append({"desk": desk["id"], "ticker": s["ticker"], "name": s["name"], "who": who, "what": f"{x['item']}: 원문을 찾아 확인하고 자료철을 채운다", "due": DAYS[min(4, first + k % (5 - min(first, 4)))]})
            xs = evidence.insights(s)
            if xs:
                x = xs[(mon.toordinal() + k) % len(xs)]
                rows.append({"desk": desk["id"], "ticker": s["ticker"], "name": s["name"], "who": fin if evidence.lens(S[fin]) == x["lens"] else biz, "what": f"생각을 바꿀 조건 점검: {x['flip']}", "due": DAYS[min(4, first + (k + 1) % (5 - min(first, 4)))]})
            k += 1
    out = {"week": mon.isoformat(), "at": now.isoformat(timespec="minutes"), "rows": rows}
    write_json(p, out)
    return out


def with_works(day, now, items):
    """HR이 달력에 함께 올리는 공사 일정"""
    import works
    return sorted(items + [{"m": m, "title": t, "dur": d, "who": None, "room": r, "n": n, "kind": "공사"} for m, t, d, r, n in works.agenda(day, now)], key=lambda x: x["m"])


def export(now=None):
    now = now or now_kst()
    stocks, w = read_json(COMPANY / "universe.json")["stocks"], weekly(now)
    import society
    add = lambda d, k: dt.date(d.year + (d.month - 1 + k) // 12, (d.month - 1 + k) % 12 + 1, 1)
    a, b = max(add(now.date(), -2), society.START), add(now.date(), 3)  # 지난 두 달(회사가 일을 시작한 날부터)과 앞으로 두 달. 화면에서 달을 고른다
    days = [a + dt.timedelta(days=k) for k in range((b - a).days)]
    write_json(API / "plan.json", {"at": now.isoformat(timespec="minutes"), "days": [{"date": d.isoformat(), "items": with_works(d, now, day_plan(d, stocks))} for d in days], "week": w})
    return len(w["rows"])
