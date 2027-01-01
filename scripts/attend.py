"""근태. 본사의 기본 퇴근은 19:30이다 (취업규칙 제1조, 제24조, 제25조).

- 쉬는 것: 연차, 오전·오후 반차, 조기 퇴근. 사유를 묻지 않는다. 연차는 그날 아침에 정해지고, 오후의 것은 본인(에이전트)이 정하거나 그날 몸과 마음의 상태가 정한다.
- 야근: 남은 일이 있는 사람이 남는다. 수당은 시간대로 준다.
- 평판: 오래 남았다는 것만으로는 오르지 않는다. 남아서 무엇을 마쳤을 때(돌려받은 보고를 고쳤거나 그날 산출물이 있을 때)만 오르고, 한 주에 사흘을 넘기면 피로만 쌓인다.
기록: data/society/attend/<날짜>.json (그날 쉬는 사람. 한 번 정하면 그대로)"""
import datetime as dt

import habits
from common import DATA, read_json, rng, write_json

ROOT = DATA / "society" / "attend"
HOME = 19 * 60 + 30
RANKS = ("애널리스트", "수석 애널리스트", "리서치 어시스턴트", "매니저", "연구원", "선임연구원", "비서")  # 규칙이 쉬는 날을 정해 주는 범위. 나머지는 본인이 정한다
HERE = ("client_1", "comp_1", "audit_head", "hr_0", "hr_3", "hr_5", "brief_0", "brief_2")  # 그날 절차가 이 자리를 거친다
LATE = ["이 부분만 마저 고치고 가겠습니다.", "내일 아침에 볼 자료라 오늘 끝내 두겠습니다.", "돌려받은 문장부터 다시 쓰고 갑니다.", "숫자 대조가 조금 남았습니다.", "먼저 들어가세요. 저는 조금 더 보고 가겠습니다."]
hm = lambda m: f"{m // 60:02d}:{m % 60:02d}"


def load(day):
    return {x["id"]: x for x in read_json(ROOT / f"{day.isoformat()}.json") or []}


def _hq(D, i):
    s = D.S[i]
    return "seat" in s and not s.get("branch") and s.get("tz_off") is None and not {D.wd, D.wd - 1} & set(s.get("nights", []))


def at_work(now, *staff):
    """지금 모두 자리에 나와 있는가. 평일 근무 시간이고, 그날 쉬거나 야간조로 빠지지 않았을 때."""
    wd, m, off = now.weekday(), now.hour * 60 + now.minute, load(now.date())
    if wd >= 5:
        return False
    for s in staff:
        x, (a, b) = off.get(s["id"]), s["hours"]
        if {wd, wd - 1} & set(s.get("nights", [])) or not a + 8 <= m < b - 5:  # 화면의 출근 시각은 사람마다 몇 분씩 다르다
            return False
        if x and (x["kind"] == "연차" or (m < x["m"] if x["kind"] == "오전 반차" else m >= x["m"])):
            return False
    return True


def step(D):
    """그날 쉬는 사람을 정하고 그 시간에 다른 약속이 잡히지 않게 한다. 업무 일정이 이미 잡힌 사람은 쉬지 않는다."""
    if D.wd >= 5:
        return
    p, iso = ROOT / f"{D.day.isoformat()}.json", D.day.isoformat()
    plan, first, rooms = load(D.day), not p.exists(), {}
    for i, s in D.S.items():
        if i in plan or not _hq(D, i) or i in HERE:
            continue
        r, a, lv = rng("attend", iso, i), D.A[i], (D.ai.get(i) or {}).get("leave")
        x = None
        if lv and lv["kind"] != "야근" and (D.cut is None or lv["m"] >= D.cut):  # 본인이 정한 것
            x = (lv["kind"], lv["m"], lv["why"])
        elif first and s["rank"] in RANKS and rooms.get(s["room"], 0) < 1:
            u, tired = r.random(), max(0, a["stress"] - .35) * .25
            if u < .035 + tired:
                x = ("연차", 0, "")
            elif u < .05 + tired:
                x = ("오전 반차", 13 * 60, "")
            elif u < .07 + tired:
                x = ("오후 반차", 13 * 60, "")
            elif u < .10 + tired * 2:
                x = ("조기 퇴근", 16 * 60 + 30 + r.randint(0, 12) * 10, "")
        if not x:
            continue
        kind, m, why = x
        if D.cut is not None and D.cut > (7 * 60 if kind in ("연차", "오전 반차") else m):  # 이미 지나간 시각의 일로 만들지 않는다
            continue
        a0, b0 = (0, 1439) if kind == "연차" else (0, m) if kind == "오전 반차" else (m, 1439)
        if not D.free(i, a0, b0):
            continue
        plan[i] = {"id": i, "kind": kind, "m": m, **({"why": why} if why else {})}
        rooms[s["room"]] = rooms.get(s["room"], 0) + 1
    if first or len(plan) != len(load(D.day)):
        write_json(p, list(plan.values()))
    day_n = {"연차": 1, "오전 반차": .5, "오후 반차": .5}
    for i, x in plan.items():
        if i not in D.S:
            continue
        m, kind = x["m"], x["kind"]
        t = 7 * 60 if kind in ("연차", "오전 반차") else m
        D.E.append({"t": f"{iso}T{hm(t)}+09:00", "type": "attend", "actor": i, "target": None, "text": kind, "kind": kind, "m": m, "demo": True, "sim": True, "dur": 1})
        D.mark([i], *((0, 1439) if kind == "연차" else (0, m) if kind == "오전 반차" else (m, 1439)))
        A = D.A[i]
        if kind in day_n:
            used = A.get("leave") or [D.day.year, 0]
            A["leave"] = [D.day.year, (used[1] if used[0] == D.day.year else 0) + day_n[kind]]
        A["stress"] = max(0, A["stress"] - {"연차": .08, "조기 퇴근": .02}.get(kind, .04))
    for kind, t in (("연차", 7 * 60 + 5), ("오전 반차", 7 * 60 + 6), ("오후 반차", 13 * 60 + 5)):
        L = [i for i, x in plan.items() if x["kind"] == kind and i in D.S]
        if L:
            D.say(t, "일정", f"{kind} {len(L)}명: {', '.join(D.S[i]['title'] for i in L[:5])}{' 등' if len(L) > 5 else ''}.", L[:5])
    for i, x in plan.items():
        if x["kind"] == "조기 퇴근" and i in D.S:
            D.say(x["m"], "일정", f"{D.S[i]['title']}: 일을 마치고 먼저 들어간다." + (f" {x['why']}" if x.get("why") else ""), [i])


def overtime(D):
    """19:30 뒤에 남는 사람. 본인이 정했거나, 오늘 돌려받은 보고가 있거나, 늦게까지 붙드는 성격이다."""
    if D.wd >= 5:
        return
    iso, out = D.day.isoformat(), []
    week = f"{D.day.isocalendar()[0]}-{D.day.isocalendar()[1]}"
    for i, s in D.S.items():
        if not _hq(D, i):
            continue
        r, A, lv = rng("overtime", iso, i), D.A[i], (D.ai.get(i) or {}).get("leave")
        mine, rej = lv and lv["kind"] == "야근", D.outcome.get(i, [0, 0])[1]
        push = sum(habits.HOURS.get(k, (0, 0))[1] for k in [s.get("work_style"), s.get("weakness"), *s.get("personality", [])])
        days = A["ot_w"][1] if (A.get("ot_w") or [""])[0] == week else 0
        p = .9 if mine else 0 if lv else (.02 + .14 * min(2, rej) + max(0, push) / 900) * (.3 if days >= 3 else 1)
        dur = max(30, min(150, lv["m"] - HOME)) if mine else r.randint(4, 12) * 10
        if r.random() >= p or not D.free(i, HOME - 5, HOME + dur):
            continue
        out.append((i, dur, rej, days))
        D.add(HOME + 2, "work_start", i, None, (lv["why"] if mine and lv["why"] else LATE[2] if rej else r.choice(LATE)), dur=dur, tag="야근")
        done = rej or any(x["by"] == i for x in D.products)  # 남아서 마친 것이 있는가
        A["ot"] = A.get("ot", 0) + dur
        A["ot_w"] = [week, days + 1]
        A["stress"] = min(1, A["stress"] + (.015 if days < 3 else .05))
        if done and days < 3:
            A["rep"] = min(99, A["rep"] + .25)
        boss = s["rel"]["mentor"]
        if days == 2 and "hr_4" in D.S and i != "hr_4":
            D.memo(HOME - 20, "hr_4", i, "이번 주 야근이 잦습니다", "이번 주 세 번째입니다. 일이 몰린 것이면 팀장과 나누고, 내일은 일찍 들어가세요.")
        elif done and boss in D.S and D.free(boss, HOME - 30, HOME - 20) and r.random() < .3:
            D.memo(HOME + dur, boss, i, "늦게까지 수고했습니다", "마무리한 것 확인했습니다. 내일은 천천히 나와도 됩니다.")
    if out:
        fix = [i for i, _, rej, _ in out if rej]
        end = HOME + max(d for _, d, _, _ in out) + 5
        D.say(HOME + 5, "일정", f"본사 {len(out)}명이 남아 일을 잇는다: {', '.join(D.S[i]['title'] for i, *_ in out[:5])}{' 등' if len(out) > 5 else ''}." + (f" 이 가운데 {len(fix)}명은 돌려받은 보고를 고친다." if fix else ""), [i for i, *_ in out[:5]])
        D.say(min(end, 1438), "일정", f"야근을 마쳤다. {len(out)}명, 모두 {sum(d for _, d, _, _ in out)}분. 수당은 월말에 시간대로 정산한다.", ["hr_1"] if "hr_1" in D.S else [])
    nxt = D.day + dt.timedelta(days=3 if D.wd == 4 else 1)
    if nxt.month != D.day.month:  # 그달 마지막 근무일: 야근수당 정산
        L = [A for A in D.A.values() if A.get("ot")]
        if L:
            tot = sum(A["ot"] for A in L)
            D.notices.append({"t": f"{iso}T17:30+09:00", "cat": "HR", "title": f"[HR] {D.day.month}월 야근수당 정산", "body": f"이달 야근은 {len(L)}명, 모두 {tot // 60}시간 {tot % 60}분이다. 수당은 다음 급여에 시간대로 넣는다. 한 달 20시간을 넘긴 사람은 팀장과 일을 나누는 면담을 한다."})
        for A in D.A.values():
            A["ot"] = 0


def left(A, s, year):
    """남은 연차. 해마다 15일에 근속 2년마다 하루."""
    used = A.get("leave") or [year, 0]
    return 15 + max(0, year - int(s["joined"][:4])) // 2 - (used[1] if used[0] == year else 0)
