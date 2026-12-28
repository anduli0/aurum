"""이벤트 기록. 실제 실행 기록(real)과, 아직 가동되지 않은 AI 부서의 시연 시나리오(demo)를 구분해 쓴다.

- real: 스크립트가 실제로 한 일. t(연출 시각)는 run_t(실제 실행 시각)보다 앞서지 않는다.
- demo: 로드맵 2~3단계(AI 부서) 가동 전, 화면 연출을 보이기 위한 시나리오. 화면에 '시연'으로 표시하고,
  수치와 실제 사건을 담지 않는다(voice-style.md C-1). 가동 후에는 실제 기록으로 대체된다.
"""
import datetime as dt

from common import COMPANY, DATA, KST, read_json, rng, write_json


def ev(t, typ, actor, target=None, text="", **kw):
    return {"t": t, "type": typ, "actor": actor, "target": target, "text": text, **kw}


def at(day, hm, plus=0):
    h, m = map(int, hm.split(":"))
    return (dt.datetime.combine(day, dt.time(h, m), KST) + dt.timedelta(minutes=plus)).isoformat(timespec="minutes")


def demo_day(day):
    roster = {s["id"]: s for s in read_json(COMPANY / "roster.json")["staff"]}
    stocks = read_json(COMPANY / "universe.json")["stocks"]
    r = rng("demo", day.isoformat())
    E = []
    add = lambda *a, **k: E.append(ev(*a, demo=True, **k))
    wd = day.weekday()
    if wd == 6:
        return []
    if wd == 5:
        return demo_saturday(day, roster, stocks, r)

    desks = {}
    for s in stocks:
        desks.setdefault(s["desk"], []).append(s)
    # 아침 결재: 종목팀 → 과장
    for did, ss in desks.items():
        head = f"head_{did}"
        add(at(day, "06:18"), "work_start", head, None, "데스크 아침 점검 시작합시다.", dur=20)
        for k, s in enumerate(ss):
            sr, a1, a2 = s["team"]
            nm = s["name"]
            for a in (sr, a1, a2):
                add(at(day, "06:20", r.randint(0, 4)), "work_start", a, None, f"{nm} 아침 점검 시작합니다.", dur=18, ref=f"#/stock/{s['ticker']}")
            add(at(day, "06:28", r.randint(0, 6)), "consult", a1, sr, "재무 항목 점검 끝났습니다.", dur=4)
            add(at(day, "06:34", r.randint(0, 6)), "consult", a2, sr, "공시 변동 없는지 확인했습니다.", dur=4)
            q = at(day, "06:42", k * 3)
            add(q, "report_queue", sr, head, f"{nm} 점검안 보고 대기합니다.", dur=k * 3 + 1)
            add(at(day, "06:43", k * 3 + 1), "report", sr, head, f"{nm} 아침 점검 보고드립니다.", dur=2)
            if r.random() < 0.22:
                add(at(day, "06:45", k * 3 + 1), "reject", head, sr, "반증 조건이 없습니다. 보완하세요.", reason="반려 기준 ③")
                add(at(day, "06:46", k * 3 + 1), "work_start", sr, None, "지적된 곳만 고치겠습니다.", dur=8)
                add(at(day, "06:55", k * 3), "report", sr, head, f"{nm} 수정본 다시 보고드립니다.", dur=2)
                add(at(day, "06:57", k * 3), "approve", head, sr, "됐어요. 올립시다.")
            else:
                add(at(day, "06:45", k * 3 + 1), "approve", head, sr, "좋아요. 통과입니다.")
    # 과장 → CIO, 거시 과장 → 수석 이코노미스트 (층 이동)
    for k, did in enumerate(desks):
        head = f"head_{did}"
        add(at(day, "07:00", k * 2), "report_queue", head, "cio", "CIO님께 데스크 요약 보고 대기.", dur=k * 2 + 1)
        add(at(day, "07:01", k * 2 + 1), "report", head, "cio", "데스크 요약 보고드립니다.", dur=2)
        add(at(day, "07:03", k * 2 + 1), "approve", "cio", head, "확인했습니다. 원고에 넣읍시다.")
    for i in range(1, 13):
        add(at(day, "06:20", r.randint(0, 5)), "work_start", f"macro_{i}", None, "담당 지표 점검 시작합니다.", dur=22)
    add(at(day, "06:50"), "meeting", "head_macro", "macro_meeting", "거시 판단 하나로 묶읍시다.",
        dur=12, with_=[f"macro_{i}" for i in range(1, 13)], title="거시 아침 조율")
    add(at(day, "07:04"), "report", "head_macro", "ce", "오늘 거시 판단 보고드립니다.", dur=3)
    add(at(day, "07:07"), "approve", "ce", "head_macro", "보수적으로 갑시다. 통과.")
    # 컴플라이언스 관문
    add(at(day, "07:10"), "work_start", "comp_1", None, "통합 원고 팩트체크 시작합니다.", dur=8)
    add(at(day, "07:10"), "work_start", "comp_0", None, "조정 크기 상한 점검합니다.", dur=8)
    add(at(day, "07:19"), "report", "comp_1", "audit_head", "관문 점검 결과 보고드립니다.", dur=2)
    add(at(day, "07:21"), "approve", "audit_head", "comp_1", "예외 없습니다. 통과.")
    # 10F 보고 회의
    add(at(day, "07:23"), "meeting", "cio", "board_room", "오늘 결론부터 보고드립니다.", dur=12,
        with_=["chairman", "vc", "ce", "qh", "audit_head", "head_macro"], title="AURUM 데일리 보고 회의")
    add(at(day, "07:36"), "approve", "vc", "cio", "제목과 결론 맞습니다. 올리세요.")
    add(at(day, "07:38"), "approve", "chairman", "vc", "결론 한 문장, 좋습니다. 발행.")
    add(at(day, "07:41"), "report_publish", "admin_2", "library", "AURUM 데일리 발행 처리합니다.")
    add(at(day, "07:46"), "report", "chair_sec3", "chairman", "오너 브리핑 다섯 줄 올렸습니다.", dur=3)

    # 낮 심층: 순번 4종목
    picks = r.sample(stocks, 4)
    for k, s in enumerate(picks):
        sr, a1, a2 = s["team"]
        head = f"head_{s['desk']}"
        room = {"bigtech": "f5_meeting", "growth": "f5_meeting", "consumer": "f4_meeting", "health": "f4_meeting",
                "semi": "semi_meeting"}[s["desk"]]
        t0 = 9 * 60 + 40 + k * 70
        hm = f"{t0 // 60:02d}:{t0 % 60:02d}"
        add(at(day, hm), "meeting", sr, room, f"{s['name']} 심층 점검 회의 시작합시다.", dur=25,
            with_=[a1, a2, head], title=f"{s['name']} 심층 분석")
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
    # 칭찬 · 질책 (규칙 발동 시뮬레이션, 수치 없음)
    good, bad = r.sample(stocks, 2)
    add(at(day, "14:20"), "praise", f"head_{good['desk']}", good["senior"], "반려 없는 한 주였어요. 수고했어요.")
    add(at(day, "14:40"), "reprimand", f"head_{bad['desk']}", bad["senior"], "출처 주소가 안 열립니다. 경위서 올리세요.")
    add(at(day, "14:45"), "work_start", bad["senior"], None, "경위서 작성하겠습니다.", dur=20)
    if r.random() < 0.6:
        add(at(day, "11:20"), "client_request", "client_1", "client_desk", "종목 요청서 접수했습니다.", dur=6)
        add(at(day, "11:30"), "consult", "client_1", "client_head", "요청 형식 검사 끝났습니다.", dur=5)
    # 장전 확정
    for k, s in enumerate(desks["consumer"]):
        if s["market"] == "PA":
            add(at(day, "16:15", k), "work_start", s["senior"], None, f"{s['name']} 장전 점검합니다.", dur=20)
    add(at(day, "16:40"), "forecast_publish", "quant_0", "quant_room", "파리 3종목 장전 확정 게시.")
    for k, s in enumerate(x for x in stocks if x["market"] == "US"):
        add(at(day, "22:40", k % 8), "work_start", s["senior"], None, f"{s['name']} 장전 점검합니다.", dur=22)
    add(at(day, "23:12"), "forecast_publish", "quant_0", "quant_room", "미국 20종목 장전 확정 게시.")
    return sorted(E, key=lambda e: e["t"])


def demo_saturday(day, roster, stocks, r):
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
    good = r.choice(stocks)
    add(at(day, "13:30"), "praise", "cio", good["senior"], "이번 주 반려가 없었어요. 수고했어요.")
    return sorted(E, key=lambda e: e["t"])


def write_day(day, real):
    """그날 파일에 실제 기록을 쌓고(추가 전용), 시연 시나리오는 매번 같은 값으로 다시 만든다."""
    p = DATA / "events" / f"{day.isoformat()}.json"
    old = read_json(p, {"real": []})
    seen = {(e["t"], e["type"], e["actor"], e.get("text")) for e in old["real"]}
    merged = old["real"] + [e for e in real if (e["t"], e["type"], e["actor"], e.get("text")) not in seen]
    out = {"date": day.isoformat(), "real": sorted(merged, key=lambda e: e["t"]), "demo": demo_day(day)}
    for e in out["demo"]:
        if "with_" in e:
            e["with"] = e.pop("with_")
    write_json(p, out)
    return out
