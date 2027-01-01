"""이벤트 기록. 실제 실행 기록(real)과, 아직 가동되지 않은 AI 부서의 시연 시나리오(demo)를 구분해 쓴다.

- real: 스크립트가 실제로 한 일. t(연출 시각)는 run_t(실제 실행 시각)보다 앞서지 않는다.
- demo: 로드맵 2~3단계(AI 부서) 가동 전, 화면 연출을 보이기 위한 시나리오. 화면에 '시연'으로 표시하고,
  수치와 실제 사건을 담지 않는다(voice-style.md C-1). 가동 후에는 실제 기록으로 대체된다.
"""
import datetime as dt

import dialogue as talk
import habits
import plan
import work
from common import COMPANY, DATA, KST, is_trading_day, read_json, rng, write_json


def ev(t, typ, actor, target=None, text="", **kw):
    return {"t": t, "type": typ, "actor": actor, "target": target, "text": text, **kw}


def at(day, hm, plus=0):
    h, m = map(int, hm.split(":"))
    return (dt.datetime.combine(day, dt.time(h, m), KST) + dt.timedelta(minutes=plus)).isoformat(timespec="minutes")


def demo_day(day, D=None):
    """D(society.Day)가 있으면 결재 결과와 칭찬·질책 대상을 직원 상태로 정한다. 없으면 고정 난수."""
    roster = {s["id"]: s for s in read_json(COMPANY / "roster.json")["staff"]}
    stocks = read_json(COMPANY / "universe.json")["stocks"]
    r = rng("demo", day.isoformat())
    E = []
    add = lambda *a, **k: E.append(ev(*a, demo=True, **k))
    wd = day.weekday()
    if wd == 6:
        return []
    if wd == 5:
        return demo_saturday(day, roster, stocks, r, D)

    late = lambda m: round(420 + (m - 375) * .6) if m < 9 * 60 else m  # 아침 일과: 07:00 구호부터 08:28 발행까지. 출근길에 읽을 수 있게 07:00 출근에 맞춘다
    raw = globals()["at"]
    at = lambda day_, hm, plus=0: raw(day_, "00:00", late(int(hm[:2]) * 60 + int(hm[3:]) + plus))
    come = lambda i, m: max(late(m), roster[i]["hours"][0] + 8)  # 자기 자리 일은 출근한 뒤에 시작한다
    own = lambda i, m: raw(day, "00:00", come(i, m))
    desks = {}
    for s in stocks:
        desks.setdefault(s["desk"], []).append(s)
    def report_scene(t, a, b, desk, what, ok, again=None):
        """보고 한 판. 답을 못 하면 반려·질책 → 자리에서 수정 → 재보고 → 승인까지 이어진다. 끝난 시각(분)을 돌려준다."""
        say, q = talk.report(r, desk, ok)
        d0 = late(t) - t
        sc = D and work.scene(D, a, b, late(t), late(t) + (again or t + 19) - t)  # 실제 산출물로 하는 보고
        if sc:
            say, q = sc[0], [sc[0][-1][1]]
        add(raw(day, "00:00", d0 + t), "report", a, b, what, dur=5, dlg=habits.receive(roster[b], say))
        if D and not ok:
            D.note(a, b, True, what + " 재보고")  # 고쳐 와서 통과한다
        if ok:
            add(raw(day, "00:00", d0 + t + 5), "approve", b, a, say[-1][1] if sc else "질문에 모두 답했다. 통과.", dur=1, dlg=[["A", say[-1][1] if sc else "통과!"]])
            return t + 6
        add(raw(day, "00:00", d0 + t + 5), "reject", b, a, q[0] if sc else "질문에 답하지 못했다. 보완 지시.", dur=2, reason=q[0], dlg=[["A", q[0] if sc else "고쳐서 다시 오세요. 기다리겠습니다."]])
        again = again or t + 19
        ra = next((m for m in roster[a]["rel"]["mentees"]), None)
        add(raw(day, "00:00", d0 + t + 7), "work_start", a, None, r.choice(talk.FIXING), dur=again - t - 8, tag="수정 중")
        if ra:  # 어시스턴트가 자료를 찾아 온다
            h = r.choice(talk.HELP)
            add(raw(day, "00:00", d0 + t + 11), "consult", ra, a, "보완 자료를 찾아 왔습니다.", dur=3, dlg=[["B", h[0]], ["A", h[1]]])
        say = sc[1] if sc and len(sc) > 1 else talk.report(r, desk, True, retry=True, asked=q)[0]
        add(raw(day, "00:00", d0 + again), "report", a, b, "지적받은 곳을 고쳐 다시 보고한다.", dur=3, dlg=say)
        add(raw(day, "00:00", d0 + again + 3), "approve", b, a, "보완 확인. 통과.", dur=1, dlg=[["A", say[-1][1] if sc else "통과! 수고했어요."]])
        return again + 4

    # 아침: 구호 → 점검 → 종목팀 보고(과장)
    for did, ss in desks.items():
        head = f"head_{did}"
        team = [m for s in ss for a in s["team"] for m in (a, a + "_ra") if m in roster]
        c = r.choice(talk.RALLY)
        here = [m for m in team + [head] if roster[m]["hours"][0] + 6 <= late(6 * 60 + 15)] or [head]  # 구호는 그 시각에 나와 있는 사람끼리 한다
        first = head if head in here else max(here, key=lambda m: roster[m]["power"])
        add(at(day, "06:15"), "rally", first, roster[ss[0]["senior"]]["room"], "아침 구호로 하루를 연다.", dur=2, with_=[m for m in here if m != first], dlg=[["A", c[0]], ["*", c[1]]])
        add(own(head, 6 * 60 + 18), "work_start", head, None, "데스크 아침 점검 시작합시다.", dur=12)
        fail = r.randrange(len(ss))  # 데스크마다 하루 한 팀은 질문에 막힌다
        for k, s in enumerate(ss):
            sr, a1, a2 = s["team"]
            nm = s["name"]
            for a in (sr, a1, a2, a1 + "_ra", a2 + "_ra"):
                add(own(a, 6 * 60 + 18 + r.randint(0, 3)), "work_start", a, None, f"{nm} 아침 점검 시작합니다.", dur=9, ref=f"#/stock/{s['ticker']}")
            for a, t0 in ((a1, 0), (a2, 1)):
                h = r.choice(talk.HELP)
                if max(roster[a]["hours"][0], roster[a + "_ra"]["hours"][0]) > late(6 * 60 + 20):  # 아직 안 나온 사람과는 주고받지 못한다
                    continue
                add(at(day, "06:22", t0 + r.randint(0, 2)), "consult", a + "_ra", a, "맡긴 자료 가져왔습니다.", dur=2, dlg=[["B", h[0]], ["A", h[1]]])
            add(at(day, "06:27", r.randint(0, 1)), "consult", a1, sr, "재무 항목 점검 끝났습니다.", dur=3,
                dlg=[["A", "재무 항목 점검 끝났습니다."], ["B", "이상한 숫자는 없었고요?"], ["A", "두 곳은 각주까지 확인했습니다."]])
            t = 6 * 60 + 32 + k * 7
            if k:
                add(at(day, "00:00", t - 4), "report_queue", sr, head, f"{nm} 보고 대기. 예상 질문을 다시 읽는다.", dur=4)
            report_scene(t, sr, head, did, f"{nm} 아침 보고", D.ok(sr, head, f"{nm} 아침 보고") if D else k != fail, again=6 * 60 + 32 + len(ss) * 7)
    # 거시·유가·여론
    for i in range(1, 13):
        add(own(f"macro_{i}", 6 * 60 + 18 + r.randint(0, 5)), "work_start", f"macro_{i}", None, "담당 지표 점검 시작합니다.", dur=22)
        add(own(f"macro_{i}_ra", 6 * 60 + 20 + r.randint(0, 5)), "work_start", f"macro_{i}_ra", None, "지표 원자료 내려받습니다.", dur=22)
    for t, room in (("oil", "oil_desk"), ("sns", "sns_desk")):
        ids = [x for x in roster if x.startswith(t + "_")]
        c = r.choice(talk.RALLY)
        here = [m for m in ids if roster[m]["hours"][0] + 6 <= late(6 * 60 + 15)] or ids[:1]
        add(at(day, "06:15"), "rally", here[0], room, "아침 구호로 하루를 연다.", dur=2, with_=here[1:], dlg=[["A", c[0]], ["*", c[1]]])
        for x in ids:
            add(own(x, 6 * 60 + 18 + r.randint(0, 4)), "work_start", x, None, "밤사이 원유 시세와 재고 자료를 봅니다." if t == "oil" else "밤사이 주요 인사 발언을 모읍니다.", dur=26)
    add(at(day, "06:46"), "meeting", "head_macro", "macro_meeting", "거시 판단 하나로 묶읍시다.",
        dur=9, with_=["oil_0"] + [f"macro_{i}" for i in range(1, 13)], title="거시 아침 조율",
        dlg=[["A", "각자 결론 한 문장씩, 짧게."], ["1", "금리 쪽은 방향 유지입니다."], ["A", "반대로 볼 근거는 없어요?"], ["2", "있습니다. 표로 붙였습니다."], ["0", "유가 쪽 변수도 같이 넣어 주세요."], ["A", "좋아요. 하나로 묶읍시다."]])
    # 과장 → CIO, 거시 과장 → 수석 이코노미스트 (층 이동)
    bad_head = r.choice(list(desks))
    for k, did in enumerate(sorted(desks, key=lambda d: (len(desks[d]), d))):
        report_scene(7 * 60 + 12 + k * 8, f"head_{did}", "cio", "exec", "데스크 요약 보고", D.ok(f"head_{did}", "cio", "데스크 요약 보고") if D else did != bad_head, again=8 * 60 + 12)
    report_scene(7 * 60 + 4, "head_macro", "ce", "macro", "오늘 거시 판단 보고", D.ok("head_macro", "ce", "거시 판단 보고") if D else True)
    # 컴플라이언스 관문
    add(at(day, "07:10"), "work_start", "comp_1", None, "통합 원고 팩트체크 시작합니다.", dur=8)
    add(at(day, "07:10"), "work_start", "comp_0", None, "조정 크기 상한 점검합니다.", dur=8)
    report_scene(7 * 60 + 19, "comp_1", "audit_head", "audit", "관문 점검 결과 보고", D.ok("comp_1", "audit_head", "관문 점검 보고") if D else r.random() < 0.6)
    # 10F 보고 회의
    add(at(day, "08:20"), "meeting", "cio", "board_room", "오늘 결론부터 보고드립니다.", dur=9,
        with_=["chairman", "vc", "ce", "qh", "audit_head", "head_macro"], title="AURUM 데일리 보고 회의",
        dlg=[["A", "오늘 결론부터 보고드립니다."], ["0", "한 문장으로 줄이면?"], ["A", "방향 유지, 확신은 한 단계 낮춤입니다."], ["1", "어제와 달라진 이유는요?"],
             ["2", "거시 변수 하나가 바뀌었습니다."], ["4", "출처와 근거 등급은 전부 확인했습니다."], ["0", "좋습니다. AURUM 이름으로 냅시다."]])
    add(at(day, "08:37"), "approve", "vc", "cio", "제목과 결론 맞습니다. 올리세요.")
    add(at(day, "08:39"), "approve", "chairman", "vc", "결론 한 문장, 좋습니다. 발행.")
    add(at(day, "08:42"), "report_publish", "admin_2", "library", "AURUM 데일리 발행 처리합니다.")
    add(at(day, "08:47"), "report", "chair_sec3", "chairman", "오너 브리핑 다섯 줄 올렸습니다.", dur=3)

    # 낮 심층: 순번 4종목
    r.sample(stocks, 4)  # 난수열을 전과 같게 둔다
    picks = plan.deep(day, stocks)  # 일정표와 같은 네 종목
    for k, s in enumerate(picks):
        sr, a1, a2 = s["team"]
        head = f"head_{s['desk']}"
        room = {"bigtech": "f5_meeting", "growth": "f5_meeting", "consumer": "f4_meeting", "health": "f4_meeting",
                "semi": "semi_meeting"}[s["desk"]]
        t0 = plan.DEEP_AT[k]
        hm = f"{t0 // 60:02d}:{t0 % 60:02d}"
        add(at(day, hm), "meeting", sr, room, f"{s['name']} 심층 점검 회의 시작합시다.", dur=25,
            with_=[a1, a2, head, a1 + "_ra", a2 + "_ra"], title=f"{s['name']} 심층 분석",
            dlg=[["A", "쟁점 나무부터 그립시다. 가지가 세 개예요."], ["0", "재무 가지는 제가 맡겠습니다."], ["2", "가장 약한 가지는 어디죠?"], ["A", "두 번째입니다. 근거가 얇습니다."],
                 ["2", "그럼 거기부터 깨 봅시다."], ["1", "반대 자료를 먼저 찾겠습니다."], ["3", "과거 사례는 제가 뽑을게요!"], ["A", "좋아요. 오후에 다시 모입시다."]])
        add(at(day, hm, 28), "work_start", sr, None, f"{s['name']} 시나리오 정리합니다.", dur=30)
        add(at(day, hm, 35), "consult", sr, roster[sr]["rel"]["collab"][-1] if roster[sr]["rel"]["collab"] else head,
            "거시 민감도 같이 봐 주세요.", dur=6)
    for i in range(3):
        add(at(day, "10:00", i * 3), "work_start", f"reg_{i}", None, "규제·뉴스 영향표 정리합니다.", dur=50)
    add(at(day, "11:05"), "consult", "reg_0", "head_semi", "수출 통제 일정 공유드립니다.", dur=6)
    labs = r.sample(range(9), 3)
    add(at(day, "13:10"), "meeting", f"lab_{labs[0]}", "lab_meeting", "이번 주 연구 노트 발표합니다.",
        dur=30, with_=["lab_head"] + [f"lab_{x}" for x in labs[1:]], title="연구 노트 세미나")
    for i in range(2):
        add(at(day, "09:35", i * 4), "work_start", f"ta_{i}", None, "단기 신호표 갱신합니다.", dur=40)
    # 유가·여론팀 낮 업무와 보고
    add(at(day, "09:20"), "work_start", "oil_1", None, "원유 수급표 갱신합니다.", dur=35)
    add(at(day, "09:25"), "work_start", "oil_2", None, "에너지 지정학 메모 정리합니다.", dur=30)
    report_scene(11 * 60 + 10, "oil_0", "head_macro", "macro", "유가 영향 보고", D.ok("oil_0", "head_macro", "유가 영향 보고") if D else r.random() < 0.6)
    for k in range(1, 4):
        add(at(day, "09:15", k * 3), "work_start", f"sns_{k}", None, "발언 원문과 지난 발언을 나란히 비교합니다.", dur=40)
    add(at(day, "10:30"), "meeting", "sns_0", "f3_meeting", "말한 것보다 뺀 것을 봅시다.", dur=20, with_=["sns_1", "sns_2", "sns_3", "reg_0", "reg_2"], title="발언 행간 읽기",
        dlg=[["A", "말한 것보다 뺀 것을 봅시다."], ["1", "지난번에 쓰던 단어가 이번엔 없습니다."], ["A", "누구 들으라고 한 말일까요?"], ["0", "규제 당국을 의식한 것 같습니다."],
             ["3", "그건 추측이죠. 근거 등급은요?"], ["0", "C로 적고, 확인할 신호를 달겠습니다."], ["A", "좋아요. 추측은 추측이라고 씁시다."]])
    report_scene(11 * 60, "sns_0", "cio", "exec", "주요 인사 발언 보고", D.ok("sns_0", "cio", "발언 보고") if D else True)
    # 낮 재점검 보고: 데스크마다 한 팀. 절반은 막힌다
    for k, (did, ss) in enumerate(desks.items()):
        s = r.choice(ss)
        report_scene(14 * 60 + k * 6, s["senior"], f"head_{did}", did, f"{s['name']} 오후 점검 보고", D.ok(s["senior"], f"head_{did}", f"{s['name']} 오후 보고") if D else r.random() < 0.5)
        s2 = r.choice(ss)
        x = r.choice(talk.SCOLD_RA)
        pool = [m for y_ in ([s2] if not D else ss) for x_ in y_["team"][1:] for m in (x_ + "_ra", x_) if not {wd, wd - 1} & set(roster[m].get("nights", []))]
        ra = D.pick_scold(pool) if D else r.choice(pool)
        if D:  # 질책은 그날 가장 흔들린 사람에게, 사수가 그 자리의 상사다
            s2 = next(x_ for x_ in ss if ra.split("_")[0] == x_["ticker"].lower())
            D.scolded(s2["senior"], ra)
        add(at(day, "15:40", k * 5), "reprimand", s2["senior"], ra, x[0], dur=2, dlg=[["A", x[0]], ["B", x[1]]])
        add(at(day, "15:42", k * 5), "work_start", ra, None, "기본부터 다시 맞추겠습니다.", dur=12, tag="수정 중")
        x = r.choice(talk.PRAISE)
        g = {"senior": D.pick_praise([x_["senior"] for x_ in ss])} if D else r.choice(ss)
        if D:
            D.praised(f"head_{did}", g["senior"])
        add(at(day, "16:20", k * 5), "praise", f"head_{did}", g["senior"], x[0], dur=2, dlg=[["A", x[0]], ["B", x[1]]])
    # 장전 확정
    for k, s in enumerate(desks["consumer"]):
        if s["market"] == "PA":
            add(at(day, "16:15", k), "work_start", s["senior"], None, f"{s['name']} 장전 점검합니다.", dur=20)
    add(at(day, "16:40"), "forecast_publish", "quant_0", "quant_room", "파리 3종목 장전 확정 게시.")
    if is_trading_day("US", day):
        add(at(day, "23:12"), "forecast_publish", next(x["id"] for x in roster.values() if x["dept"] == "Quant" and wd in x.get("nights", [])),
        "quant_room", "미국 20종목 장전 확정 게시.")
    # 야간조는 그날 낮과 다음 날 낮에 쉰다. 낮 이벤트에서 뺀다
    off = lambda i, t: roster.get(i, {}).get("away") or (t[11:13] < "20" and {wd, wd - 1} & set(roster.get(i, {}).get("nights", [])))  # 해외에 나가 있는 사람은 본사 일정에서 뺀다
    out = []
    for e in E:
        if off(e["actor"], e["t"]) or off(e["target"], e["t"]):
            continue
        if "with_" in e:
            keep = [i for i in e["with_"] if not off(i, e["t"])]
            if "dlg" in e and e["type"] == "meeting":  # 빠진 사람 번호를 당기고 그 사람 대사는 뺀다
                num = {str(k): str(keep.index(i)) for k, i in enumerate(e["with_"]) if i in keep}
                e["dlg"] = [[num.get(w, w), x] for w, x in e["dlg"] if not w.isdigit() or w in num]
            e["with_"] = keep
        out.append(e)
    return sorted(out, key=lambda e: e["t"])


def demo_saturday(day, roster, stocks, r, D=None):
    E = []
    add = lambda *a, **k: E.append(ev(*a, demo=True, **k))
    for i in range(3):
        add(at(day, "08:40", i * 3), "work_start", f"quant_{i}", None, "주간 채점 집계 돌립니다.", dur=18)
    worst = r.sample(stocks, 3)
    add(at(day, "09:10"), "meeting", "qh", "score_room", "오차 큰 사례부터 봅시다.", dur=40,
        with_=["quant_1", "ta_0"] + [s["senior"] for s in worst], title="주간 오차 분석 회의")
    for k, s in enumerate(worst):
        add(at(day, "09:55", k * 6), "work_start", s["senior"], None, "경위서와 교훈 정리합니다.", dur=25)
    for i in range(5):
        add(at(day, "10:00", i * 2), "work_start", f"hr_{i}", None, "주간 평가표 정리합니다.", dur=35)
    add(at(day, "10:40"), "meeting", "hr_0", "edu_room", "교훈 주입 목록 확정합시다.", dur=20,
        with_=["hr_1", "hr_2", "hr_3"], title="HR 주간 평가")
    add(at(day, "10:30"), "meeting", "lab_head", "lab_meeting", "주간 연구 노트 순번 확인합시다.", dur=30,
        with_=[f"lab_{i}" for i in range(9)], title="연구소 주간 회의")
    add(at(day, "11:10"), "meeting", "lab_6", "a2_meeting", "해외 사무소 주간 동향 받겠습니다.", dur=25,
        with_=["lab_head"], title="해외 사무소 화상 회의")
    for i in range(5):
        add(at(day, "10:20", i * 3), "work_start", f"comp_{i}", None, "주간 감사 항목 점검합니다.", dur=40)
    add(at(day, "11:40"), "report_queue", "audit_head", "chairman", "회장님 감사 보고 대기합니다.", dur=3)
    add(at(day, "11:44"), "report", "audit_head", "chairman", "주간 감사 보고드립니다.", dur=6)
    add(at(day, "11:51"), "approve", "chairman", "audit_head", "확인했습니다. 원칙대로.")
    good = {"senior": D.pick_praise([s["senior"] for s in stocks])} if D else r.choice(stocks)
    if D:
        D.praised("cio", good["senior"])
    add(at(day, "13:30"), "praise", "cio", good["senior"], "이번 주 일이 가장 깔끔했어요. 수고했어요.")
    return sorted(E, key=lambda e: e["t"])


def write_day(day, real):
    """그날 파일에 실제 기록을 쌓고(추가 전용), 시연 시나리오는 매번 같은 값으로 다시 만든다."""
    p = DATA / "events" / f"{day.isoformat()}.json"
    old = read_json(p, {"real": []})
    seen = {(e["t"], e["type"], e["actor"], e.get("text")) for e in old["real"]}
    merged = old["real"] + [e for e in real if (e["t"], e["type"], e["actor"], e.get("text")) not in seen]
    import society
    roster = read_json(COMPANY / "roster.json")
    stocks = read_json(COMPANY / "universe.json")["stocks"]
    society.backfill(roster, stocks, day)
    from common import now_kst
    n = now_kst()
    cut = n.hour * 60 + n.minute if day == n.date() else None  # 오늘은 지금까지 일어난 일만
    if day > n.date():
        return None
    demo, _ = society.simulate(day, roster, stocks, cut)
    out = {"date": day.isoformat(), "real": sorted(merged, key=lambda e: e["t"]), "demo": demo}
    for e in out["demo"]:
        if "with_" in e:
            e["with"] = e.pop("with_")
    write_json(p, out)
    return out
