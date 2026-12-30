"""직원 명부(roster.json)와 층 구성(floors.json)을 만든다. 같은 입력이면 언제나 같은 결과."""
import staffing
from common import COMPANY, read_json, rng, write_json

W = 1300                  # 층 평면의 최대 너비
CORR_H = 70               # 복도
TALL, LOW = 315, 222      # 방 높이: 자리가 여러 줄인 층과 아닌 층
TALL_TOP, TALL_BOT = {"7F", "6F", "5F", "4F"}, {"5F", "4F"}
X0 = 92                   # 엘리베이터 오른쪽부터 방을 놓는다

# ---------- 층 안내도 (화면기획서.md 단일 출처) ----------
FLOORS = [
    ("PH", "회장실", "회장 집무실, 비서실, 접견실", [
        ("top", "chair_office", "회장 집무실", "office", 470),
        ("top", "reception_room", "접견실", "meeting", 330),
        ("bot", "chair_sec", "비서실", "team", 380),
        ("bot", "ph_lounge", "라운지", "pantry", 300)]),
    ("11F", "임원층", "부회장실, C-Level 3실", [
        ("top", "vc_office", "부회장실", "office", 320),
        ("top", "cio_office", "CIO실", "office", 240),
        ("top", "ce_office", "수석 이코노미스트실", "office", 240),
        ("bot", "qh_office", "퀀트 총괄실", "office", 260),
        ("bot", "vc_sec", "부회장 비서실", "team", 280),
        ("bot", "exec_meeting", "임원 회의실", "meeting", 320)]),
    ("10F", "대회의실", "통합 리포트 보고 회의실, 보고 대기 라운지", [
        ("top", "board_room", "통합 리포트 보고 회의실", "meeting", 720),
        ("top", "board_pantry", "탕비실", "pantry", 260),
        ("bot", "wait_lounge", "보고 대기 라운지", "lounge", 520)]),
    ("9F", "컴플라이언스", "감사본부장실, Risk 관리, 내부규칙 심의, 고충, 감사", [
        ("top", "audit_office", "감사본부장실", "office", 320),
        ("top", "audit_sec", "비서실", "team", 260),
        ("top", "gate_room", "팩트체크 관문실", "meeting", 300),
        ("bot", "compliance", "컴플라이언스 부문", "team", 520),
        ("bot", "c9_pantry", "탕비실", "pantry", 240)]),
    ("8F", "퀀트 · 기술적분석", "예측 집계실, 기술적분석 데스크, 채점실", [
        ("top", "quant_room", "예측 집계실", "board", 560),
        ("top", "ta_desk", "기술적분석 데스크", "team", 300),
        ("bot", "score_room", "채점실", "meeting", 360),
        ("bot", "q8_pantry", "탕비실", "pantry", 240)]),
    ("7F", "RA 거시 · 유가", "거시 Risk, FED, 자본시장, 지표통계, 선물, 외환, 섹터·산업, 부동산, 유가 분석팀", [
        ("top", "macro_desk", "거시 데스크", "team", 760),
        ("top", "macro_head", "거시 과장실", "office", 260),
        ("bot", "oil_desk", "유가 분석팀", "team", 400),
        ("bot", "macro_meeting", "거시 회의실", "meeting", 340),
        ("bot", "m7_pantry", "탕비실", "pantry", 240)]),
    ("6F", "RA 미시 Ⅲ", "반도체 데스크 (6종목)", [
        ("top", "semi_desk", "반도체 데스크", "team", 660),
        ("top", "semi_head", "반도체 과장실", "office", 260),
        ("bot", "semi_meeting", "반도체 회의실", "meeting", 340),
        ("bot", "s6_pantry", "탕비실", "pantry", 240)]),
    ("5F", "RA 미시 Ⅱ", "빅테크·플랫폼 데스크 (5종목), 신성장 데스크 (4종목)", [
        ("top", "bigtech_desk", "빅테크·플랫폼 데스크", "team", 660),
        ("top", "bigtech_head", "빅테크 과장실", "office", 210),
        ("top", "growth_head", "신성장 과장실", "office", 210),
        ("bot", "growth_desk", "신성장 데스크", "team", 460),
        ("bot", "f5_meeting", "회의실", "meeting", 300),
        ("bot", "f5_pantry", "탕비실", "pantry", 200)]),
    ("4F", "RA 미시 Ⅰ", "소비재·럭셔리 데스크 (5종목), 헬스케어 데스크 (3종목)", [
        ("top", "consumer_desk", "소비재·럭셔리 데스크", "team", 660),
        ("top", "consumer_head", "소비재 과장실", "office", 210),
        ("top", "health_head", "헬스케어 과장실", "office", 210),
        ("bot", "health_desk", "헬스케어 데스크", "team", 440),
        ("bot", "f4_meeting", "회의실", "meeting", 320),
        ("bot", "f4_pantry", "탕비실", "pantry", 220)]),
    ("3F", "규제·뉴스 · 여론 · 신종목발굴", "감독·규제·정치·법률·뉴스 데스크, 여론 분석팀(주요 인사 발언 추적), 신종목발굴팀", [
        ("top", "reg_desk", "규제·뉴스 데스크", "team", 380),
        ("top", "sns_desk", "여론 분석팀", "team", 440),
        ("top", "scout_desk", "신종목발굴팀", "team", 260),
        ("bot", "f3_meeting", "회의실", "meeting", 320),
        ("bot", "f3_pantry", "탕비실", "pantry", 240)]),
    ("2F", "HR · 행정/서무", "성과평가·보상, 교육, 조직·승진·배치, 채용·구조조정, 조직문화, 행정/서무", [
        ("top", "hr_desk", "HR", "team", 460),
        ("top", "admin_desk", "행정/서무", "team", 260),
        ("bot", "edu_room", "교육실", "meeting", 340),
        ("bot", "f2_pantry", "탕비실", "pantry", 240)]),
    ("1F", "로비 · 클라이언트", "안내 데스크, 클라이언트팀 창구, 리포트 라이브러리, 고객 라운지", [
        ("top", "info_desk", "안내 데스크", "reception", 280),
        ("top", "client_desk", "클라이언트팀 창구", "team", 400),
        ("bot", "library", "리포트 라이브러리", "library", 400),
        ("bot", "client_lounge", "고객 라운지", "lounge", 360)]),
    ("B1", "데이터센터", "수집 서버실, 운영 상황판", [
        ("top", "server_room", "수집 서버실", "server", 520),
        ("top", "ops_desk", "운영 상황판", "team", 400),
        ("bot", "b1_store", "자재실", "pantry", 260)]),
    ("A2", "연구소 해외 사무소", "상황실 (런던, 싱가포르, 파리, 뉴욕, 프랑크푸르트, 하노이, 베이징, 도쿄)", [
        ("top", "situation_room", "상황실", "video", 760),
        ("bot", "a2_meeting", "화상 회의실", "meeting", 340),
        ("bot", "a2_pantry", "탕비실", "pantry", 240)]),
    ("A1", "연구소", "연구소장실, 연구실 9개", [
        ("top", "lab_head", "연구소장실", "office", 300),
        ("top", "lab_sec", "비서실", "team", 260),
        ("top", "lab_meeting", "세미나실", "meeting", 320),
        ("bot", "labs", "연구실 9개", "team", 700)]),
]

FIRST_M = ["Adrian", "Benedict", "Caspian", "Declan", "Elliot", "Felix", "Gideon", "Harrison", "Ivo", "Jasper",
           "Kieran", "Lionel", "Magnus", "Nolan", "Oscar", "Percival", "Quentin", "Rowan", "Silas", "Theo",
           "Ulric", "Vaughn", "Wesley", "Xavier", "Yannick", "Zane", "Arlo", "Bram", "Cyril", "Dorian",
           "Emery", "Fabian", "Grady", "Hugo", "Ignatius", "Jude", "Kenji", "Leander", "Marlow", "Niall",
           "Otis", "Pierce", "Rafferty", "Sebastian", "Tobias", "Wilder", "Anselm", "Bastian", "Conrad", "Ellis"]
FIRST_F = ["Ada", "Beatrix", "Camille", "Delphine", "Edith", "Florence", "Genevieve", "Hollis", "Iris", "Juliet",
           "Katarina", "Lorelei", "Margot", "Noemi", "Ophelia", "Priya", "Rosalind", "Saoirse", "Tamsin", "Vivienne",
           "Willa", "Yara", "Zelda", "Amara", "Blythe", "Celeste", "Daphne", "Elodie", "Fleur", "Greer",
           "Helena", "Imogen", "Josephine", "Linnea", "Mirabel", "Nadia", "Odette", "Petra", "Quinn", "Romy",
           "Sloane", "Thea", "Una", "Verity", "Wren", "Ines", "Marisol", "Clementine", "Astrid", "Leonie"]
LAST = ["Ainsworth", "Blackwood", "Carrow", "Davenport", "Ellery", "Fairfax", "Greaves", "Halloway", "Ingram", "Jessop",
        "Kingsley", "Lockhart", "Montague", "Northcott", "Oakes", "Pembroke", "Radcliffe", "Sterling", "Thorne", "Underhill",
        "Vance", "Whitmore", "Yardley", "Ashcombe", "Bellamy", "Crane", "Dunmore", "Everly", "Finch", "Gresham",
        "Hale", "Iverson", "Kessler", "Larkspur", "Merriweather", "Nightingale", "Ormond", "Prescott", "Rook", "Sinclair",
        "Talbot", "Vale", "Wexford", "Asquith", "Bramwell", "Cavendish", "Delacroix", "Ferrars", "Holt", "Marchetti",
        "Okafor", "Park", "Takeda", "Moreau", "Lindqvist", "Novak", "Haddad", "Castellano", "Reyes", "Kowalski"]


def build():
    uni = read_json(COMPANY / "universe.json")
    stocks, desks = uni["stocks"], {d["id"]: d for d in uni["desks"]}
    staff, used = [], set()

    def name(gender, r):
        while True:
            n = f"{r.choice(FIRST_M if gender == 'm' else FIRST_F)} {r.choice(LAST)}"
            if n not in used:
                used.add(n)
                return n

    def add(sid, title, rank, dept, room, fixed=None, gender=None, cover=None, exec_=False, new_hire=False, desk=None):
        r = rng("staff", sid)
        g = gender or r.choice("mf")
        nm = fixed or name(g, r)
        used.add(nm)
        new = new_hire or rank == "리서치 어시스턴트"
        look = staffing.look(g, exec_ or rank in ("회장", "부회장"), r)
        base = {"회장": 95, "부회장": 88, "C-Level": 80, "연구소장": 76, "감사본부장": 78, "과장": 66,
                "수석 애널리스트": 56, "팀장": 54, "애널리스트": 40, "매니저": 38, "비서": 34, "연구원": 44, "리서치 어시스턴트": 22}.get(rank, 40)
        if dept == "연구소":
            base -= 4
        staff.append({
            "id": sid, "name": nm, "title": title, "rank": rank, "dept": dept, "room": room,
            "new": new, **staffing.make(sid, title, rank, dept, desk, r, new),
            "tendency": {"optimism": round(r.uniform(-1, 1), 2), "trend": round(r.uniform(-1, 1), 2),
                         "risk": round(r.uniform(0, 1), 2), "conviction": round(r.uniform(0, 1), 2)},
            "look": look,
            "cover": cover or [], "power": max(5, min(99, base + r.randint(-5, 5))),
            "rel": {"mentor": None, "mentees": [], "rival": None, "collab": []},
        })
        return sid

    # 회장실 · 임원
    add("chairman", "회장", "회장", "회장실", "chair_office", "Victor Aldridge", "m")
    for i, t in enumerate(["일정 조율 비서", "업무 분장 비서", "업무 보고 비서"]):
        add(f"chair_sec{i+1}", t, "비서", "회장실", "chair_sec")
    add("vc", "부회장", "부회장", "본부", "vc_office", "Eleanor Whitlock", "f")
    for i in range(2):
        add(f"vc_sec{i+1}", "부회장 비서", "비서", "본부", "vc_sec")
    add("cio", "CIO", "C-Level", "본부", "cio_office", "Daniel Mercer", "m", exec_=True)
    add("ce", "수석 이코노미스트", "C-Level", "본부", "ce_office", "Serena Voss", "f", exec_=True)
    add("qh", "퀀트 총괄", "C-Level", "본부", "qh_office", "Julian Hartley", "m", exec_=True)

    # 미시
    heads = {"bigtech": ("빅테크·플랫폼 과장", "Ryan Calloway", "m"), "semi": ("반도체 과장", "Hazel Brennan", "f"),
             "growth": ("신성장 과장", "Chloe Ashford", "f"), "consumer": ("소비재·럭셔리 과장", "Sophie Laurent", "f"),
             "health": ("헬스케어 과장", "Owen Pryce", "m")}
    for did, (t, nm, g) in heads.items():
        add(f"head_{did}", t, "과장", "RA 미시", f"{did}_head", nm, g, desk=did, cover=[s["ticker"] for s in stocks if s["desk"] == did])
    for s in stocks:
        tk, nm, did = s["ticker"].lower(), s["name"], s["desk"]
        room = f"{did}_desk"
        sr = add(f"{tk}_sr", f"{nm} 수석", "수석 애널리스트", "RA 미시", room, desk=did, cover=[s["ticker"]])
        a1 = add(f"{tk}_fin", f"{nm} 재무 담당 애널리스트", "애널리스트", "RA 미시", room, desk=did, cover=[s["ticker"]])
        a2 = add(f"{tk}_biz", f"{nm} 사업 담당 애널리스트", "애널리스트", "RA 미시", room, desk=did, cover=[s["ticker"]])
        s["senior"], s["team"] = sr, [sr, a1, a2]

    # 거시 · 규제 · 기술 · 퀀트 · 기타 본부
    add("head_macro", "거시 과장", "과장", "RA 거시", "macro_head", "Henry Caldwell", "m")
    for k in ["거시 Risk", "FED", "인수·합병", "주식·밸류에이션", "배당", "지수", "펀드", "지표통계", "선물", "외환", "섹터·산업", "부동산"]:
        add(f"macro_{len([x for x in staff if x['dept'] == 'RA 거시'])}", f"{k} 담당", "애널리스트", "RA 거시", "macro_desk")
    for i, k in enumerate(["규제·뉴스 데스크장", "감독·법률 담당", "정치·뉴스 담당"]):
        add(f"reg_{i}", k, "수석 애널리스트" if i == 0 else "애널리스트", "규제·뉴스", "reg_desk")
    for i, k in enumerate(["기술적분석 수석", "기술적분석 애널리스트"]):
        add(f"ta_{i}", k, "수석 애널리스트" if i == 0 else "애널리스트", "기술적분석", "ta_desk")
    for i, k in enumerate(["집계 담당 퀀트", "채점 담당 퀀트", "구간 보정 담당 퀀트"]):
        add(f"quant_{i}", k, "애널리스트", "Quant", "quant_room")
    # 2026-12-31 신설: 유가 분석팀, 여론 분석팀
    for i, k in enumerate(["유가 분석팀장", "원유 수급 담당", "에너지 지정학 담당"]):
        add(f"oil_{i}", k, "팀장" if i == 0 else "애널리스트", "유가 분석", "oil_desk", new_hire=True)
    for i, k in enumerate(["여론 분석팀장", "정책 인사 발언 담당", "빅테크·AI 경영진 발언 담당", "SNS 데이터 담당"]):
        add(f"sns_{i}", k, "팀장" if i == 0 else "애널리스트", "여론 분석", "sns_desk", new_hire=True)
    for i, k in enumerate(["신종목발굴 팀장", "신종목발굴 매니저"]):
        add(f"scout_{i}", k, "팀장" if i == 0 else "매니저", "신종목발굴", "scout_desk")
    add("client_head", "클라이언트팀장", "팀장", "클라이언트", "client_desk", "Harper Quinn", "f")
    add("client_1", "접수·회신 매니저", "매니저", "클라이언트", "client_desk")
    add("client_2", "편입·편출 매니저", "매니저", "클라이언트", "client_desk")
    for i, k in enumerate(["HR 팀장", "성과평가·보상 담당", "교육 담당", "조직·배치 담당", "조직문화 담당"]):
        add(f"hr_{i}", k, "팀장" if i == 0 else "매니저", "HR", "hr_desk")
    add("admin_0", "서무 매니저", "매니저", "행정/서무", "admin_desk")
    add("admin_1", "운영 매니저", "매니저", "행정/서무", "ops_desk")
    add("admin_2", "배포 매니저", "매니저", "행정/서무", "ops_desk")

    # 연구소
    add("lab_head", "연구소장", "연구소장", "연구소", "lab_head", "Nora Ellison", "f")
    for i in range(2):
        add(f"lab_sec{i+1}", "연구소장 비서", "비서", "연구소", "lab_sec")
    for i, k in enumerate(["통계·데이터사이언스", "컴퓨터공학·AI·보안", "경제학", "경영학", "법학·정책학", "국제기구",
                           "언론·미디어", "심리·정치·지리학", "철학"]):
        add(f"lab_{i}", f"{k} 연구실장", "연구원", "연구소", "labs")
    for i, c in enumerate(["런던", "싱가포르", "파리", "뉴욕", "프랑크푸르트", "하노이", "베이징", "도쿄"]):
        add(f"office_{i}", f"{c} 사무소장", "연구원", "연구소", "situation_room")

    # 컴플라이언스
    add("audit_head", "감사본부장", "감사본부장", "컴플라이언스", "audit_office", "Gregory Stroud", "m")
    for i in range(2):
        add(f"audit_sec{i+1}", "감사본부장 비서", "비서", "컴플라이언스", "audit_sec")
    for i, k in enumerate(["Risk 관리 담당", "내부규칙 심의 담당", "직원 고충 담당", "합목적성 감사 담당", "효율성 감사 담당"]):
        add(f"comp_{i}", k, "매니저", "컴플라이언스", "compliance")

    # 애널리스트마다 자료 수집과 기초 분석을 나눠 맡는 리서치 어시스턴트를 한 명씩 붙인다
    helped = [s for s in staff if s["rank"] == "애널리스트"]
    for s in helped:
        t = s["title"].replace(" 애널리스트", "").replace(" 담당 퀀트", " 퀀트").replace(" 담당", "")
        add(f"{s['id']}_ra", f"{t} 리서치 어시스턴트", "리서치 어시스턴트", s["dept"], s["room"], cover=s["cover"],
            desk=next((x["desk"] for x in stocks if x["ticker"] in s["cover"]), None))
    by = {s["id"]: s for s in staff}
    # 야간조: 미국 장(22:30~05:00 KST)을 두 종목에 한 명꼴로 돌아가며 지킨다. nights 는 근무하는 밤의 요일(월=0 … 금=4)
    for i, s in enumerate(x for x in stocks if x["market"] == "US"):
        crew = [s["team"][1], s["team"][2] + "_ra", s["team"][2], s["team"][1] + "_ra"]
        for k, n in enumerate(n for n in range(5) if (n + i) % 2 == 0):
            by[crew[(i // 2 + k) % 4]].setdefault("nights", []).append(n)
    for sid, n in (("quant_0_ra", [0, 3]), ("quant_1_ra", [1, 4]), ("quant_2_ra", [2])):
        by[sid]["nights"] = n

    # 관계: 사수·부사수, 경쟁, 협력 (화면 연출에만 쓰고 수치 가중에는 쓰지 않는다)
    def link(mentor, mentee):
        by[mentee]["rel"]["mentor"] = mentor
        by[mentor]["rel"]["mentees"].append(mentee)

    for s in helped:
        link(s["id"], f"{s['id']}_ra")
    for s in helped:
        if s["id"].startswith(("oil_", "sns_")):
            link(s["id"][:3] + "_0", s["id"])

    for s in stocks:
        sr, a1, a2 = s["team"]
        link(sr, a1), link(sr, a2), link(f"head_{s['desk']}", sr)
        by[a1]["rel"]["collab"].append(a2), by[a2]["rel"]["collab"].append(a1)
    for did in heads:
        link("cio", f"head_{did}")
    for did in heads:
        srs = [s["senior"] for s in stocks if s["desk"] == did]
        for i, sid in enumerate(srs):
            by[sid]["rel"]["rival"] = srs[(i + 1) % len(srs)]
    pairs = [("cio", "ce"), ("head_bigtech", "head_semi"), ("head_growth", "head_consumer"),
             ("head_health", "head_macro"), ("lab_head", "cio"), ("ta_0", "nvda_sr"), ("qh", "lab_0")]
    for a, b in pairs:
        by[a]["rel"]["rival"] = b
        by[b]["rel"]["rival"] = by[b]["rel"]["rival"] or a
    for i, s in enumerate(stocks):
        by[s["senior"]]["rel"]["collab"].append(f"macro_{1 + i % 12}")
    link("vc", "cio"), link("vc", "ce"), link("vc", "qh"), link("chairman", "vc")
    link("head_macro", "macro_1"), link("lab_head", "lab_0"), link("audit_head", "comp_0")

    floors = layout(by)
    roster = {"generated_from": "my-company.md §2, §10 / scripts/company.py", "power_note": "초기 배정값 (주간 채점 가동 전)",
              "staff": staff}
    write_json(COMPANY / "roster.json", roster)
    write_json(COMPANY / "floors.json", floors)
    uni["stocks"] = stocks
    write_json(COMPANY / "universe.json", uni)
    write_json(COMPANY / "culture.json", {
        **staffing.CULTURE, "practice": staffing.PRACTICE, "smalltalk": staffing.SMALLTALK,
        "watchlist": [{"name": n, "group": g, "tickers": t} for n, g, _, t in staffing.WATCHLIST],
        "hr_news": [
            {"date": staffing.HIRED, "title": "유가 분석팀 신설", "text": "7F에 유가 분석팀 3명을 새로 뽑았다. 원유 트레이딩과 에너지 리서치 경력자로 채웠다."},
            {"date": staffing.HIRED, "title": "여론 분석팀 신설", "text": "3F에 여론 분석팀 4명을 새로 뽑았다. 주요 인사의 공개 발언을 매일 모아 방향과 의도를 읽는다."},
            {"date": staffing.HIRED, "title": f"리서치 어시스턴트 {len(helped)}명 채용", "text": "애널리스트마다 한 명씩 붙여 자료 수집과 기초 분석을 나눠 맡긴다."},
            {"date": staffing.HIRED, "title": "업무와 전공·경력 재배치", "text": "전 직원의 전공과 경력을 맡은 일에 맞췄다. 금융감독당국, 중앙은행, 경제학·통계학 교수, 반도체 엔지니어, 스타트업 출신이 해당 업무에 배치됐다."}]})
    return roster, floors


def layout(by):
    """방 직사각형, 자리 좌표, 문, 대기 의자, 회의 좌석을 정한다."""
    room_members = {}
    for s in sorted(by.values(), key=lambda s: -s["power"]):  # 파워가 높을수록 창가(위쪽 줄 앞자리)
        room_members.setdefault(s["room"], []).append(s["id"])
    out = []
    for fid, name, desc, rooms in FLOORS:
        x_top = x_bot = X0
        CORR_Y = 20 + (TALL if fid in TALL_TOP else LOW)
        H = CORR_Y + CORR_H + (TALL if fid in TALL_BOT else LOW) + 20
        rs = []
        for row, rid, rname, rtype, w in rooms + [("bot", f"wc_{fid}", "화장실", "wc", 96)]:
            if row == "top":
                rect = [x_top, 20, w, CORR_Y - 20]
                x_top += w + 10
                door = [rect[0] + w // 2, CORR_Y]
            else:
                rect = [x_bot, CORR_Y + CORR_H, w, H - 20 - CORR_Y - CORR_H]
                x_bot += w + 10
                door = [rect[0] + w // 2, CORR_Y + CORR_H]
            assert rect[0] + rect[2] <= W - 10, (fid, rid)
            room = {"id": rid, "name": rname, "type": rtype, "row": row, "rect": rect, "door": door}
            if rid in staffing.VIBE:
                v = staffing.VIBE[rid]
                room["vibe"] = {"chat": v[0], "mood": v[1], "lines": v[2]}
            members = room_members.get(rid, [])
            room["seats"] = seats(room, members, by)
            if rtype == "office":
                x, y, w_, h_ = rect
                room["visit"] = [x + w_ // 2, min(y + h_ // 2 + 78, y + h_ - 16)]
                side = 1 if row == "top" else -1
                room["wait"] = [[door[0] + 66 + i * 30, door[1] + side * 14] for i in range(4)]
            if rtype in ("meeting", "board", "lounge", "video", "library", "pantry", "reception", "server", "wc"):
                room["spots"] = spots(room)
            rs.append(room)
        fw = max(r["rect"][0] + r["rect"][2] for r in rs) + (110 if fid == "1F" else 16)  # 층마다 방 끝까지만 그린다. 1F는 오른쪽 끝이 정문
        out.append({"id": fid, "name": name, "desc": desc, "w": fw, "h": H, "corridor": [CORR_Y, CORR_H],
                    "elevator": [40, CORR_Y + CORR_H // 2], "rooms": rs})
    return {"generated_from": "화면기획서.md 층 안내도 / scripts/company.py", "floors": out}


def seats(room, members, by):
    x, y, w, h = room["rect"]
    if not members:
        return []
    if room["type"] == "office":
        sid = members[0]
        by[sid]["seat"] = [room["id"], 0]
        return [{"id": sid, "x": x + w // 2, "y": y + h // 2 - 12, "big": True}]
    if room["type"] == "video":  # 해외 사무소장은 화상 벽의 화면에 나온다
        out = []
        for i, sid in enumerate(members):
            by[sid]["seat"] = [room["id"], i]
            out.append({"id": sid, "x": x + 50 + (i % 4) * ((w - 100) // 3), "y": y + 40 + (i // 4) * 80, "screen": True})
        return out
    # 팀 자리: 종목팀 5명(수석·재무·사업·어시스턴트 2)은 한 묶음, 나머지는 애널리스트와 어시스턴트가 옆자리
    leads = [m for m in members if not m.endswith("_ra")]
    stock_room = any(m.endswith("_sr") for m in members)
    if stock_room:
        units = [[m, f"{m[:-3]}_fin", f"{m[:-3]}_biz", f"{m[:-3]}_fin_ra", f"{m[:-3]}_biz_ra"] for m in leads if m.endswith("_sr")]
        unit_w, step = 3 * 56 + 24, 56
    else:
        paired = any(m.endswith("_ra") for m in members)
        units = [[m] + ([m + "_ra"] if m + "_ra" in members else []) for m in leads]
        unit_w, step = (2 * 54 + 20 if paired else 74), 54
    per_row = max(1, (w - 30) // unit_w)
    rows = (len(units) + per_row - 1) // per_row
    gap_y = min(136 if stock_room else 100, (h - 60) // max(rows, 1))
    out = []
    for i, unit in enumerate(units):
        r, c = divmod(i, per_row)
        n_in_row = min(per_row, len(units) - r * per_row)
        ux = x + (w - n_in_row * unit_w) // 2 + c * unit_w
        uy = y + 74 + r * gap_y
        for j, sid in enumerate(unit):
            k, line = (j, 0) if j < 3 else (j - 2, 1)
            sx = ux + (unit_w - step * (min(3, len(unit)) - 1)) // 2 + k * step
            by[sid]["seat"] = [room["id"], len(out)]
            out.append({"id": sid, "x": sx, "y": uy + line * 66, "pod": by[sid]["cover"][0] if stock_room and j == 0 else None})
    return out


def spots(room):
    x, y, w, h = room["rect"]
    cx, cy = x + w // 2, y + h // 2
    if room["type"] in ("meeting", "board"):
        cx += 26
        tw = min(w - 130, 70 + 30 * 8)
        n = max(2, tw // 34)
        top = [[cx - tw // 2 + 17 + i * 34, cy - 32] for i in range(n)]
        bot = [[cx - tw // 2 + 17 + i * 34, cy + 38] for i in range(n)]
        return {"table": [cx - tw // 2, cy - 18, tw, 40], "chairs": [p for ab in zip(top, bot) for p in ab],
                "presenter": [x + 40, cy + 8], "screen": [x + 12, cy - 40, 10, 80]}
    if room["type"] == "wc":
        return {"stand": [[x + 26, y + 84], [x + 70, y + 84], [x + 26, y + 158], [x + 70, y + 158]]}
    return {"stand": [[x + 40 + i * ((w - 80) // 4), cy + (12 if i % 2 else -12)] for i in range(5)]}


if __name__ == "__main__":
    r, f = build()
    print(f"roster {len(r['staff'])}명, 층 {len(f['floors'])}개")
