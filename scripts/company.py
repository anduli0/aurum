"""직원 명부(roster.json)와 층 구성(floors.json)을 만든다. 같은 입력이면 언제나 같은 결과."""
import people
import staffing
import voice
from common import DATA, COMPANY, now_kst, read_json, rng, write_json

W = 1300                  # 층 평면의 최대 너비
CORR_H = 70               # 복도
TALL, LOW = 352, 222      # 방 높이: 자리가 여러 줄인 층과 아닌 층
TALL_TOP, TALL_BOT = {"7F", "6F", "5F", "F", "PH", "RF"}, {"5F", "F", "RF"}
X0 = 92                   # 엘리베이터 오른쪽부터 방을 놓는다

# ---------- 층 안내도 (화면기획서.md 단일 출처) ----------
FLOORS = [
    ("RF", "옥상정원", "하늘 아래 트인 정원 하나. 행사가 있는 날에만 무대와 소품을 놓는다. 건물관리본부가 설계하고 가꾼다 (오너 지시)", [
        ("top", "roof_garden", "옥상정원", "garden", 1190)]),
    ("13F", "구내식당 · 스카이 라운지", "구내식당, 카페 바, 프라이빗 다이닝룸, 스카이 라운지", [
        ("top", "canteen", "구내식당", "canteen", 715),  # 주방을 절반으로 줄인 만큼 식탁을 더 놓는다 (오너 지시)
        ("top", "kitchen", "주방", "kitchen", 95),  # 주방장과 조리사가 식당을 맡는다
        ("top", "cafe_bar", "카페 바", "pantry", 300),
        ("bot", "dining_room", "프라이빗 다이닝룸", "canteen", 420),
        ("bot", "sky_lounge", "스카이 라운지", "lounge", 420),
        ("bot", "rest_12", "직원 휴게실", "lounge", 150)]),
    ("PH", "회장실", "회장 집무실, 비서실, 접견실", [
        ("top", "chair_sec", "비서실", "team", 220),  # 회장 집무실 앞 대기실 겸 비서실
        ("top", "chair_office", "회장 집무실", "office", 600),
        ("top", "reception_room", "접견실", "meeting", 330),
        ("bot", "ph_lounge", "라운지", "pantry", 300)]),
    ("12F", "임원층", "부회장실, C-Level 2실", [
        ("bot", "exec_meeting", "임원 회의실", "meeting", 320),  # 사람이 모이는 방을 앞에 둔다 (세로 배치에서 맨 위)
        ("top", "vc_sec", "부회장 비서실", "team", 200),  # 부회장실 바로 앞 작은 방: 비서실을 거쳐 들어간다
        ("top", "vc_office", "부회장실", "office", 320),
        ("top", "cio_office", "CIO실", "office", 240),
        ("top", "ce_office", "수석 이코노미스트실", "office", 240),
        ("bot", "qh_office", "퀀트 총괄실", "office", 260)]),
    ("11F", "AURUM 홀", "강당. 시무식, 시상식, 설명회, 사내 행사를 여는 층", [
        ("top", "hall_foyer", "홀 로비", "lounge", 250),  # 강당은 로비를 지나서 들어간다 (오너 지시)
        ("top", "event_hall", "AURUM 홀", "hall", 820),  # 한 층을 거의 다 쓰는 강당
        ("bot", "hall_green", "행사 준비실", "meeting", 340)]),
    ("10F", "대회의실 · 산업·섹터 분석", "통합 리포트 보고 회의실, 산업 동향 분석팀, 섹터 분석팀", [
        ("top", "board_room", "통합 리포트 보고 회의실", "meeting", 720),
        ("top", "board_pantry", "탕비실", "pantry", 260),
        ("bot", "industry_desk", "산업 동향 분석팀", "team", 280),  # 숫자에 안 잡히는 산업의 흐름을 종목팀에 넘긴다 (오너의 첫 기획)
        ("bot", "sector_desk", "섹터 분석팀", "team", 250)]),
    ("9F", "컴플라이언스 본부", "감사본부장실, Risk 관리, 내부규칙 심의, 고충, 감사", [
        ("top", "audit_office", "감사본부장실", "office", 320),
        ("top", "audit_sec", "비서실", "team", 260),
        ("top", "gate_room", "팩트체크 관문실", "meeting", 300),
        ("bot", "compliance", "컴플라이언스 부문", "team", 620),
        ("bot", "c9_pantry", "탕비실", "pantry", 260)]),
    ("8F", "퀀트 · 기술적분석", "퀀트팀, 기술적분석 데스크, 채점실", [
        ("top", "quant_room", "퀀트팀", "board", 500),
        ("top", "ta_desk", "기술적분석 데스크", "team", 300),
        ("top", "stress_desk", "스트레스테스트 시나리오팀", "team", 280),
        ("bot", "score_room", "채점실", "meeting", 320),
        ("bot", "valid_desk", "모델 검증팀", "team", 280),
        ("bot", "q8_pantry", "탕비실", "pantry", 200)]),
    ("7F", "RA 거시", "거시 Risk, FED, 자본시장, 지표통계, 선물, 외환, 섹터·산업, 부동산, 유가 분석팀, 금·가상자산 분석팀", [
        ("top", "macro_desk", "거시 데스크", "team", 760),
        ("top", "macro_head", "거시과장실", "office", 260),
        ("bot", "oil_desk", "유가 분석팀", "team", 270),
        ("bot", "alt_desk", "금·가상자산 분석팀", "team", 270),  # 금과 비트코인을 비롯한 코인을 본다 (거시과장 소관)
        ("bot", "macro_meeting", "거시 회의실", "meeting", 250),
        ("bot", "m7_pantry", "탕비실", "pantry", 200)]),
    ("6F", "RA 미시 Ⅲ", "반도체 데스크 (6종목)", [
        ("top", "semi_desk", "반도체 데스크", "team", 660),
        ("top", "semi_head", "반도체과장실", "office", 260),
        ("bot", "semi_meeting", "반도체 회의실", "meeting", 340),
        ("bot", "s6_pantry", "탕비실", "pantry", 240),
        ("bot", "cafe_2", "AURUM 카페 2호점", "cafe", 300)]),  # 사람이 많아 본사에 카페를 하나 더 둔다
    ("5F", "RA 미시 Ⅱ", "빅테크·플랫폼 데스크 (5종목), 신성장 데스크 (4종목)", [
        ("top", "bigtech_desk", "빅테크·플랫폼 데스크", "team", 660),
        ("top", "bigtech_head", "빅테크과장실", "office", 210),
        ("top", "growth_head", "신성장과장실", "office", 210),
        ("bot", "growth_desk", "신성장 데스크", "team", 460),
        ("bot", "f5_meeting", "회의실", "meeting", 300),
        ("bot", "f5_pantry", "탕비실", "pantry", 200)]),
    ("F", "RA 미시 Ⅰ", "소비재·럭셔리 데스크 (5종목), 헬스케어 데스크 (3종목)", [
        ("top", "consumer_desk", "소비재·럭셔리 데스크", "team", 660),
        ("top", "consumer_head", "소비재과장실", "office", 210),
        ("top", "health_head", "헬스케어과장실", "office", 210),
        ("bot", "health_desk", "헬스케어 데스크", "team", 440),
        ("bot", "f4_meeting", "회의실", "meeting", 320),
        ("bot", "f4_pantry", "탕비실", "pantry", 220)]),
    ("3F", "규제·뉴스 · 여론 · 신종목발굴", "감독·규제·정치·법률·뉴스 데스크, 여론 분석팀(주요 인사 발언 추적), 신종목발굴팀", [
        ("top", "reg_desk", "규제·뉴스 데스크", "team", 380),
        ("top", "sns_desk", "여론 분석팀", "team", 440),
        ("top", "scout_desk", "신종목발굴팀", "team", 260),
        ("bot", "f3_meeting", "회의실", "meeting", 320),
        ("bot", "f3_pantry", "탕비실", "pantry", 240),
        ("bot", "night_desk", "미국 야간 데스크", "team", 400)]),  # 미국 정규장이 열리는 밤을 지킨다
    ("2F", "HR · 행정/서무", "성과평가·보상, 교육, 조직·승진·배치, 채용·구조조정, 조직문화, 행정/서무", [
        ("top", "hr_desk", "HR", "team", 460),
        ("top", "admin_desk", "행정/서무", "team", 260),
        ("top", "brief_desk", "정보공유팀", "team", 300),
        ("bot", "cpo_office", "CPO실", "office", 240),  # CPO는 HR 층에 있는다 (오너 지시)
        ("bot", "edu_room", "교육실", "meeting", 340),
        ("bot", "f2_pantry", "탕비실", "pantry", 240)]),
    ("1F", "로비 · 클라이언트", "로비 겸 안내 데스크, 민원 창구, 클라이언트팀, 리포트 라이브러리, 고객 라운지", [
        ("top", "info_desk", "로비 · 안내 데스크", "reception", 280),  # 정문으로 들어오면 바로 닿는 로비가 곧 안내 데스크다
        ("top", "window_desk", "민원 창구", "reception", 230),  # 오너의 질의와 지시를 창구 직원이 받는다
        ("top", "client_desk", "클라이언트팀", "team", 330),
        ("top", "lobby_cafe", "AURUM 카페", "cafe", 300),
        ("bot", "library", "리포트 라이브러리", "library", 400),
        ("bot", "client_lounge", "고객 라운지", "lounge", 360),
        ("bot", "facility_desk", "건물관리본부", "team", 230)]),  # 방을 늘리고 자리를 바꾸는 일을 맡는다
    ("B1", "데이터센터 · 기록보관소", "수집 서버실, 운영 상황판, 기록연구팀, 기록보관소", [
        ("top", "server_room", "수집 서버실", "server", 440),
        ("top", "ops_desk", "운영 상황판", "team", 400),
        ("top", "records_desk", "기록연구팀", "team", 320),
        ("bot", "archive", "기록보관소", "library", 400),  # 원장·리포트·이벤트 기록을 보관한다 (기록연구팀 관리)
        ("bot", "b1_store", "자재실", "store", 200),
        ("bot", "rest_b1", "휴게실·수면실", "lounge", 260)]),
    ("A3", "연구소 해외협력", "해외협력실, 지사 화상 회의실 (해외 지사 13곳과 연결)", [
        ("top", "situation_room", "해외협력실", "team", 560),
        ("top", "a3_video", "지사 화상 회의실", "meeting", 400),
        ("bot", "a3_pantry", "탕비실", "pantry", 300)]),
    ("A2", "연구소 연구실 Ⅱ", "법학·정책학, 국제기구, 언론·미디어, 심리·정치·지리학, 철학 연구실", [
        ("top", "labs_b", "연구실 Ⅱ", "team", 860),
        ("bot", "a2_meeting", "토론실", "meeting", 360),
        ("bot", "a2_pantry", "탕비실", "pantry", 260)]),
    ("A1", "연구소 로비", "안내 데스크, 연구 자료실, 방문객 라운지, 연구소 정문", [
        ("top", "lab_lobby", "연구소 로비 · 안내 데스크", "reception", 380),
        ("top", "lab_cafe", "연구소 카페", "cafe", 260),  # 연구소는 본사와 따로 카페를 둔다
        ("top", "lab_lounge", "방문객 라운지", "lounge", 400),
        ("bot", "lab_library", "연구 자료실", "library", 400),
        ("bot", "a1_pantry", "탕비실", "pantry", 220)]),
    ("A4", "연구소 본부 · 연구실 Ⅰ", "연구소장실, 부소장실, 세미나실, 통계·컴퓨터공학·경제학·경영학 연구실", [
        ("top", "lab_sec", "비서실", "team", 220),
        ("top", "lab_head", "연구소장실", "office", 280),
        ("top", "lab_deputy_office", "부소장실", "office", 240),
        ("top", "lab_meeting", "세미나실", "meeting", 320),
        ("bot", "labs", "연구실 Ⅰ", "team", 760),
        ("bot", "a4_pantry", "탕비실", "pantry", 200)]),
]

# 해외 지사: 각 나라 경제 중심지에 AURUM 지사 빌딩을 둔다. off = 현지 시각 - KST(시간)
# shortcut: 서머타임을 무시한 겨울 기준 시차, 서머타임 기간에는 1시간 어긋난다
BRANCHES = [  # (층 id, 도시, 나라, world-atlas 나라 번호, 위도, 경도, off)
    ("LON", "런던", "영국", "826", 51.51, -0.09, -9),
    ("SIN", "싱가포르", "싱가포르", "702", 1.28, 103.85, -1),
    ("PAR", "파리", "프랑스", "250", 48.87, 2.33, -8),
    ("NYC", "뉴욕", "미국", "840", 40.71, -74.01, -14),
    ("FRA", "프랑크푸르트", "독일", "276", 50.11, 8.68, -8),
    ("HCM", "호찌민", "베트남", "704", 10.78, 106.70, -2),
    ("SHA", "상하이", "중국", "156", 31.24, 121.50, -1),
    ("TYO", "도쿄", "일본", "392", 35.68, 139.77, 0),
    ("HKG", "홍콩", "홍콩", "344", 22.28, 114.16, -1),
    ("MUM", "뭄바이", "인도", "356", 18.93, 72.83, -3.5),
    ("DXB", "두바이", "아랍에미리트", "784", 25.20, 55.27, -5),
    ("MOW", "모스크바", "러시아", "643", 55.75, 37.62, -6),
    ("SFO", "샌프란시스코", "미국", "840", 37.79, -122.40, -17),  # AI 동향 최전선 (실리콘밸리)
]
MACRO_TEAM = {"FED": 0, "지표통계": 0, "외환": 0, "인수·합병": 1, "주식·밸류에이션": 1, "배당": 1, "지수": 1, "펀드": 1,
              "거시 Risk": 2, "선물": 2, "섹터·산업": 2, "부동산": 2}
MACRO_NAMES = {0: "통화·금리팀", 1: "자본시장팀", 2: "리스크·실물팀", 9: "거시"}
LABS = ["통계·데이터사이언스", "컴퓨터공학·AI·보안", "경제학", "경영학", "법학·정책학", "국제기구",
        "언론·미디어", "심리·정치·지리학", "철학"]
for _b in BRANCHES:
    k = _b[0].lower()
    FLOORS.append((_b[0], f"{_b[1]} 지사", f"AURUM {_b[1]} 지사 ({_b[2]})", [
        ("top", f"{k}_head", "지사장실", "office", 260),
        ("top", f"{k}_desk", "리서치 오피스", "team", 520),
        ("top", f"{k}_meeting", "회의실", "meeting", 300),
        ("bot", f"{k}_pantry", "탕비실", "pantry", 260),
        ("bot", f"{k}_lounge", "고객 라운지", "lounge", 340)]))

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


def everyone(uni):
    """뺀 종목까지 처음 순서대로. 이름과 얼굴은 이 순서로 정해지므로, 종목을 빼도 남은 직원이 바뀌지 않는다."""
    L = list(uni["stocks"])
    for s in sorted(uni.get("removed", []), key=lambda s: s["pos"]):
        L.insert(s["pos"], s)
    return L


def build(day=None, dry=False):
    uni = read_json(COMPANY / "universe.json")
    today = day or now_kst().date()
    stocks, desks = uni["stocks"], {d["id"]: d for d in uni["desks"]}
    core, late = [s for s in everyone(uni) if not s.get("added")], [s for s in everyone(uni) if s.get("added")]  # late: 오너 지시로 나중에 편입한 종목 (intake.py)
    staff, used = [], {"Silas Ainsworth"}  # CPO가 Jessie로 바뀌기 전 이름. 다른 직원 이름·이력이 연쇄로 바뀌지 않게 비워 둔다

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
        if dept == "연구소":  # 연구소는 본부보다 복장이 자유롭다. 다른 외모가 바뀌지 않도록 난수를 더 뽑지 않고 id로 정한다
            staffing.casual(look, sid, rank)
        base = {"회장": 95, "부회장": 88, "C-Level": 80, "연구소장": 76, "감사본부장": 78, "과장": 66,
                "수석 애널리스트": 56, "팀장": 54, "애널리스트": 40, "매니저": 38, "비서": 34, "연구원": 36, "리서치 어시스턴트": 22,
                "부소장": 70, "연구실장": 54, "선임연구원": 46, "지사장": 56, "현지 애널리스트": 38}.get(rank, 40)
        if dept == "연구소":
            base -= 4
        staff.append({
            "id": sid, "name": nm, "title": title, "rank": rank, "dept": dept, "room": room,
            "new": new, **staffing.make(sid, title, rank, dept, desk, r, new),
            "tendency": {"optimism": round(r.uniform(-1, 1), 2), "trend": round(r.uniform(-1, 1), 2),
                         "risk": round(r.uniform(0, 1), 2), "conviction": round(r.uniform(0, 1), 2)},
            "look": look,
            "desk": desk, "cover": cover or [], "power": max(5, min(99, base + r.randint(-5, 5))),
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
    heads = {"bigtech": ("빅테크·플랫폼과장", "Ryan Calloway", "m"), "semi": ("반도체과장", "Hazel Brennan", "f"),
             "growth": ("신성장과장", "Chloe Ashford", "f"), "consumer": ("소비재·럭셔리과장", "Sophie Laurent", "f"),
             "health": ("헬스케어과장", "Owen Pryce", "m")}
    for did, (t, nm, g) in heads.items():
        add(f"head_{did}", t, "과장", "RA 미시", f"{did}_head", nm, g, desk=did, cover=[s["ticker"] for s in stocks if s["desk"] == did])
    for s in core:
        tk, nm, did = s["ticker"].lower(), s["name"], s["desk"]
        room = f"{did}_desk"
        sr = add(f"{tk}_sr", f"{nm} 수석", "수석 애널리스트", "RA 미시", room, desk=did, cover=[s["ticker"]])
        a1 = add(f"{tk}_fin", f"{nm} 재무 담당 애널리스트", "애널리스트", "RA 미시", room, desk=did, cover=[s["ticker"]])
        a2 = add(f"{tk}_biz", f"{nm} 사업 담당 애널리스트", "애널리스트", "RA 미시", room, desk=did, cover=[s["ticker"]])
        s["senior"], s["team"] = sr, [sr, a1, a2]

    # 거시 · 규제 · 기술 · 퀀트 · 기타 본부
    add("head_macro", "거시과장", "과장", "RA 거시", "macro_head", "Henry Caldwell", "m")
    for k in ["거시 Risk", "FED", "인수·합병", "주식·밸류에이션", "배당", "지수", "펀드", "지표통계", "선물", "외환", "섹터·산업", "부동산"]:
        add(f"macro_{len([x for x in staff if x['dept'] == 'RA 거시'])}", f"{k} 담당", "애널리스트", "RA 거시", "macro_desk")
    for i, k in enumerate(["규제·뉴스 데스크장", "감독·법률 담당", "정치·뉴스 담당"]):
        add(f"reg_{i}", k, "수석 애널리스트" if i == 0 else "애널리스트", "규제·뉴스", "reg_desk")
    for i, k in enumerate(["기술적분석 수석", "기술적분석 애널리스트"]):
        add(f"ta_{i}", k, "수석 애널리스트" if i == 0 else "애널리스트", "기술적분석", "ta_desk")
    for i, k in enumerate(["집계 담당 퀀트", "채점 담당 퀀트", "구간 보정 담당 퀀트"]):
        add(f"quant_{i}", k, "애널리스트", "Quant", "quant_room")
    # 스트레스테스트 시나리오팀과 모델 검증팀 (2026-12-31 신설). 검증팀은 예측 쪽과 독립되게 감사본부장에게 보고한다
    for i, k in enumerate(["스트레스테스트 팀장", "시나리오 설계 담당", "충격 분석 담당"]):
        add(f"stress_{i}", k, "팀장" if i == 0 else "애널리스트", "Quant", "stress_desk", new_hire=True)
    for i, k in enumerate(["모델 검증 팀장", "예측 오차 진단 담당", "독립 재현 담당"]):
        add(f"valid_{i}", k, "팀장" if i == 0 else "애널리스트", "Quant", "valid_desk", new_hire=True)
    # 2026-12-31 신설: 유가 분석팀, 여론 분석팀
    for i, k in enumerate(["유가 분석팀장", "원유 수급 담당", "에너지 지정학 담당"]):
        add(f"oil_{i}", k, "팀장" if i == 0 else "애널리스트", "유가 분석", "oil_desk", new_hire=True)
    for i, k in enumerate(["여론 분석팀장", "정책 인사 발언 담당", "빅테크·AI 경영진 발언 담당", "SNS 데이터 담당"]):
        add(f"sns_{i}", k, "팀장" if i == 0 else "애널리스트", "여론 분석", "sns_desk", new_hire=True)
    for i, k in enumerate(["신종목발굴 팀장", "신종목발굴 매니저"]):
        add(f"scout_{i}", k, "팀장" if i == 0 else "매니저", "신종목발굴", "scout_desk")
    add("client_head", "클라이언트팀장", "팀장", "클라이언트", "client_desk", "Harper Quinn", "f")
    add("client_1", "민원 창구 접수·회신 담당", "매니저", "클라이언트", "window_desk")
    add("client_2", "편입·편출 매니저", "매니저", "클라이언트", "client_desk")
    # 2026-12-31 오너 지시: HR·행정 최고 책임자를 CPO(C-Level)로 격상. 조직·인사 이동은 CPO가 자율로 정한다
    for i, k in enumerate(["CPO (최고인사책임자)", "성과평가·보상 담당", "교육 담당", "조직·배치 담당", "조직문화 담당"]):
        add(f"hr_{i}", k, "C-Level" if i == 0 else "매니저", "HR", "cpo_office" if i == 0 else "hr_desk", "Jessie" if i == 0 else None, "f" if i == 0 else None)  # CPO 이름은 오너 지시
    add("hr_5", "HR 코디네이터 (신입)", "코디네이터", "HR", "hr_desk", "Miru", "f", new_hire=True)  # 오너 지시 채용(2026-12-31). 이력과 외모는 아래에서 정한다
    add("admin_0", "서무 매니저", "매니저", "행정/서무", "admin_desk")
    add("admin_1", "운영 매니저", "매니저", "행정/서무", "ops_desk")
    add("admin_2", "배포 매니저", "매니저", "행정/서무", "ops_desk")
    add("cafe_0", "바리스타", "매니저", "HR", "lobby_cafe", new_hire=True)

    # 연구소: 소장 · 부소장 · 비서 2, 연구실 9개(실장 · 선임연구원 · 연구원), 해외협력실, 해외 지사 13곳
    add("lab_head", "연구소장", "연구소장", "연구소", "lab_head", "Nora Ellison", "f")
    add("lab_deputy", "연구소 부소장", "부소장", "연구소", "lab_deputy_office", exec_=True)
    for i in range(2):
        add(f"lab_sec{i+1}", "연구소장 비서", "비서", "연구소", "lab_sec")
    for i, k in enumerate(LABS):
        room = "labs" if i < 4 else "labs_b"
        add(f"lab_{i}", f"{k} 연구실장", "연구실장", "연구소", room)
        add(f"lab_{i}_s", f"{k} 선임연구원", "선임연구원", "연구소", room)
        add(f"lab_{i}_r", f"{k} 연구원", "연구원", "연구소", room, new_hire=True)
    for i, k in enumerate(["해외협력 코디네이터", "지사 운영 코디네이터", "유럽·미주 권역 코디네이터", "아시아 권역 코디네이터", "인도·중동·러시아 권역 코디네이터"]):
        add(f"lab_intl_{i}", k, "연구원", "연구소", "situation_room", new_hire=True)
    for i, (fid, city, *_rest) in enumerate(BRANCHES):
        k = fid.lower()
        add(f"office_{i}", f"{city} 지사장", "지사장", "연구소", f"{k}_head")
        add(f"office_{i}_d", f"{city} 파견 선임연구원", "선임연구원", "연구소", f"{k}_desk", new_hire=True)
        ai = fid == "SFO"  # 샌프란시스코 지사는 AI 산업 동향을 맡는다
        add(f"office_{i}_l1", f"{city} {'AI 산업' if ai else '현지'} 애널리스트", "현지 애널리스트", "연구소", f"{k}_desk", new_hire=True)
        add(f"office_{i}_l2", f"{city} {'AI 연구·모델 동향 담당' if ai else '현지 시장 담당'}", "현지 애널리스트", "연구소", f"{k}_desk", new_hire=True)
        add(f"office_{i}_ops", f"{city} 지사 운영 매니저", "매니저", "연구소", f"{k}_desk", new_hire=True)
    # 기록연구팀: 기록 보존·보관, 불필요한 자료 정리, 정기 간행물. 실제 정리 작업은 scripts/records.py
    for i, k in enumerate(["기록연구팀장", "기록 보존 담당", "자료 정리·폐기 담당", "정기 간행물 담당"]):
        add(f"records_{i}", k, "팀장" if i == 0 else "매니저", "기록연구", "records_desk", new_hire=True)
    # 정보공유팀: 매일 시사 분석과 교육자료를 내고 사내 교육·공지를 맡는다
    for i, k in enumerate(["정보공유팀장", "시사 분석 담당", "교육자료·교육 운영 담당", "사내 공지·인트라넷 담당"]):
        add(f"brief_{i}", k, "팀장" if i == 0 else "매니저", "정보공유", "brief_desk", new_hire=True)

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
            desk=next((x["desk"] for x in everyone(uni) if x["ticker"] in s["cover"]), None))
    by = {s["id"]: s for s in staff}
    # 야간조: 미국 장(22:30~05:00 KST)을 두 종목에 한 명꼴로 돌아가며 지킨다. nights 는 근무하는 밤의 요일(월=0 … 금=4)
    for i, s in enumerate(x for x in core if x["market"] == "US"):
        crew = [s["team"][1], s["team"][2] + "_ra", s["team"][2], s["team"][1] + "_ra"]
        for k, n in enumerate(n for n in range(5) if (n + i) % 2 == 0):
            by[crew[(i // 2 + k) % 4]].setdefault("nights", []).append(n)
    for sid, n in (("quant_0_ra", [0, 3]), ("quant_1_ra", [1, 4]), ("quant_2_ra", [2])):
        by[sid]["nights"] = n

    # 관계: 사수·부사수, 경쟁, 협력 (회사 판단의 비계량 요소로도 쓴다: house.factors)
    def link(mentor, mentee):
        by[mentee]["rel"]["mentor"] = mentor
        by[mentor]["rel"]["mentees"].append(mentee)

    for s in helped:
        link(s["id"], f"{s['id']}_ra")
    for s in helped:
        if s["id"].startswith(("oil_", "sns_")):
            link(s["id"][:3] + "_0", s["id"])

    for s in core:
        sr, a1, a2 = s["team"]
        link(sr, a1), link(sr, a2), link(f"head_{s['desk']}", sr)
        by[a1]["rel"]["collab"].append(a2), by[a2]["rel"]["collab"].append(a1)
    for did in heads:
        link("cio", f"head_{did}")
    for did in heads:
        srs = [s["senior"] for s in core if s["desk"] == did]
        for i, sid in enumerate(srs):
            by[sid]["rel"]["rival"] = srs[(i + 1) % len(srs)]
    pairs = [("cio", "ce"), ("head_bigtech", "head_semi"), ("head_growth", "head_consumer"),
             ("head_health", "head_macro"), ("lab_head", "cio"), ("ta_0", "nvda_sr"), ("qh", "lab_0")]
    for a, b in pairs:
        by[a]["rel"]["rival"] = b
        by[b]["rel"]["rival"] = by[b]["rel"]["rival"] or a
    for i, s in enumerate(core):
        by[s["senior"]]["rel"]["collab"].append(f"macro_{1 + i % 12}")
    link("vc", "cio"), link("vc", "ce"), link("vc", "qh"), link("chairman", "vc")
    link("head_macro", "macro_1"), link("audit_head", "comp_0")
    link("qh", "stress_0"), link("stress_0", "stress_1"), link("stress_0", "stress_2")
    link("audit_head", "valid_0"), link("valid_0", "valid_1"), link("valid_0", "valid_2")
    # 연구소 보고선: 연구원 → 선임연구원 → 연구실장 → 부소장 → 연구소장. 지사 직원 → 지사장 → 부소장
    link("lab_head", "lab_deputy")
    for i in range(len(LABS)):
        link("lab_deputy", f"lab_{i}"), link(f"lab_{i}", f"lab_{i}_s"), link(f"lab_{i}_s", f"lab_{i}_r")
    for i in range(5):
        link("lab_deputy", f"lab_intl_{i}")
    TOP_UNI = {"LON": "옥스퍼드 대학교", "SIN": "싱가포르 국립대학교(NUS)", "PAR": "에콜 폴리테크니크", "NYC": "하버드 대학교", "FRA": "뮌헨 대학교(LMU)",
               "HCM": "베트남 국립대학교 하노이", "SHA": "칭화대학교", "TYO": "도쿄대학교", "HKG": "홍콩대학교(HKU)", "MUM": "인도공과대학교 봄베이(IIT Bombay)",
               "DXB": "칼리파 대학교", "MOW": "모스크바 국립대학교", "SFO": "스탠퍼드 대학교"}
    # 지사 복장: 그 도시의 업무 관행과 기후를 따른다 (난수를 더 뽑지 않고 정해진 값으로)
    DRESS = {"LON": ("#1f2a44", True, "scarf"), "PAR": ("#2d3038", False, "scarf"), "NYC": ("#17181c", False, None), "FRA": ("#4d515a", True, None),
             "SIN": ("#d9cbb0", False, None), "HCM": ("#e8e2d4", False, None), "SHA": ("#22303f", False, None), "TYO": ("#17181c", False, None),
             "HKG": ("#2a2f55", False, None), "MUM": ("#e3cfa0", False, None), "DXB": ("#ece4d4", False, None), "MOW": ("#2d3038", True, "scarf"), "SFO": (None, False, None)}
    for i, b in enumerate(BRANCHES):
        col, vest, acc = DRESS[b[0]]
        for x in ("", "_d", "_l1", "_l2", "_ops"):
            L = by[f"office_{i}{x}"]["look"]
            if col is None:  # 샌프란시스코: 테크 업계처럼 캐주얼
                staffing.casual(L, f"office_{i}{x}", by[f"office_{i}{x}"]["rank"])
                continue
            L["suit"], L["vest"] = col, vest and L["g"] == "m"
            if col in ("#d9cbb0", "#e8e2d4", "#e3cfa0", "#ece4d4"):  # 더운 도시: 밝은 리넨, 넥타이 없이
                L["tie_kind"] = "none" if L["g"] == "m" else L["tie_kind"]
            if acc and acc not in L["acc"]:
                L["acc"] = sorted(L["acc"][:1] + [acc])
    for i, b in enumerate(BRANCHES):  # 지사마다 현지 사정을 잘 아는 그 나라 최고 대학 출신을 한 명 이상 둔다
        by[f"office_{i}_l1"]["edu"][0]["school"] = TOP_UNI[b[0]]
    for i, b in enumerate(BRANCHES):
        link("lab_deputy", f"office_{i}")
        for x in ("_d", "_l1", "_l2", "_ops"):
            link(f"office_{i}", f"office_{i}{x}")
            by[f"office_{i}{x}"]["branch"], by[f"office_{i}{x}"]["tz_off"] = b[0], b[6]
        by[f"office_{i}"]["branch"], by[f"office_{i}"]["tz_off"] = b[0], b[6]
        by[f"office_{i}_d"]["rel"]["collab"].append(f"lab_{[5, 1, 3, 2, 2, 7, 7, 1, 2, 2, 7, 7, 1][i]}")  # 파견자는 본사 연구실과 짝을 이룬다
    link("vc", "hr_0")
    for x in ("hr_1", "hr_2", "hr_3", "hr_4", "hr_5", "admin_0", "admin_1", "admin_2", "cafe_0"):
        link("hr_0", x)
    link("hr_0", "records_0")
    for i in (1, 2, 3):
        link("records_0", f"records_{i}")
    link("hr_0", "brief_0")  # 팀장이 이끄는 팀이라 C-Level 과 나란히 두지 않는다 (2027-01-02)
    for i in (1, 2, 3):
        link("brief_0", f"brief_{i}")
    by["brief_2"]["rel"]["collab"].append("hr_2")

    for s in late:  # 새로 편입한 종목의 팀. 기존 직원의 이름과 얼굴이 바뀌지 않게 맨 뒤에 만든다
        tk, nm, did, room = s["ticker"].lower(), s["name"], s["desk"], s.get("room") or f"{s['desk']}_desk"
        ids = []
        for sid, t, rank in ((f"{tk}_sr", f"{nm} 수석", "수석 애널리스트"), (f"{tk}_fin", f"{nm} 재무 담당 애널리스트", "애널리스트"), (f"{tk}_biz", f"{nm} 사업 담당 애널리스트", "애널리스트"),
                             (f"{tk}_fin_ra", f"{nm} 재무 리서치 어시스턴트", "리서치 어시스턴트"), (f"{tk}_biz_ra", f"{nm} 사업 리서치 어시스턴트", "리서치 어시스턴트")):
            add(sid, t, rank, "RA 미시", room, desk=did, cover=[s["ticker"]], new_hire=True)
            staff[-1]["joined"] = s["added"]
            by[sid] = staff[-1]
            ids.append(sid)
        sr, a1, a2 = ids[:3]
        s["senior"], s["team"] = sr, [sr, a1, a2]
        link(sr, a1), link(sr, a2), link(f"head_{did}", sr), link(a1, ids[3]), link(a2, ids[4])
        by[a1]["rel"]["collab"].append(a2), by[a2]["rel"]["collab"].append(a1)
        by[sr]["rel"]["rival"] = next((x["senior"] for x in core if x["desk"] == did), None)
    # 요청으로 뽑은 사람들 (needs.py 가 company/hires.json 에 쌓는다). 기존 직원의 이름과 얼굴이 바뀌지 않게 맨 뒤에 더한다
    shut = people.closed(today)  # HR이 없앤 자리
    for h in read_json(COMPANY / "hires.json") or []:
        if h["start"] <= today.isoformat() and h["id"] not in shut:
            add(h["id"], h["title"], h["rank"], h["dept"], h["room"], gender=h.get("gender"), new_hire=True, cover=h.get("cover"), desk=h.get("desk"))
            staff[-1]["joined"] = h["start"]
            if h["id"].endswith("_chart") and h["by"] in by:  # 종목팀의 차트 분석 담당: 수석 밑으로 들어간다
                by[h["id"]] = staff[-1]
                link(h["by"], h["id"])
            if h["room"] == "night_desk":
                staff[-1]["nights"] = [0, 1, 2, 3, 4]  # 밤 전담
            y = 2013 + sum(map(ord, h["id"])) % 8
            for key, major, c1, c2, cert in (("바리스타", "바리스타·커피", "스페셜티 카페 바리스타", "특급 호텔 라운지 바리스타", "SCA 바리스타 스킬 프로페셔널"), ("주방장", "조리", "특급 호텔 한식당 조리사", "대기업 구내식당 조리장", "조리기능장"),
                                              ("조리사", "조리", "호텔 주방 조리사", "단체급식 조리사", "한식조리기능사"), ("건물관리", "건축공학", "건설사 공무팀", "대기업 총무·시설팀장", "건축기사"),
                                              ("공간 계획", "실내건축", "인테리어 설계사무소", "대기업 공간기획 담당", "실내건축기사"),
                                              ("차트 분석 담당 애널리스트", "통계학", "증권사 기술적분석 담당", "자산운용사 종목 차트 분석 담당", "CMT"), ("차트 패턴", "통계학", "증권사 기술적분석 담당", "자산운용사 차트 분석 담당", "CMT"), ("매물대·거래량", "금융공학", "거래소 시장 감시", "증권사 수급 분석 담당", "CMT"), ("추세·모멘텀", "물리학", "선물 회사 추세 추종 운용", "증권사 기술적분석 담당", "CMT"),
                                              ("알고리즘 매매", "컴퓨터공학", "증권사 알고리즘 트레이딩 개발", "헤지펀드 실행 알고리즘 연구", "FRM"), ("인공지능 매매", "인공지능", "AI 연구소 시계열 모형 연구", "자산운용사 AI 운용 모형 개발", "CQF"), ("머신러닝", "데이터사이언스", "빅테크 머신러닝 엔지니어", "퀀트 운용사 신호 연구", "CQF"), ("계량 종목", "수학", "지수 회사 팩터 지수 설계", "자산운용사 팩터 리서치", "CFA"),
                                              ("산업과장", "산업공학", "전략 컨설팅 회사 산업 부문 이사", "증권사 리서치센터 산업분석부장", "CFA"), ("산업 동향 분석팀장", "산업공학", "전략 컨설팅 회사 산업 분석", "증권사 리서치센터 산업 분석 팀장", "CFA"), ("산업 동향 담당", "경영학", "산업 전문지 기자", "시장조사 회사 산업 애널리스트", "CFA"),
                                              ("섹터 분석팀장", "금융공학", "자산운용사 섹터 전략", "증권사 리서치센터 섹터 전략 팀장", "CFA"), ("섹터", "통계학", "지수 회사 섹터 분류", "자산운용사 섹터 로테이션 담당", "FRM"),
                                              ("금·가상자산 분석팀장", "경제학", "원자재 헤지펀드 귀금속 트레이더", "디지털자산 운용사 리서치 헤드", "CFA"), ("금·귀금속", "경제학", "귀금속 거래소 시장분석", "투자은행 원자재 리서치 귀금속 담당", "CFA"),
                                              ("비트코인", "금융공학", "가상자산 거래소 리서치", "디지털자산 운용사 비트코인 전략 담당", "FRM"), ("알트코인", "컴퓨터공학", "블록체인 개발사 프로토콜 엔지니어", "가상자산 리서치 회사 토큰 분석", "CFA"),
                                              ("온체인", "통계학", "블록체인 데이터 분석 회사", "가상자산 거래소 온체인 분석", "ADsP"), ("시설", "기계설비", "빌딩 시설관리 회사", "대형 오피스 시설 담당", "공조냉동기계기사")):
                if key in h["title"]:  # 직무에 맞는 채용: 그 일을 해 본 사람을 뽑는다
                    school = "호텔외식조리 전문학교" if major in ("바리스타·커피", "조리") else ["한양대학교", "홍익대학교", "서울과학기술대학교"][y % 3]
                    staff[-1].update(edu=[{"school": school, "degree": "전문학사" if "전문학교" in school else "학사", "major": major, "year": y}], career=c2.split(" ")[0] + " 출신", awards=[cert],
                                     career_list=[{"org": c1, "years": f"{y}~{y + 5}"}, {"org": c2, "years": f"{y + 5}~2026"}])
            if "안내" in h["title"]:  # 안내 데스크는 접객 실무 경력으로 뽑는다
                staff[-1].update(edu=[{"school": ["경희대학교", "세종대학교", "한양대학교"][y % 3], "degree": "학사", "major": "호텔경영학", "year": y}], career="호텔 접객 출신", awards=["서비스 우수 직원 표창"],
                                 career_list=[{"org": "특급 호텔 프런트 데스크", "years": f"{y}~{y + 4}"}, {"org": "대기업 본사 안내 데스크 매니저", "years": f"{y + 4}~2026"}])
            by[h["id"]] = staff[-1]
            link(h["by"] if h["by"] in by and h["rank"] != by[h["by"]]["rank"] and not h["id"].endswith("1") else "admin_0", h["id"])
    if "industry_head" in by:  # 산업과: 산업 동향 분석팀과 섹터 분석팀을 산업과장이 이끈다 (오너 지시 2027-01-02)
        for t in ("industry_desk_f0", "sector_desk_f0"):
            if t in by:
                if t in by["cio"]["rel"]["mentees"]:
                    by["cio"]["rel"]["mentees"].remove(t)
                link("industry_head", t)
        by["industry_head"]["rel"]["collab"] = [f"head_{d}" for d in ("bigtech", "semi", "growth", "consumer", "health", "macro") if f"head_{d}" in by]  # 모든 데스크와 함께 일한다
    for sid, tone in (("chairman", "#f9d9c2"), ("vc", "#fde6d6")):  # 오너 지시: 회장·부회장은 백인
        by[sid]["look"]["skin"] = tone
    unique_faces(staff)
    # 오너 지시 채용: HR 막내 Miru (외모·이력·성격을 지정값으로. 얼굴 중복 정리 뒤에 둬서 바뀌지 않게)
    m = by["hr_5"]
    m["look"].update({"g": "f", "skin": "#fbe3d3", "hair": "#1c1612", "style": "bob", "glasses": None, "eye": "round", "mouth": "smile", "face": "soft", "slim": True, "hairpin": None, "h": 0.97, "fore": True, "bag": "eco", "brow": "soft", "smiley": True})  # smiley: 힘들어도 웃는 상
    m["edu"] = [{"school": "고려대학교", "degree": "학사", "major": "국제학", "year": 2019},
                {"school": "런던정치경제대학교(LSE)", "degree": "석사", "major": "인사·조직", "year": 2021}]
    m["career_list"] = [{"org": "부쉐론 HR팀", "years": "2021~2026"}]
    m["career"] = "부쉐론 HR 출신"
    m["personality"], m["work_style"] = ["조용함", "꼼꼼함", "똑부러짐"], "말수는 적지만 맡은 일은 끝까지 정확하게 해낸다"
    m["strength"], m["weakness"] = "럭셔리 업계 인사 실무를 안다", "칭찬을 들으면 쑥스러워 말이 더 줄어든다"
    m["quirk"], m["pride"] = '"넵!", "혹시..."', "작은 일도 끝까지 해내는 게 제 자랑입니다."
    m["speech"] = "대답은 늘 '넵!'으로 한다. 질문이나 부탁은 '혹시...'로 조심스럽게 꺼낸다."
    m["hobby"] = [{"새벽 러닝": "러닝"}.get(h, h) for h in m["hobby"]]
    m["keywords"] = ["채용 담당 (서류 심사·면접 주관)", "입사자 안내", "교육 운영 지원", "인사 서류 관리"]  # 맡은 업무만. 경력과 평판은 각자 제자리에
    m["bio"] = "고려대 국제학부를 졸업하고 LSE에서 인사·조직 석사를 마쳤다. 부쉐론 HR팀에서 일하다 AURUM으로 옮겼다. 채용 일정과 입사자 안내, 교육 운영을 맡는다."
    m["in_team"] = "HR 막내지만 회사가 가장 기대하는 유망주다. 조용히 일을 똑부러지게 해내 팀에서 귀여움을 받는다."
    m["power"] = max(m["power"], 44)
    for x in staff:  # 나이: 학사 졸업을 23~24세로 보고 계산한다 (2026년 기준, 이력과 맞물리게)
        x["awards"] = [a for a in x["awards"] if "박사" not in a or any("박사" in e["degree"] for e in x["edu"])]  # 박사 학위 없는 사람에게 박사 논문상은 없다
        x["age"] = 2026 - x["edu"][0]["year"] + 23 + sum(map(ord, x["id"])) % 2
    # 사람과 자리를 나눈다 (people.py). 인사 기록에 따라 자리마다 오늘의 사람을 앉힌다
    M = people.ledger()
    P = {x["id"]: people.bundle(x) for x in staff} | {m["pid"]: m["person"] for m in M if m.get("person")}
    gone = {s["ticker"] for s in uni.get("removed", [])}
    out = {x["id"] for x in staff if x["cover"] and set(x["cover"]) <= gone}  # 분석 대상에서 뺀 종목의 팀은 자리가 없다
    if out:
        staff[:] = [x for x in staff if x["id"] not in out]
        for i in out:
            by.pop(i, None)
        for x in staff:
            q = x["rel"]
            q.update({k: None for k in ("mentor", "rival") if q[k] in out}, **{k: [i for i in q[k] if i not in out] for k in ("mentees", "collab")})
    for x in staff:
        x["pid"] = x["id"]
    people.put(staff, P, today, M)
    split, into = people.teams(today, M)
    for x in staff:
        x["room"] = into.get(x["room"], x["room"])
    for T in split.values():  # 나눈 팀: 팀장이 팀원의 사수가 된다
        for t_ in T:
            for i in t_["members"]:
                if i != t_["lead"] and i in by and t_["lead"] in by and not i.endswith("_ra"):
                    old = by[i]["rel"]["mentor"]
                    if old and i in by[old]["rel"]["mentees"]:
                        by[old]["rel"]["mentees"].remove(i)
                    link(t_["lead"], i)
    if not dry:
        write_json(COMPANY / "people.json", P)
    real_power(staff)
    for t in rotations(today):  # HR이 정한 해외 순환 근무 (society.hr_review). 기간이 끝나면 저절로 돌아온다
        a, b = by.get(t["who"]), by.get(t["with"])
        if a and b and b.get("branch"):
            a["room"], b["room"] = b["room"], a["room"]
            a["branch"], a["tz_off"], a["away"] = b["branch"], b["tz_off"], {"city": t["city"], "until": t["to"]}
            b["guest"] = {"from": t["city"], "until": t["to"]}
            del b["branch"], b["tz_off"]
    for x in staff:  # 자리 이름표에 적는 일: '분석', 'RA' 가 아니라 무엇을 분석하는지
        t, nm = x["seat_title"], next((s_["name"] for s_ in stocks if s_["ticker"] in (x.get("cover") or []) and x["id"].split("_")[0] == s_["ticker"].lower()), "")
        core = t.replace(nm, "").replace("리서치 어시스턴트", "").replace("담당 애널리스트", "").replace("애널리스트", "").replace("담당 퀀트", "").replace("담당", "").replace("매니저", "").strip(" ·")
        if x["rank"] in ("애널리스트", "현지 애널리스트", "선임연구원", "연구원"):
            x["role"] = (core if core.endswith(("분석", "연구")) else core + (" 연구" if "연구" in x["rank"] else " 분석")).strip() if core else None
        elif x["rank"] == "리서치 어시스턴트":
            x["role"] = (core + " RA").strip() if core else "RA"
        elif x["rank"] == "매니저" and core:
            x["role"] = core
    import habits
    for x in staff:
        x["hours"] = habits.hours(x)  # 일하는 방식에 따른 출퇴근 시각 차이(분)
    import duties
    duties.assign(staff, stocks, {k: d["name"] for k, d in desks.items()}, staffing.MACRO_KW)  # 사람마다 정해진 자기 일
    voice.assign(staff)  # 사람마다 다른 말투와 말버릇
    floors = layout(by)
    roster = {"generated_from": "my-company.md §2, §10 / scripts/company.py", "power_note": "실질 파워 = 직급 50% + 평판 25% + 결재 성과 15% + 사내 신망 10% + 포상 가산점",
              "staff": staff, "past": people.past(P, today, M), "moves": len(people.due(today, M))}
    if dry:  # 그날의 명부만 미리 본다 (interview.py)
        return roster, floors
    write_json(COMPANY / "roster.json", roster)
    write_json(COMPANY / "floors.json", floors)
    write_json(COMPANY / "floors_m.json", layout_portrait(by))  # 자리 번호는 같고 좌표만 다르다
    uni["stocks"] = stocks
    write_json(COMPANY / "universe.json", uni)
    write_json(COMPANY / "culture.json", {
        **staffing.CULTURE, "practice": staffing.PRACTICE, "smalltalk": staffing.SMALLTALK,
        "watchlist": [{"name": n, "group": g, "tickers": t} for n, g, _, t in staffing.WATCHLIST],
        "hr_news": [
            {"date": staffing.HIRED, "title": "유가 분석팀 신설", "text": "7F에 유가 분석팀 3명을 새로 뽑았다. 원유 트레이딩과 에너지 리서치 경력자로 채웠다."},
            {"date": staffing.HIRED, "title": "여론 분석팀 신설", "text": "3F에 여론 분석팀 4명을 새로 뽑았다. 주요 인사의 공개 발언을 매일 모아 방향과 의도를 읽는다."},
            {"date": "2027-01-02", "title": "정관 다섯 조 개정", "text": "오너가 오늘 정한 원칙 가운데 정관에 둘 것을 CPO가 골랐다: 예측은 애널리스트의 판단으로 낸다(제2조), 종목을 빼는 일은 오너 승인(제6조), CPO의 소관(제8조), 내지 않은 예측은 맞힌 것이 아니다(제12조), 투자의견은 의견일 뿐(제13조). 그 밖의 것은 취업규칙과 업무지침에 두었다."},
            {"date": "2027-01-02", "title": "정보공유팀을 CPO 소관으로", "text": "부회장 직속이던 정보공유팀을 CPO 아래로 옮겼다. 팀장이 이끄는 팀이고, 사내 교육과 공지를 HR과 함께 하기 때문이다."},
            {"date": staffing.HIRED, "title": "연구소 확대 개편", "text": "부소장직을 새로 두고, 연구실 9곳에 선임연구원과 연구원을 한 명씩 더 배치했다. 해외협력실을 신설해 연구소 별관을 3개 층으로 늘렸다."},
            {"date": staffing.HIRED, "title": "해외 지사 12곳 개소", "text": "런던, 싱가포르, 파리, 뉴욕, 프랑크푸르트, 호찌민, 상하이, 도쿄, 홍콩, 뭄바이, 두바이, 모스크바 지사에 지사장과 파견 선임연구원, 현지 채용 인력을 배치했다."},
            {"date": "2026-12-31", "title": "스트레스테스트 시나리오팀·모델 검증팀 신설", "text": "8F에 두 팀을 새로 뒀다. 시나리오팀은 종목마다 과거 최악의 한 달과 꼬리 충격을 계산해 예측 구간이 견디는지 본다. 검증팀은 예측 쪽과 독립되게 감사본부장에게 보고하며, 예측 오차를 진단하고 결과를 다시 계산해 확인한다."},
            {"date": "2026-12-31", "title": "연구소 로비 안내 직원 2명 채용", "text": "연구소 로비를 연 뒤 안내 데스크가 비어 있어 연구소장이 HR에 인력을 요청했다. CPO가 승인해 안내 데스크 매니저와 방문객 안내 담당을 뽑았다. 방문객 접수, 출입 확인, 연구 자료실 열람 안내를 맡는다."},
            {"date": "2026-12-31", "title": "HR 신입 채용: Miru", "text": "HR팀에 막내 코디네이터 Miru를 뽑았다. 고려대 국제학부, LSE 인사·조직 석사, 부쉐론 HR 경력. 회사가 가장 기대하는 유망주다."},
            {"date": "2026-12-31", "title": "샌프란시스코 지사 개소", "text": "AI 산업과 연구 동향을 가장 먼저 파악하려고 미국 서부 샌프란시스코에 지사를 열었다. 지사장, 파견 선임연구원, AI 산업 애널리스트, AI 연구·모델 동향 담당, 운영 매니저 5명을 배치했다."},
            {"date": staffing.HIRED, "title": "HR 조직개편: 거시 데스크 3개 팀", "text": "HR이 업무 묶음을 검토해 거시 데스크를 통화·금리팀(FED·지표통계·외환), 자본시장팀(M&A·밸류에이션·배당·지수·펀드), 리스크·실물팀(거시 Risk·선물·섹터·부동산)으로 나누고 낮은 칸막이로 구획했다. 연구소 경제학 연구실의 의견을 받았다."},
            {"date": staffing.HIRED, "title": "기록연구팀 신설", "text": "B1에 기록연구팀 4명을 뽑았다. 기록을 보존하고, 그날만 필요한 임시 자료와 겹쳐 저장된 자료를 정리하며, 정리 결과를 매일 실제 수치로 보고한다. 예측 원장, 리포트, 이벤트 기록은 지우지 않는다."},
            {"date": staffing.HIRED, "title": "1F AURUM 카페 개장", "text": "로비에 카페를 열고 바리스타 한 명을 뽑았다. 층이 다른 직원끼리 만나는 커피챗은 주로 이곳에서 열린다."},
            {"date": staffing.HIRED, "title": "정보공유팀 신설·구내식당 개장", "text": "2F에 정보공유팀 4명을 뽑아 매일 시사 분석과 교육자료를 낸다. 13F에 구내식당과 스카이 라운지를 열었다."},
            {"date": staffing.HIRED, "title": f"리서치 어시스턴트 {len(helped)}명 채용", "text": "애널리스트마다 한 명씩 붙여 자료 수집과 기초 분석을 나눠 맡긴다."},
            {"date": staffing.HIRED, "title": "업무와 전공·경력 재배치", "text": "전 직원의 전공과 경력을 맡은 일에 맞췄다. 금융감독당국, 중앙은행, 경제학·통계학 교수, 반도체 엔지니어, 스타트업 출신이 해당 업무에 배치됐다."}]})
    return roster, floors


def unique_faces(staff):
    """얼굴이 같은 사람이 없게 한다. 겹치면 눈매 → 눈썹 → 입 → 안경 → 점 순서로 하나씩 바꿔 본다 (겹친 사람만 바뀐다)."""
    F = ("g", "skin", "hair", "style", "eyes", "eye", "brow", "mouth", "face", "glasses", "beard", "freckles", "mole")
    OPT = {"eye": ["round", "sparkle", "droopy", "sharp", "smile"], "brow": ["soft", "thick", "arched", "worried"],
           "mouth": ["smile", "cat", "open", "small"], "glasses": [None, "round", "square", "half"], "mole": [False, True], "freckles": [False, True]}
    seen = set()
    for p in staff:
        L = p["look"]
        k = 0
        while tuple(L.get(f) for f in F) in seen:
            f = ["eye", "brow", "mouth", "glasses", "mole", "freckles"][k % 6]
            o = OPT[f]
            L[f] = o[(o.index(L.get(f)) + 1 + k // 6) % len(o)] if L.get(f) in o else o[0]
            k += 1
        seen.add(tuple(L.get(f) for f in F))


def wcs(fid):
    """층마다 남녀 화장실. 옥상에는 없다 (바로 아래층 것을 쓴다)."""
    return [] if fid == "RF" else [("bot", f"wc_m_{fid}", "남자 화장실", "wc", WC[0]), ("bot", f"wc_f_{fid}", "여자 화장실", "wc", WC[0])]


def plan_floors(X=None):
    """공사가 끝난 것까지 넣은 층 구성. X: 방 기록(company/rooms.json). 새로 낸 방, 넓힌 방(_w), 올린 층(_floors)은 works.py 와 intake.py 가 적는다."""
    X = (read_json(COMPANY / "rooms.json") or {}) if X is None else X
    wide = X.get("_w", {})
    F = [(fid, name, desc, [(*r[:4], wide.get(r[1], r[4])) for r in [*rooms, *(tuple(x) for x in X.get(fid, []))]]) for fid, name, desc, rooms in FLOORS]
    for fid, name, desc in X.get("_floors", []):
        F.insert(1, (fid, name, desc, [(*r[:4], wide.get(r[1], r[4])) for r in X.get(fid, [])]))
    return F


def layout(by, X=None):
    """방 직사각형, 자리 좌표, 문, 대기 의자, 회의 좌석을 정한다."""
    room_members = {}
    for s in sorted(by.values(), key=lambda s: -s["power"]):  # 파워가 높을수록 창가(위쪽 줄 앞자리)
        room_members.setdefault(s["room"], []).append(s["id"])
    out = []
    X = (read_json(COMPANY / "rooms.json") or {}) if X is None else X
    for fid, name, desc, rooms in plan_floors(X):
        x_top = x_bot = X0
        CORR_Y = 20 + (TALL if fid in TALL_TOP else LOW)
        H = CORR_Y + CORR_H + (TALL if fid in TALL_BOT else LOW) + 20
        rs = []
        for row, rid, rname, rtype, w in rooms + wcs(fid):
            if row == "top":
                rect = [x_top, 20, w, CORR_Y - 20]
                x_top += w + 10
                door = [rect[0] + w // 2, CORR_Y]
            else:
                rect = [x_bot, CORR_Y + CORR_H, w, H - 20 - CORR_Y - CORR_H]
                x_bot += w + 10
                door = [rect[0] + w // 2, CORR_Y + CORR_H]
            assert rect[0] + rect[2] <= W - 10, (fid, rid)
            pad = rect[3] - WC[1] if rtype == "wc" else 0
            rect[3] -= pad
            room = {"id": rid, "name": rname, "type": rtype, "row": row, "rect": rect, "door": door}
            if rid in staffing.VIBE:
                v = staffing.VIBE[rid]
                room["vibe"] = {"chat": v[0], "mood": v[1], "lines": v[2]}
            members = room_members.get(rid, [])
            if rtype == "team" and any(b[0] == fid for b in BRANCHES):
                room["art"] = True
            room["seats"] = seats(room, members, by)
            partition(room, by, X)
            leads_apart(room, by)
            if rtype == "office":
                x, y, w_, h_ = rect
                room["visit"] = [x + w_ // 2, min(y + h_ // 2 + 78, y + h_ - 16)]
                side = 1 if row == "top" else -1
                room["wait"] = [[door[0] + 66 + i * 30, door[1] + side * 14] for i in range(4)]
            if rid.startswith("wc_"):
                room["pad"] = pad
                room["gender"] = rid[3]
            if rtype in ("meeting", "board", "lounge", "video", "library", "pantry", "reception", "server", "wc", "canteen", "cafe", "kitchen", "hall", "garden"):
                room["spots"] = spots(room)
            rs.append(room)
        gate_rooms(rs)
        fw = max(r["rect"][0] + r["rect"][2] for r in rs) + (110 if fid in ("1F", "A1") else 16)  # 층마다 방 끝까지만 그린다. 1F(본사)와 A1(연구소)은 오른쪽 끝이 정문
        fl = {"id": fid, "name": name, "desc": desc, "w": fw, "h": H, "corridor": [CORR_Y, CORR_H],
              "elevator": [40, CORR_Y + CORR_H // 2], "rooms": rs}
        b = next((b for b in BRANCHES if b[0] == fid), None)
        if b:
            fl["branch"] = {"city": b[1], "country": b[2], "iso": b[3], "lat": b[4], "lon": b[5], "off": b[6]}
        out.append(open_air(fl, False) if fid == "RF" else fl)
    return {"generated_from": "화면기획서.md 층 안내도 / scripts/company.py", "floors": out}


GATED = {"chair_office": "chair_sec", "vc_office": "vc_sec", "audit_office": "audit_sec", "lab_head": "lab_sec", "event_hall": "hall_foyer"}  # 비서실을 지나야 들어가는 방


def gate_rooms(rs):
    """비서실은 관문이다: 집무실에는 복도로 난 문이 없고, 비서실과 맞닿은 벽의 문으로만 드나든다. 보고 대기 의자도 비서실 안에 둔다."""
    by_id = {r["id"]: r for r in rs}
    for oid, sid in GATED.items():
        o, s = by_id.get(oid), by_id.get(sid)
        if not o or not s or o["rect"][1] != s["rect"][1]:
            continue
        side = -1 if s["rect"][0] < o["rect"][0] else 1  # 비서실이 왼쪽이면 문은 집무실 왼쪽 벽
        if abs((o["rect"][0] if side < 0 else o["rect"][0] + o["rect"][2]) - (s["rect"][0] + s["rect"][2] if side < 0 else s["rect"][0])) > 12:
            continue  # 맞닿아 있지 않으면 그대로 둔다
        y = o["rect"][1] + min(o["rect"][3], s["rect"][3]) - 46
        o.update(via=sid, side=side, door=[o["rect"][0] if side < 0 else o["rect"][0] + o["rect"][2], y])
        sx, sy, sw, sh = s["rect"]
        o["wait"] = [[(sx + sw - 20 - i * 24) if side < 0 else (sx + 20 + i * 24), sy + sh - 18] for i in range(4) if 24 + i * 24 < sw - 20]
        s["gate_of"] = oid


GRAND = {"chair_office": 500, "vc_office": 340}  # 세로 배치에서 한 줄을 통째로 쓰는 집무실의 높이
WC = 74, 178  # 화장실의 폭과 높이. 줄의 남는 높이는 복도로 비워 둔다
LOBBY = 200  # 1층 홀의 높이
PW, SPX, SPW, AISLE = 430, 8, 50, 46  # 세로 배치: 방 줄의 폭, 세로 복도의 위치와 폭, 방 줄 앞 통로의 높이


def room_size(rtype, w, h0, members):
    """세로 배치에서 방의 크기. 넓은 방은 폭을 줄이고 그만큼 길게 해 같은 사람과 가구가 들어가게 한다."""
    if rtype == "team" and members:
        stock, lab = any(m.endswith("_sr") for m in members), any(m.startswith("lab_") and m[4:5].isdigit() for m in members)
        leads = [m for m in members if not m.endswith("_ra")]
        unit_w = 200 if stock else 144 if any(m.endswith("_ra") for m in members) else 74 if lab else 92  # seats 와 같은 값
        n = sum(m.endswith("_sr") for m in members) if stock else len(leads)
        w2 = min(w, PW)
        per = max(1, (w2 - 30) // unit_w)
        if lab:  # seats 와 같은 셈: 연구실 하나가 세 사람 한 묶음
            rows = -(-(len(leads) // 3) // max(1, (w2 - 30) // 164))
            return w2, max(LOW, 70 + rows * 150)
        if n > 8 and all(m.startswith("macro_") for m in members):  # 거시 데스크: 세 팀을 두 칸 폭 네모로 쌓는다 (seats 와 같은 셈)
            return w2, 352 + (-(-n // 2) - 2) * 76
        if not (stock or lab) and 2 < n <= 8:  # 작은 팀: 네모나게 두 줄. 자리 사이를 넉넉히 둬 이름표와 말풍선이 포개지지 않게 한다
            per = min(max(1, (PW - 30) // unit_w), -(-n // 2))
            return min(PW, 60 + per * unit_w), max(LOW, 80 + -(-n // per) * 112)
        rows = -(-n // per)
        return w2, max(LOW, 54 + rows * (158 if stock else 112) + (0 if stock else 40))
    if w > PW:
        return PW, min(560, max(LOW, round(w * h0 / PW / 10) * 10))
    return w, LOW


def layout_portrait(by, X=None):
    """세로 복도 하나에 방 줄을 위아래로 단다. 줄마다 앞에 통로가 있고 방문은 그 통로로 난다. 방 번호, 자리 번호는 가로 배치와 같다."""
    members_of = {}
    for s in sorted(by.values(), key=lambda s: -s["power"]):
        members_of.setdefault(s["room"], []).append(s["id"])
    X = (read_json(COMPANY / "rooms.json") or {}) if X is None else X
    X0p, out = SPX + SPW + 8, []
    BR = {b[0] for b in BRANCHES}
    for fid, name, desc, rooms in plan_floors(X):
        rooms = rooms + wcs(fid)
        # 1) 방마다 필요한 크기. 비서실과 집무실은 한 묶음으로 한 줄을 다 쓴다. 남녀 화장실도 한 묶음
        size, kind, nm = {}, {}, {}
        for row, rid, rname, rtype, w in rooms:
            size[rid] = list(room_size(rtype, w, TALL if fid in (TALL_TOP if row == "top" else TALL_BOT) else LOW, members_of.get(rid, [])))
            kind[rid], nm[rid] = rtype, rname
            if fid in BR and rid.endswith("_head"):
                size[rid] = [240, LOW]
            if fid in BR and rid.endswith("_desk"):
                size[rid] = [PW, LOW + 50]
        units, used = [], set()
        for row, rid, rname, rtype, w in rooms:
            if rid in used:
                continue
            sec = GATED.get(rid) or next((s for o, s in GATED.items() if s == rid and o in size), None)
            off = rid if rid in GATED else next((o for o, s in GATED.items() if s == rid), None)
            if off and GATED[off] in size and off in size:
                s_ = GATED[off]
                sw = 180 if len(members_of.get(s_, [])) > 2 else 170
                size[s_] = [150, LOW] if s_ == "hall_foyer" else list(room_size("team", sw, LOW, members_of.get(s_, [])))
                size[off][0] = PW - size[s_][0] - 10
                if off in GRAND:  # 회장 집무실은 회사에서 가장 큰 방, 부회장실은 그다음이다. 비서실이 그 앞을 가로막고, 비서실 안쪽 문으로만 들어간다
                    size[s_], size[off] = [PW, LOW if off == "chair_office" else 190], [PW, GRAND[off]]
                    units += [[s_], [off]]
                else:
                    units.append([s_, off])
                used |= {s_, off}
            elif rid == "canteen" and "kitchen" in size:
                size["canteen"], size["kitchen"] = [PW - 85, 460], [75, 460]  # 주방은 절반 폭으로 줄여 식당 옆에 붙인다 (오너 지시: 배식구로 이어져야 한다)
                units.append(["canteen", "kitchen"])
                used |= {"canteen", "kitchen"}
            elif rtype == "wc":
                units.append([r_[1] for r_ in rooms if r_[3] == "wc"])
                used |= set(units[-1])
            else:
                units.append([rid])
                used.add(rid)
        if fid not in BR and sum(max(size[i][1] for i in u) + AISLE + 8 for u in units) > 1700:  # 길어지는 층은 회의실과 탕비실을 반 폭으로 줄여 한 줄에 나란히 둔다 (큰 회의는 다른 층 회의실을 쓴다)
            for u in units:
                if len(u) == 1 and kind[u[0]] in ("meeting", "pantry") and u[0] not in GATED.values() and u[0] != "exec_meeting":
                    size[u[0]][0] = (PW - 10) // 2
        uw = lambda u: sum(size[i][0] for i in u) + 10 * (len(u) - 1)
        # 2) 줄에 채워 넣는다: 넓은 묶음부터, 들어갈 수 있는 첫 줄에 (빈칸이 가장 적게 남는다)
        lines = []
        for u in sorted(units, key=lambda u: -uw(u)):
            ln = next((l for l in lines if sum(uw(x) for x in l) + 10 * len(l) + uw(u) <= PW), None)
            if ln is None:
                lines.append([u])
            else:
                ln.append(u)
        order = {r_[1]: k for k, r_ in enumerate(rooms)}
        lines.sort(key=lambda l: min(order[i] for u in l for i in u))
        lobby = fid in ("1F", "A1")
        rs, row_y = [], 76 + (LOBBY if lobby else 0)
        for ln in lines:
            ids = [i for u in ln for i in u]
            spare = PW - (sum(size[i][0] for i in ids) + 10 * (len(ids) - 1))
            grow = [i for i in ids if kind[i] != "wc" and i not in GATED.values()] or ids  # 3) 남는 폭은 방을 넓혀 채우고, 높이는 줄에서 가장 높은 방에 맞춘다
            for k, i in enumerate(grow):
                size[i][0] += spare // len(grow) + (spare % len(grow) if k == 0 else 0)
            row_h, x = max(size[i][1] for i in ids), X0p
            if ids[0] in GRAND:  # 비서실과 벽을 맞댄다 (사이에 복도가 없다)
                row_y -= AISLE + 8 - 10
            for rid in ids:
                rtype, w2, h2, mem = kind[rid], size[rid][0], row_h, members_of.get(rid, [])
                pad = row_h - WC[1] if rtype == "wc" else 0
                h2 -= pad
                rect = [x, row_y + AISLE, w2, h2]
                room = {"id": rid, "name": nm[rid], "type": rtype, "row": "bot", "rect": rect, "door": [x + w2 // 2, rect[1]], "cy": row_y + AISLE // 2, "narrow": True}
                if rid == "hall_foyer":  # 홀 로비의 문은 왼쪽 복도 가까이에 낸다 (오너 지시)
                    room["door"] = [x + 44, rect[1]]
                if rid in staffing.VIBE:
                    v = staffing.VIBE[rid]
                    room["vibe"] = {"chat": v[0], "mood": v[1], "lines": v[2]}
                if fid in BR and rtype == "team":
                    room["art"] = True
                room["seats"] = seats(room, mem, by)
                partition(room, by, X)
                leads_apart(room, by)
                if rtype == "office":
                    d = -1 if room["door"][0] > X0p + PW // 2 else 1
                    room["visit"] = [x + w2 // 2, min(rect[1] + h2 // 2 + 78, rect[1] + h2 - 16)]
                    room["wait"] = [[room["door"][0] + d * (48 + i * 26), room["door"][1] - 14] for i in range(4)]
                if rid.startswith("wc_"):
                    room["pad"] = pad
                    room["gender"] = rid[3]
                if rtype in ("meeting", "board", "lounge", "video", "library", "pantry", "reception", "server", "wc", "canteen", "cafe", "kitchen", "hall", "garden"):
                    room["spots"] = spots(room)
                rs.append(room)
                x += w2 + 10
            row_y += AISLE + row_h + 8
        gate_rooms(rs)
        for o in (r for r in rs if r["id"] in GRAND):
            s_ = next(r for r in rs if r["id"] == GATED[o["id"]])
            sx, sy, sw, sh = s_["rect"]
            o.update(via=s_["id"], cy=s_["cy"], door=[o["rect"][0] + o["rect"][2] // 2, o["rect"][1]], visit=[o["rect"][0] + o["rect"][2] // 2, o["seats"][0]["y"] + 84] if o["seats"] else o["visit"],
                     wait=[[sx + sw - 24 - i * 26, sy + sh - 20] for i in range(4)])
            s_["gate_of"] = o["id"]
        row_y, row_h = row_y - AISLE - 8 - row_h, row_h  # 마지막 줄의 위치 (아래 높이 계산에 쓴다)
        tail = fid in ("3F", "A3")  # 복도 끝에 건너가는 문이 있는 층
        H = row_y + AISLE + row_h + (78 if tail else 16)
        fl = {"id": fid, "name": name, "desc": desc, "w": X0p + PW + 10, "h": H, "corridor": [76, AISLE], "elevator": [SPX + SPW // 2, 40], "spine": [SPX, SPW],
              "aisles": sorted({r["cy"] for r in rs}), "rooms": rs}
        if fid in ("1F", "A1"):
            fl["gate"] = [X0p + PW - 6, 76 + LOBBY // 2]
            fl["hall"] = [70, LOBBY]  # 홀의 위쪽과 높이
        if fid in ("3F", "A3"):
            fl["bridge"] = [SPX + SPW // 2, H - 30]
        b = next((b for b in BRANCHES if b[0] == fid), None)
        if b:
            fl["branch"] = {"city": b[1], "country": b[2], "iso": b[3], "lat": b[4], "lon": b[5], "off": b[6]}
        out.append(open_air(fl, True) if fid == "RF" else fl)
    return {"generated_from": "scripts/company.py layout_portrait (좁은 화면용 세로 배치)", "floors": out}


def newcomer(seat, pid, joined, taken):
    """자리에 새로 올 사람의 신원. 한 번 만들면 인사 기록(moves.json)에 그대로 남아 바뀌지 않는다."""
    r = rng("staff", pid)
    g = r.choice("mf")
    nm = next(n for n in (f"{r.choice(FIRST_M if g == 'm' else FIRST_F)} {r.choice(LAST)}" for _ in range(9999)) if n not in taken)
    look = staffing.look(g, False, r)
    if seat["dept"] == "연구소":
        staffing.casual(look, pid, seat["rank"])
    x = {"id": seat["id"], "name": nm, "new": True, "look": look, **staffing.make(seat["id"], seat["seat_title"], seat["rank"], seat["dept"], seat.get("desk"), r, True),
         "tendency": {"optimism": round(r.uniform(-1, 1), 2), "trend": round(r.uniform(-1, 1), 2), "risk": round(r.uniform(0, 1), 2), "conviction": round(r.uniform(0, 1), 2)}}
    x["joined"] = joined
    x["awards"] = [a for a in x["awards"] if "박사" not in a or any("박사" in e["degree"] for e in x["edu"])]
    x["age"] = 2026 - x["edu"][0]["year"] + 23 + sum(map(ord, pid)) % 2
    return people.bundle(x)


def real_power(staff, st=None):
    """실질 파워. 직함은 중요한 고려 요소일 뿐이다: 직급 50% + 평판 25% + 결재 성과 15% + 사내 신망 10%, 여기에 포상 가산점.
    평판은 칭찬·질책과 예측 정산으로, 결재 성과는 올린 보고가 통과된 비율로, 신망은 가깝게 지내는 사람 수에서 등 돌린 사람 수를 뺀 것으로 잰다."""
    st = people.reseat(st if st is not None else (read_json(DATA / "society" / "state.json") or {}), now_kst().date())
    A, near, foe = st.get("agents", {}), {}, {}
    for k, v in st.get("rel", {}).items():
        for i in k.split("|"):
            near[i] = near.get(i, 0) + (v.get("aff", 50) >= 62)
            foe[i] = foe.get(i, 0) + (v.get("riv", 0) >= 70)
    for s in staff:
        base = s.setdefault("power_base", s["power"])
        a = A.get(s["id"], {})
        rep = a.get("rep", min(90, base * .7 + 15))
        n = a.get("ok", 0) + a.get("no", 0)
        done = a.get("ok", 0) / n * 100 if n >= 3 else 50
        trust = max(0, min(100, 30 + 6 * near.get(s["id"], 0) - 8 * foe.get(s["id"], 0)))
        bonus = st.get("bonus", {}).get(s["id"], 0)
        s["power"] = max(5, min(99, round(.5 * base + .25 * rep + .15 * done + .1 * trust) + bonus))
        s["power_parts"] = {"직급": base, "평판": round(rep), "결재 성과": round(done), "신망": round(trust), "포상": bonus}
    return staff


def rotations(day):
    """오늘 진행 중인 해외 순환 근무. 기록은 사내 상태(data/society/state.json)에 있다."""
    st = read_json(DATA / "society" / "state.json") or {}
    return [t for t in st.get("rotations", []) if t["from"] <= day.isoformat() <= t["to"]]


LEAD = ("수석 애널리스트", "팀장", "연구실장")


def leads_apart(room, by):
    """팀 안에서 수석·팀장 자리를 표시한다. 화면은 이 자리를 얇은 칸막이로 두르고 책상을 크게 그린다."""
    if room["type"] == "team" and len(room["seats"]) > 1:
        for s in room["seats"]:
            if by[s["id"]]["rank"] in LEAD or by[s["id"]].get("team", {}).get("lead"):
                s["lead"] = True
                if room.get("narrow"):
                    s["x"] -= 10


def seats(room, members, by):
    x, y, w, h = room["rect"]
    if not members:
        return []
    if room["type"] == "office":
        sid = members[0]
        by[sid]["seat"] = [room["id"], 0]
        if room["id"] == "chair_office":  # 회장: 방 안쪽 깊숙이 앉고, 앞을 넓게 비워 접견석을 둔다
            return [{"id": sid, "x": x + w // 2, "y": y + 142, "big": True, "grand": True}]
        if room["id"] == "vc_office" and room.get("narrow"):
            return [{"id": sid, "x": x + w // 2, "y": y + 128, "big": True}]
        return [{"id": sid, "x": x + w // 2, "y": y + h // 2 - 12, "big": True}]
    if room["type"] == "reception":  # 안내 데스크 뒤에 나란히 앉는다
        out = []
        for i, sid in enumerate(members):
            by[sid]["seat"] = [room["id"], i]
            out.append({"id": sid, "x": x + w // 2 + (i * 2 - len(members) + 1) * 34, "y": y + 96})
        return out
    if room["type"] == "video":  # 해외 사무소장은 화상 벽의 화면에 나온다
        out = []
        for i, sid in enumerate(members):
            by[sid]["seat"] = [room["id"], i]
            out.append({"id": sid, "x": x + 50 + (i % 4) * ((w - 100) // 3), "y": y + 40 + (i // 4) * 80, "screen": True})
        return out
    # 팀 자리: 종목팀 5명(수석·재무·사업·어시스턴트 2)은 한 묶음, 나머지는 애널리스트와 어시스턴트가 옆자리
    leads = [m for m in members if not m.endswith("_ra")]
    stock_room = any(m.endswith("_sr") for m in members)
    lab_room = room["id"] in ("labs", "labs_b")
    macro_room = room["id"] == "macro_desk"
    if macro_room:  # 2026-12-31 HR 조직개편: 거시 데스크를 세 팀으로 나눠 앉힌다
        leads.sort(key=lambda m: (MACRO_TEAM.get(by[m]["seat_title"].replace(" 담당", ""), 9), m))
    if not stock_room and any(by[m].get("team") for m in leads):  # HR이 나눈 팀끼리 붙어 앉고, 팀장이 맨 앞이다
        leads.sort(key=lambda m: (by[m].get("team", {}).get("id", "~"), not by[m].get("team", {}).get("lead")))
    if lab_room:  # 연구실끼리 붙어 앉아야 파티션으로 나눌 수 있다
        leads.sort(key=lambda m: (int(m.split("_")[1]), {"": 0, "s": 1, "r": 2}[(m.split("_") + [""])[2]]))
    if stock_room:
        units = [[m, f"{m[:-3]}_fin", f"{m[:-3]}_biz", f"{m[:-3]}_fin_ra", f"{m[:-3]}_biz_ra"] + ([f"{m[:-3]}_chart"] if f"{m[:-3]}_chart" in by else []) for m in leads if m.endswith("_sr")]
        step = 62 if room.get("narrow") else 56
        unit_w = 3 * step + (14 if room.get("narrow") else 24)
    else:
        paired = any(m.endswith("_ra") for m in members)
        units = [[m] + ([m + "_ra"] if m + "_ra" in members else []) for m in leads]
        step = 62 if room.get("narrow") else 54
        unit_w = 2 * step + (20 if room.get("narrow") else 10) if paired else 92 if room.get("narrow") and not lab_room else 74
        if lab_room:  # 연구실 하나가 한 묶음: 실장이 앞에, 선임과 연구원이 그 뒤에 나란히 (한 줄이 아니라 네모)
            units, unit_w = [leads[i:i + 3] for i in range(0, len(leads), 3)], 2 * step + 40
    per_row = max(1, (w - 30) // unit_w)
    if macro_room and not room.get("narrow"):  # 팀마다 네모난 구획: 팀을 나란히 세우고 팀 안에서는 세로 3줄로 앉힌다 (칸막이로 사방을 두른다)
        team = lambda u: MACRO_TEAM.get(by[u[0]]["seat_title"].replace(" 담당", ""), 9)
        T = {}
        for u in units:
            T.setdefault(team(u), []).append(u)
        cols = {k: (len(v) + 2) // 3 for k, v in T.items()}
        gx, gap_y = 36, min(100, (h - 60) // 3)
        cx = x + (w - sum(cols.values()) * unit_w - gx * (len(T) - 1)) // 2
        out = []
        for k in sorted(T):
            for n, unit in enumerate(T[k]):
                ux, uy = cx + (n // 3) * unit_w, y + 74 + (n % 3) * gap_y
                for j, sid in enumerate(unit):
                    by[sid]["seat"] = [room["id"], len(out)]
                    out.append({"id": sid, "x": ux + (unit_w - step * (len(unit) - 1)) // 2 + j * step, "y": uy, "pod": None, "grp": f"macro_{k}", "gname": MACRO_NAMES[k], "box": True})
            cx += cols[k] * unit_w + gx
        return out
    if macro_room:  # 좁은 방: 팀 구획을 위아래로 쌓는다
        team = lambda u: MACRO_TEAM.get(by[u[0]]["seat_title"].replace(" 담당", ""), 9)
        T = {}
        for u in units:
            T.setdefault(team(u), []).append(u)
        per_row = min(per_row, 2)
        nrow = sum(-(-len(v) // per_row) for v in T.values())
        gy = min(80, (h - 146 - 100 * (len(T) - 1)) // max(nrow - len(T), 1))
        out, uy = [], y + 74
        for k in sorted(T):
            for n, unit in enumerate(T[k]):
                r_, c_ = divmod(n, per_row)
                ux = x + (w - min(per_row, len(T[k])) * unit_w) // 2 + c_ * unit_w
                for j, sid in enumerate(unit):
                    by[sid]["seat"] = [room["id"], len(out)]
                    out.append({"id": sid, "x": ux + (unit_w - step * (len(unit) - 1)) // 2 + j * step, "y": uy + r_ * gy, "pod": None, "grp": f"macro_{k}", "gname": MACRO_NAMES[k], "box": True})
            uy += (-(-len(T[k]) // per_row) - 1) * gy + 100
        return out
    if room.get("narrow") and not (stock_room or lab_room) and 2 < len(units) <= 8:  # 작은 팀은 한 줄이 아니라 네모나게 앉는다
        per_row = min(per_row, -(-len(units) // 2))
    rows = (len(units) + per_row - 1) // per_row
    wide = stock_room and room.get("narrow")
    y += 26 if room.get("art") else 0  # 벽에 액자가 걸린 방은 자리를 그 아래로 내린다
    gap_y = min(158 if wide else 146 if stock_room else 150 if lab_room else 112 if room.get("narrow") else 100, (h - 60 - (26 if room.get("art") else 0)) // max(rows, 1))
    out = []
    for i, unit in enumerate(units):
        r, c = divmod(i, per_row)
        n_in_row = min(per_row, len(units) - r * per_row)
        pitch = (w - 24) // n_in_row  # 한가운데로 몰지 않고 방 폭에 고르게
        ux = x + 12 + c * pitch + (pitch - unit_w) // 2
        uy = y + 74 + r * gap_y
        for j, sid in enumerate(unit):
            k, line = (j, 0) if j < 3 else (0, 1) if j == 5 else (j - 2, 1)  # 여섯째(차트 분석)는 수석 뒤 빈자리
            sx = ux + (unit_w - step * (min(3, len(unit)) - 1)) // 2 + k * step
            if lab_room:
                k, line = [(.5, 0), (0, 1), (1, 1)][j]
                sx = ux + (unit_w - step) // 2 + int(k * step)
            by[sid]["seat"] = [room["id"], len(out)]
            grp = gname = None
            if stock_room:
                grp, gname = unit[0], by[unit[0]]["seat_title"].replace(" 수석", " 팀")
            elif lab_room:
                k = int(sid.split("_")[1])
                grp, gname = f"lab_{k}", LABS[k] + " 연구실"
            elif macro_room:
                k = MACRO_TEAM.get(by[unit[0]]["seat_title"].replace(" 담당", ""), 9)
                grp, gname = f"macro_{k}", MACRO_NAMES[k]
            elif by[unit[0]].get("team"):
                grp, gname = by[unit[0]]["team"]["id"], by[unit[0]]["team"]["name"]
            out.append({"id": sid, "x": sx, "y": uy + line * (74 if wide else 66), "pod": by[sid]["cover"][0] if stock_room and j == 0 else None, "grp": grp, "gname": gname, **({"box": True} if grp else {})})  # 연구실은 저마다 네모난 구획
    return out


def partition(room, by, X):
    """HR이 나눈 팀 사이의 칸막이는 공사가 끝난 뒤에 선다 (works.py)."""
    for s in room["seats"]:
        if s.get("box") and by[s["id"]].get("team") and room["id"] not in X.get("_walls", []):
            del s["box"]


def open_air(fl, portrait):
    """옥상: 복도와 벽 없이 한 장소로 트여 있다. 엘리베이터에서 내리면 바로 정원과 도시가 보인다 (오너 지시).
    위쪽은 나무와 연못, 아래쪽은 잔디 마당이다. 나눈 방이 아니라 그림을 그리는 두 자리(parts)일 뿐이고, 행사 때는 마당에 무대를 놓는다."""
    w, h, up = (506, 560, 110) if portrait else (1298, 352, 80)  # up: 전망을 넓게 보도록 하늘을 더 둔 높이
    sky = round(h * (.16 if portrait else .2))  # 난간 너머 하늘. 마당에는 하늘이 없으니 그만큼 위로 겹친다 (site/js/garden.js band)
    H, r = up + h * 2 - sky, fl["rooms"][0]
    garden, yard = [0, up, w, h], [0, up + h - sky, w, h]
    at = lambda a, b: [round(yard[0] + w * a), round(yard[1] + h * b)]
    sp = spots({**r, "rect": garden})
    sp["stand"] += [at(a, .9) for a in ((.34, .5, .63, .78) if portrait else (.3, .5, .68, .8))] + [at(a, .62) for a in (.3, .5, .7)]
    sp.update(parts={"garden": garden, "yard": yard}, lift=[40, H - 26])
    r.update(rect=[0, 0, w, H], door=[40, H - 26], row="bot", spots=sp)
    for k in ("spine", "aisles"):
        fl.pop(k, None)
    fl.update(w=w, h=H, open=True, corridor=[H - 46, 40], elevator=[40, H - 26])
    return fl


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
    if room["type"] == "garden":  # 탁자와 벤치, 난간 앞 자리. 그림(site/js/garden.js)이 이 좌표에 가구를 놓는다
        at = lambda a, b: [round(x + w * a), round(y + h * b)]
        wide = w > h * 1.5
        T = [at(*p) for p in (((.30, .50), (.41, .76), (.53, .50), (.86, .52), (.93, .80)) if wide else ((.20, .47), (.47, .55), (.20, .68), (.50, .76), (.82, .72)))]
        B = [at(*p) for p in (((.20, .84), (.62, .86), (.78, .84), (.68, .33), (.46, .93)) if wide else ((.18, .88), (.50, .93), (.82, .90), (.61, .345), (.20, .335)))]  # 벤치
        return {"tables": [{"rect": [tx - 20, ty - 9, 40, 18], "chairs": [[tx - 17, ty - 13], [tx + 17, ty - 13], [tx - 17, ty + 30], [tx + 17, ty + 30]]} for tx, ty in T],
                "stand": [[bx + k, by] for bx, by in B for k in (-15, 15)], "benches": B, "view": [at(a, .25 if wide else .21) for a in ((.07, .22, .36, .64, .78, .93) if wide else (.10, .25, .75, .90))]}
    if room["type"] == "wc":
        n_ = max(2, (w - 4) // 36)  # 칸 하나의 폭 36: 넓은 화장실일수록 여러 칸
        cols = [x + 20 + k * (w - 40) // (n_ - 1) for k in range(n_)]
        if room["id"].startswith("wc_m"):  # 남자 화장실: 위쪽에 소변기 한 줄, 그 아래로 칸막이
            return {"stand": [[cx_, y + 146 + r_ * 62] for r_ in range(max(1, (h - 116) // 62)) for cx_ in cols], "urinal": [[cx_, y + 70] for cx_ in cols]}
        return {"stand": [[cx_, y + 84 + r_ * 62] for r_ in range(max(1, (h - 54) // 62)) for cx_ in cols]}
    if room["type"] == "canteen":  # 4인 식탁을 두 줄로. 식사 약속은 한 식탁에 둘러앉는다
        cols, rows = max(1, (w - 40) // 100), max(1, (h - 30) // 80)
        tables = []
        for r_ in range(rows):
            for c_ in range(cols):
                tx, ty = x + 26 + c_ * ((w - 40) // cols), y + 22 + r_ * ((h - 30) // rows)
                tw = min(70, (w - 40) // cols - 34)
                tables.append({"rect": [tx, ty + 20, tw, 18], "chairs": [[tx + 16, ty + 14], [tx + tw - 16, ty + 14], [tx + 16, ty + 54], [tx + tw - 16, ty + 54]]})
        return {"tables": tables, "stand": [[t["rect"][0] + 10, t["rect"][1] + 40] for t in tables]}
    if room["type"] == "pantry" and (room["id"] == "board_pantry" or room["id"][1:2].isdigit()):  # 원탁 둘레의 자리 (site/js/local.js pantryTables, CAFE 와 같은 식). 쉬러 온 사람도 탁자에 앉는다
        cols = max(2, (w - 30) // 74)
        return {"stand": [[round(x + w * (i + .5) / cols + a), round(y + h * b + c)] for b in ((.44, .63, .82) if h > 300 else (.55, .83)) for i in range(cols) for a, c in ((-29, 9), (29, 9), (0, -18), (0, 20))]}
    return {"stand": [[x + 40 + i * ((w - 80) // 4), cy + (12 if i % 2 else -12)] for i in range(5)]}


if __name__ == "__main__":
    r, f = build()
    print(f"roster {len(r['staff'])}명, 층 {len(f['floors'])}개")
