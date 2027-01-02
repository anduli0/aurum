"""직원 프로필(학력·경력·수상·성격·외모)과 과 분위기·운영 방식. 업무에 맞는 전공과 경력만 배정한다.

2026-12-30 오너 지시: 명문대 위주, 업무와 전공·경력 매칭, 직무 다변화, 프로필 강화, 외모·성격 다변화.
직원은 모두 가상의 AI 캐릭터다. 전 직장은 실명 없이 업종으로만 적는다.
"""
import re


HYPS = ["하버드대", "예일대", "프린스턴대", "스탠퍼드대"]
OTHER = ["MIT", "펜실베이니아대 와튼스쿨", "컬럼비아대", "시카고대", "옥스퍼드대", "케임브리지대", "런던정경대(LSE)",
         "서울대", "KAIST", "HEC 파리", "도쿄대", "싱가포르국립대", "칭화대", "UC 버클리", "칼텍"]

M = {"econ": "경제학", "fin": "재무·금융", "acct": "회계학", "cs": "컴퓨터과학", "ee": "전기전자공학", "stat": "통계학",
     "math": "응용수학", "phys": "물리학", "law": "법학", "pol": "정치학", "psych": "심리학", "bio": "생명과학", "med": "의학",
     "chem": "화학공학", "biz": "경영학", "ie": "산업공학", "journ": "언론정보학", "phil": "철학", "ir": "국제관계학",
     "geo": "지리학", "pubpol": "공공정책학", "energy": "에너지자원공학", "ling": "언어학", "soc": "사회학", "mse": "재료공학"}

# 경력 유형: (출신 표기, 첫 직장 후보, 다음 직장 후보)
BG = {
    "sellside": ("셀사이드 리서치 출신", ["글로벌 투자은행 주식리서치부 어소시에이트", "대형 증권사 리서치센터 RA"],
                 ["글로벌 투자은행 섹터 애널리스트", "대형 증권사 리서치센터 섹터 담당 애널리스트"]),
    "buyside": ("바이사이드 출신", ["자산운용사 리서치 애널리스트"], ["롱숏 헤지펀드 섹터 포트폴리오 매니저", "자산운용사 펀드매니저"]),
    "consulting": ("전략 컨설팅 출신", ["글로벌 전략 컨설팅펌 비즈니스 애널리스트"], ["글로벌 전략 컨설팅펌 인게이지먼트 매니저"]),
    "pe": ("사모펀드 출신", ["투자은행 M&A 자문 애널리스트"], ["사모펀드(PE) 투자팀 어소시에이트", "사모펀드(PE) 투자팀 VP"]),
    "audit": ("회계법인 출신", ["대형 회계법인 감사본부 회계사"], ["대형 회계법인 재무실사(FDD)팀 매니저"]),
    "regulator": ("금융감독당국 출신", ["금융감독당국 자본시장 조사국 조사역"],
                  ["금융감독당국 공시심사실 선임조사역", "증권거래 감독기구 집행국 선임조사역"]),
    "centralbank": ("중앙은행 출신", ["중앙은행 조사국 이코노미스트"], ["중앙은행 통화정책국 과장", "국제금융기구 이코노미스트"]),
    "econprof": ("경제학 교수 출신", ["대학 경제학과 조교수"], ["대학 경제학과 부교수 (거시·금융)"]),
    "statprof": ("통계학 교수 출신", ["대학 통계학과 조교수"], ["대학 통계학과 부교수 (시계열·베이지안)"]),
    "prof": ("교수 출신", ["대학 박사후연구원"], ["대학 부교수", "대학 정교수"]),
    "startup": ("스타트업 출신", ["AI 스타트업 창업 멤버", "핀테크 스타트업 데이터 리드"], ["시리즈 B 스타트업 CFO", "테크 스타트업 공동창업자"]),
    "bigtech": ("빅테크 출신", ["빅테크 소프트웨어 엔지니어"], ["빅테크 전략·사업개발 매니저", "빅테크 프로덕트 매니저"]),
    "chip": ("반도체 엔지니어 출신", ["반도체 제조사 공정 엔지니어", "반도체 장비사 필드 엔지니어"], ["반도체 설계사 제품 매니저"]),
    "pharma": ("제약·의료 출신", ["대학병원 전공의", "제약사 임상개발 연구원"], ["바이오텍 사업개발 디렉터"]),
    "luxury": ("소비재 업계 출신", ["럭셔리 하우스 머천다이징 매니저", "글로벌 유통사 바이어"], ["소비재 기업 브랜드 전략 디렉터"]),
    "quant": ("퀀트 펀드 출신", ["퀀트 헤지펀드 리서처"], ["퀀트 헤지펀드 포트폴리오 매니저", "시장조성사 퀀트 트레이더"]),
    "journalist": ("언론 출신", ["경제지 증권부 기자"], ["통신사 워싱턴 특파원", "경제지 데스크"]),
    "law": ("로펌 출신", ["대형 로펌 증권·규제팀 변호사"], ["대형 로펌 파트너 변호사"]),
    "energy": ("에너지 업계 출신", ["원유 트레이딩 하우스 애널리스트", "에너지 메이저 수급 분석가"],
               ["원자재 헤지펀드 에너지 포트폴리오 매니저", "투자은행 원자재 리서치 스트래티지스트"]),
    "social": ("소셜 데이터 출신", ["소셜 미디어 기업 데이터 사이언티스트"], ["여론조사 기관 계량분석 책임", "정치 컨설팅 메시지 분석가"]),
    "hr": ("인사 컨설팅 출신", ["인사 컨설팅펌 컨설턴트"], ["글로벌 금융사 인재개발 매니저"]),
    "ops": ("운영 출신", ["증권사 운영지원팀"], ["거래소 IT 운영 매니저", "데이터센터 신뢰성 엔지니어(SRE)"]),
    "secretary": ("임원 비서실 출신", ["글로벌 금융사 임원 비서"], ["투자은행 대표실 수석 비서"]),
    "ir": ("IR·PB 출신", ["상장사 IR 담당"], ["프라이빗 뱅크 시니어 PB"]),
    "vc": ("벤처캐피털 출신", ["벤처캐피털 심사역"], ["성장투자 펀드 수석 심사역"]),
    "thinktank": ("싱크탱크 출신", ["정책 연구원 연구위원"], ["싱크탱크 선임연구위원", "국제기구 정책 자문관"]),
    "cafe": ("호텔 카페 출신", ["특급 호텔 라운지 바리스타"], ["스페셜티 커피 로스터리 헤드 바리스타"]),
    "technical": ("트레이딩 데스크 출신", ["투자은행 주식 트레이더"], ["프랍 트레이딩펌 차트 전략가"]),
}

AWARDS = {
    "cert_fin": ["CFA", "FRM", "CAIA"], "cert_acct": ["공인회계사(CPA)", "CFA"], "cert_law": ["변호사 자격 (뉴욕주)"],
    "acad": ["학부 수석 졸업 (숨마 쿰 라우데)", "파이 베타 카파 회원", "박사학위 논문 최우수상", "학과 최우수 졸업논문상",
             "국제수학올림피아드 은메달", "전미 대학 토론대회 우승", "로즈 장학생 최종 후보", "풀브라이트 장학생"],
    "pro": ["기관투자자 설문 섹터 리서치 상위 3위", "업계 '40세 이하 유망주 40인' 선정", "리서치 정확도 평가 섹터 1위", "올해의 딜 실사팀 선정", "사내 최우수 리포트상"],
    "scholar": ["우수 논문상 (계량경제 분야 학회)", "젊은 경제학자상 최종 후보", "우수 강의상", "데이터 분석 경진대회 그랜드마스터", "국제 학술지 최다 인용 논문상"],
}

PERSONALITY = ["꼼꼼함", "대담함", "차분함", "경쟁적", "느긋함", "직설적", "다정함", "냉철함", "호기심 많음", "고집 셈",
               "유머러스", "완벽주의", "신중함", "열정적", "과묵함", "분석적", "사교적", "원칙주의", "낙천적", "예민함",
               "승부욕 강함", "겸손함", "카리스마", "수줍음", "엉뚱함", "의리파", "츤데레", "모범생", "자유분방", "끈질김",
               "눈치 빠름", "허당미", "뚝심", "섬세함", "쿨함", "수다쟁이"]
WORK_STYLE = ["새벽형. 개장 세 시간 전에 이미 자리에 있다", "마감 직전 집중력이 폭발한다", "화이트보드 없이는 생각을 못 한다",
              "모든 판단을 한 장으로 줄여야 직성이 풀린다", "숫자를 세 번 검산한 뒤에야 보낸다", "반대 논리부터 세우고 시작한다",
              "말보다 표로 설득한다", "질문을 먼저 던지고 답은 나중에 한다", "혼자 깊게 파고든 뒤 한 번에 공유한다",
              "옆자리와 계속 떠들면서 일한다", "체크리스트를 만들고 하나씩 지운다", "헤드폰을 끼면 아무도 못 말린다"]
HOBBY = ["새벽 러닝", "테니스", "클래식 LP 수집", "체스", "베이킹", "등산", "와인 테이스팅", "필름 카메라", "요트", "피아노",
         "바둑", "드립 커피", "프랑스 요리", "미술관 순례", "마라톤", "보드게임", "첼로", "수영", "고양이 집사", "퍼즐",
         "골프", "서예", "식물 키우기", "SF 소설"]
STRENGTH = ["숫자 뒤의 이야기를 읽는다", "틀렸을 때 가장 먼저 인정한다", "복잡한 것을 한 문장으로 줄인다", "출처를 끝까지 추적한다",
            "남들이 안 보는 각주를 읽는다", "회의를 20분 안에 끝낸다", "압박 속에서 더 침착해진다", "누구와도 금방 친해진다",
            "가설을 빨리 세우고 빨리 버린다", "한 번 맡은 종목은 끝까지 판다"]
WEAKNESS = ["커피 없이는 오전이 없다", "완벽주의라 마감이 아슬아슬하다", "칭찬에 약하다", "회의가 길어지면 낙서를 한다",
            "디저트를 못 지나친다", "경쟁 상대의 성적표를 자꾸 확인한다", "메모가 본인만 알아보는 암호다", "월요일 아침에 말수가 없다"]
QUIRKS = ["\"숫자로 말씀드리면요\"", "\"출처부터 볼게요\"", "\"한 줄로 정리하면요\"", "\"근거 등급이 뭐죠?\"",
          "\"반대로 생각해 보면요\"", "\"일단 커피부터요\"", "\"제 판단은 이렇습니다\"", "\"확인하고 다시 올게요\"",
          "\"이건 가설입니다\"", "\"표본이 얼마예요?\"", "\"리스크부터 봅시다\"", "\"좋아요, 다음\"", "\"AURUM답게 갑시다\"",
          "\"결론부터 말씀드리면\"", "\"그래서 숫자가 뭐예요?\"", "\"반증 조건은요?\""]
PRIDE = ["AURUM 명함은 제 경력에서 가장 무거운 한 장입니다.", "여기서는 옆자리가 전부 각 분야 최고입니다. 매일 배웁니다.",
         "틀린 예측도 지우지 않는 회사, 그래서 제 이름을 걸 수 있습니다.", "AURUM 배지를 달고 출근하는 아침이 제일 좋습니다.",
         "최고가 모인 곳에서 최고 기준으로 일합니다. 그게 AURUM입니다.", "우리 리포트에는 근거 없는 문장이 한 줄도 없습니다.",
         "AURUM의 숫자는 우리가 끝까지 책임집니다.", "어디 다니냐고 물으면 그냥 웃습니다. AURUM이니까요.",
         "이 팀에서 일한다는 게 제 가장 큰 자랑입니다.", "성적표를 전부 공개하는 회사는 여기뿐입니다. 자신 있으니까요."]

# AURUM 정신
CULTURE = {
    "motto": "PROBATUM AURUM — 시험을 거친 금만 남는다",
    "credo": ["최고의 인재가, 최고의 기준으로 일한다.", "틀린 예측은 지우지 않는다. 고쳐서 이긴다.",
              "근거 없는 확신은 AURUM의 것이 아니다.", "AURUM의 이름으로 나간 숫자는 끝까지 책임진다.",
              "동료의 성과는 나의 자부심이다."],
    "ritual": ["08:15 데스크별 아침 구호", "전 직원 금색 A 배지 패용", "주간 최우수 예측 사례 로비 게시 (주간 채점 가동 후)"],
}

# 업계 운영 방식을 조직에 적용 (item 3). 일반적으로 알려진 업계 관행을 정리한 것이다.
PRACTICE = [
    {"from": "셀사이드 리서치", "to": "RA 미시 · 거시 · 규제·뉴스",
     "rules": ["개장 전 모닝 미팅: 데스크별로 밤사이 변화와 오늘의 결론을 3분씩 보고한다",
               "분석 종목 5인 체제: 수석이 의견을, 재무 담당이 모델을, 사업 담당이 산업 점검을 맡고 어시스턴트 둘이 자료와 기초 분석을 받친다",
               "발간 전 감독 애널리스트(과장) 승인과 컴플라이언스 검토를 반드시 거친다",
               "실적 발표 전 프리뷰, 발표 뒤 리뷰와 모델 갱신을 정해진 날짜에 낸다",
               "정보 차단벽: 미공개 정보는 쓰지 않고, 모든 문장에 공개 출처를 단다"]},
    {"from": "전략 컨설팅", "to": "전 부서 보고 방식 · HR",
     "rules": ["결론 먼저(피라미드 원칙): 보고의 첫 문장은 결론이다",
               "가설 주도: 가설을 먼저 세우고, 그것을 깨뜨릴 자료부터 찾는다",
               "빠짐없이 겹침없이(MECE) 쟁점 나무로 문제를 쪼갠다",
               "프로젝트가 끝나면 상호 평가를 하고, 성과에 따라 승진하거나 물러난다"]},
    {"from": "사모펀드(PE)", "to": "임원 결재 · 컴플라이언스 · 신종목발굴",
     "rules": ["투자심의위원회(IC): 10F 보고 회의에서 투자 논거와 반증 조건을 함께 심의한다",
               "실사 점검표: 회계·사업·법률·경영진 항목을 빠짐없이 확인한 뒤에만 의견을 낸다",
               "레드팀: 컴플라이언스가 반대 논리를 맡아 통합 원고를 공격한다",
               "사후 점검: 편입 뒤 100일, 이후 분기마다 처음 논거가 살아 있는지 다시 본다"]},
]

# 발언 추적 대상. 공개 발언의 보도를 뉴스 검색 RSS로 모은다(scripts/voices.py). X·Threads 원문 직접 수집은 유료 API라 미연동이고, 열려 있는 커뮤니티(feeds.community)로 대신한다.
WATCHLIST = [  # (이름, 구분, 검색어, 관련 종목)
    ("도널드 트럼프", "정책·정치", '"Trump" (tariff OR Fed OR chips OR "Truth Social") markets', []),
    ("연준 의장·위원", "정책·정치", '"Fed" (chair OR governor) says rates', []),
    ("일론 머스크", "빅테크·AI 경영진", '"Elon Musk" (says OR posts OR X)', ["TSLA", "SPCX"]),
    ("다리오 아모데이", "Anthropic 경영진", '"Dario Amodei"', ["ANT"]),
    ("다니엘라 아모데이·Anthropic 임원", "Anthropic 경영진", 'Anthropic ("Daniela Amodei" OR "Jared Kaplan" OR "Jack Clark" OR "Mike Krieger")', ["ANT"]),
    ("샘 올트먼", "빅테크·AI 경영진", '"Sam Altman" says', ["MSFT", "ANT"]),
    ("젠슨 황", "빅테크·AI 경영진", '"Jensen Huang" says', ["NVDA"]),
    ("마크 저커버그", "빅테크·AI 경영진", '"Mark Zuckerberg" (says OR Threads)', ["META"]),
    ("사티아 나델라", "빅테크·AI 경영진", '"Satya Nadella" says', ["MSFT"]),
    ("리사 수", "빅테크·AI 경영진", '"Lisa Su" AMD', ["AMD"]),
]

DESK_SPEC = {  # 종목 데스크별: (사업 담당 경력, 사업 담당 전공, 키워드)
    "bigtech": (["bigtech", "startup", "consulting"], ["cs", "ee", "biz"], ["클라우드", "광고", "AI 투자", "플랫폼 규제"]),
    "semi": (["chip", "sellside", "bigtech"], ["ee", "mse", "phys"], ["파운드리", "메모리", "AI 가속기", "수출 통제", "공정"]),
    "growth": (["startup", "vc", "bigtech"], ["cs", "phys", "ie"], ["AI 모델", "우주", "전기차", "상장 초기", "성장주"]),
    "consumer": (["luxury", "consulting", "buyside"], ["biz", "econ", "soc"], ["럭셔리", "소비 심리", "유통", "브랜드", "중국 수요"]),
    "health": (["pharma", "consulting", "sellside"], ["med", "bio", "chem"], ["임상", "신약", "FDA", "비만 치료제", "특허 만료"]),
}
MACRO_KW = {"거시 Risk": ["경기 침체", "신용 위험", "꼬리 위험"], "FED": ["금리", "연준", "FOMC", "통화정책"],
            "인수·합병": ["M&A", "공개매수", "반독점 심사"], "주식·밸류에이션": ["PER", "주식 위험 프리미엄", "밸류에이션"],
            "배당": ["배당", "자사주 매입", "주주환원"], "지수": ["S&P 500", "나스닥", "지수 편입"], "펀드": ["자금 흐름", "ETF", "수급"],
            "지표통계": ["고용", "물가", "CPI", "GDP", "계절조정"], "선물": ["선물", "옵션", "변동성 지수"],
            "외환": ["달러", "유로", "환율"], "섹터·산업": ["섹터 순환", "업종 비교"], "부동산": ["리츠", "주택", "상업용 부동산"]}


def spec(sid, title, dept, desk):
    """업무 → (경력 유형 후보, 전공 후보, 대학원 후보, 검색 키워드, 자격 후보)"""
    if sid.endswith("_fin"):
        return ["audit", "sellside", "pe"], ["acct", "fin", "econ"], ["MBA", "회계학 석사"], ["재무제표", "실적", "현금흐름", "밸류에이션", "모델"], "cert_acct"
    if sid.endswith("_biz"):
        b, m, k = DESK_SPEC[desk]
        return b, m, ["MBA", "공학 석사"], ["사업 구조", "경쟁사", "공급망", "산업 점검"] + k, "cert_fin"
    if sid.endswith("_sr"):
        return ["sellside", "buyside", "pe"], DESK_SPEC[desk][1] + ["fin"], ["MBA", "금융공학 석사"], ["투자 의견", "분석 종목", "시나리오", "반증 조건"] + DESK_SPEC[desk][2], "cert_fin"
    if sid.startswith("head_") and desk:
        return ["sellside", "buyside"], DESK_SPEC[desk][1] + ["econ"], ["MBA"], ["데스크 총괄", "감독 애널리스트", "결재"] + DESK_SPEC[desk][2], "cert_fin"
    if sid.startswith("macro_") or sid == "head_macro":
        k = title.replace(" 담당", "")
        bgs = {"FED": ["centralbank", "econprof"], "지표통계": ["statprof", "centralbank"], "인수·합병": ["pe", "law"],
               "부동산": ["pe", "buyside"], "선물": ["quant", "technical"], "외환": ["centralbank", "buyside"]}.get(k, ["centralbank", "econprof", "sellside", "buyside"])
        return bgs, ["econ", "stat", "fin"], ["경제학 박사", "MBA", "통계학 박사"], ["거시", "경기"] + MACRO_KW.get(k, ["거시 총괄", "결재"]), "cert_fin"
    if sid.startswith("oil_"):
        return ["energy"], ["energy", "econ", "chem"], ["에너지경제학 석사", "MBA"], ["유가", "WTI", "브렌트", "원유 재고", "OPEC+", "정제 마진", "지정학", "인플레이션"], "cert_fin"
    if sid.startswith("sns_"):
        return ["social", "journalist", "thinktank"], ["ling", "pol", "stat", "psych"], ["계산사회과학 석사", "정치학 박사"], ["여론", "SNS", "X", "Threads", "발언 분석", "행간", "의도", "트럼프", "머스크", "아모데이", "임원 발언"], "acad"
    if sid.startswith("reg_"):
        return ["regulator", "law", "journalist"], ["law", "pol", "pubpol"], ["법학전문석사(JD)", "공공정책 석사"], ["규제", "감독", "법률", "정치", "뉴스", "제재", "수출 통제", "반독점"], "cert_law"
    if sid.startswith("ta_"):
        return ["technical", "quant"], ["math", "phys", "fin"], ["금융공학 석사"], ["차트", "기술적분석", "이동평균", "거래량", "추세", "단기 신호"], "cert_fin"
    if sid.startswith("quant_") or sid == "qh":
        return ["quant", "statprof", "startup"], ["stat", "math", "phys", "cs"], ["통계학 박사", "물리학 박사", "금융공학 석사"], ["퀀트", "기준 예측", "채점", "백테스트", "구간 보정", "변동성", "확률"], "acad"
    if sid.startswith("scout_"):
        return ["vc", "startup", "pe"], ["biz", "cs", "econ"], ["MBA"], ["신종목", "발굴", "편입 후보", "상장 예정", "실사"], "cert_fin"
    if sid.startswith("client"):
        return ["ir", "consulting"], ["biz", "psych", "econ"], ["MBA"], ["고객", "종목 요청", "접수", "회신", "편입", "편출"], "cert_fin"
    if sid.startswith("hr_"):
        return ["hr", "consulting"], ["psych", "biz", "soc"], ["조직심리학 석사", "MBA"], ["인사", "채용", "평가", "보상", "교육", "승진", "배치", "조직문화"], "none"
    if sid.startswith("records_"):
        return ["ops", "thinktank"], ["cs", "pubpol", "journ"], ["기록관리학 석사", "공학 석사"], ["기록 보존", "아카이브", "자료 정리", "데이터 최적화", "정기 간행물"], "none"
    if sid.startswith("cafe_"):
        return ["cafe"], ["biz"], ["MBA"], ["커피", "바리스타", "카페", "라떼아트"], "none"
    if sid.startswith("admin_"):
        return ["ops", "startup"], ["cs", "ie", "biz"], ["공학 석사"], ["운영", "서무", "배포", "수집", "서버", "자동화"], "none"
    if sid.startswith("comp_") or sid == "audit_head":
        return ["regulator", "audit", "law"], ["law", "acct", "pubpol"], ["법학전문석사(JD)", "회계학 석사"], ["컴플라이언스", "감사", "팩트체크", "위험 관리", "내부규칙", "고충", "레드팀"], "cert_law"
    if re.fullmatch(r"lab_\d+(_s|_r)?", sid):
        i = int(sid.split("_")[1])
        bg = [["statprof"], ["prof", "bigtech"], ["econprof"], ["prof", "consulting"], ["law", "thinktank"], ["thinktank"],
              ["journalist"], ["prof", "thinktank"], ["prof"]][i]
        mj = [["stat", "math"], ["cs"], ["econ"], ["biz"], ["law", "pubpol"], ["ir"], ["journ"], ["psych", "pol", "geo"], ["phil"]][i]
        return bg, mj, [f"{M[mj[0]]} 박사"], ["연구 노트", "논문", re.sub(r" (연구실장|선임연구원|연구원)$", "", title)], "acad"
    if sid.startswith("office_"):
        return ["journalist", "thinktank", "sellside"], ["ir", "econ", "pol"], ["국제관계학 석사", "MBA"], ["해외 동향", "외신", "현지 시장", title.split(" ")[0]], "cert_fin"
    if sid.startswith("brief_"):
        return ["journalist", "thinktank", "hr"], ["journ", "econ", "pol", "soc"], ["언론정보학 석사", "MBA"], ["시사 브리핑", "사내 교육", "교육자료", "정보 공유", "공지", "외부 강사"], "none"
    if "sec" in sid:
        return ["secretary"], ["biz", "ir", "ling"], ["MBA"], ["일정", "의전", "보고", "브리핑"], "none"
    if sid in ("lab_head", "lab_deputy"):
        return ["econprof", "prof"], ["econ", "stat"], ["경제학 박사"], ["연구소", "연구 총괄"], "acad"
    if sid == "ce":
        return ["econprof", "centralbank"], ["econ"], ["경제학 박사"], ["거시 판단", "경제 전망", "금리"], "acad"
    return ["sellside", "buyside", "pe", "consulting"], ["econ", "fin", "biz"], ["MBA"], ["투자 판단", "결재", "경영"], "cert_fin"


FOUNDED, HIRED = "2026-12-15", "2026-12-31"  # 창립 멤버 / 2026-12-31 채용


RA_STEPS = ["글로벌 투자은행 리서치부 인턴", "자산운용사 리서치 인턴", "대학 계량연구실 연구조교", "전략 컨설팅펌 인턴",
            "AI 스타트업 데이터 인턴", "중앙은행 조사국 인턴", "회계법인 인턴"]


def make(sid, title, rank, dept, desk, r, new_hire=False):
    ra = rank == "리서치 어시스턴트"
    bgs, majors, grads, kws, cert = spec(sid.removesuffix("_ra"), title, dept, desk)
    if ra:
        kws = ["자료 수집", "데이터 정리", "보조", "리서치 어시스턴트"] + kws
    bg = BG[r.choice(bgs)]
    senior = rank in ("회장", "부회장", "C-Level", "연구소장", "부소장", "감사본부장", "과장", "수석 애널리스트", "팀장", "연구실장", "선임연구원", "지사장")
    school = lambda: r.choice(HYPS) if r.random() < 0.72 else r.choice(OTHER)
    major = M[r.choice(majors)]
    grad_year = r.randint(2021, 2025) if ra else r.randint(1988, 2000) if rank in ("회장", "부회장") else r.randint(1996, 2010) if senior else r.randint(2010, 2021)
    edu = [{"school": school(), "degree": "학사", "major": major, "year": grad_year}]
    if senior or (not ra and r.random() < 0.55):
        g = r.choice(grads)
        edu.append({"school": school(), "degree": g, "major": "" if g in ("MBA", "법학전문석사(JD)") else g.replace(" 박사", "").replace(" 석사", ""),
                    "year": grad_year + r.randint(3, 6)})
    y = edu[-1]["year"]
    steps = [r.choice(RA_STEPS)] if ra else [r.choice(bg[1])] + ([r.choice(bg[2])] if senior or r.random() < 0.6 else [])
    career, end = [], 2026
    span = max(len(steps), end - y)
    cut = y + max(1, span // len(steps)) if len(steps) > 1 else end
    for k, s_ in enumerate(steps):
        a, b = (y, cut) if k == 0 else (cut, end)
        career.append({"org": s_, "years": f"{a}~{max(a + 1, b)}"})
    awards = []
    if not ra and cert in ("cert_fin", "cert_acct", "cert_law") and r.random() < 0.8:
        awards.append(r.choice(AWARDS[cert]))
    awards += r.sample(AWARDS["acad"], 1 if ra or r.random() < 0.7 else 0)
    awards += r.sample(AWARDS["scholar" if cert == "acad" else "pro"], 0 if ra else 2 if senior else (1 if r.random() < 0.5 else 0))
    if sid.startswith("cafe_"):  # 바리스타는 명문대 학위가 아니라 커피 실무로 뽑는다 (직무에 맞는 채용)
        edu = [{"school": "호텔외식조리 전문학교", "degree": "전문학사", "major": "바리스타·커피", "year": 2016}]
        awards = ["SCA 바리스타 스킬 프로페셔널", "라떼아트 대회 입상"]
    return {
        "edu": edu, "career_list": career, "career": "신진 리서치 인재" if ra else bg[0], "awards": awards,
        "keywords": sorted(set(kws)), "joined": HIRED if new_hire else FOUNDED,
        "personality": r.sample(PERSONALITY, 3), "work_style": r.choice(WORK_STYLE), "hobby": r.sample(HOBBY, 2),
        "strength": r.choice(STRENGTH), "weakness": r.choice(WEAKNESS), "quirk": r.choice(QUIRKS), "pride": r.choice(PRIDE),
        "bio": f"{edu[0]['school']}에서 {major} 전공. 직전 경력은 {steps[-1]}. AURUM에서는 {title} 자리에서 {' · '.join(kws[:3])} 업무를 맡는다.",
    }


# ---------- 외모 ----------
SKIN = ["#fde6d6", "#f9d9c2", "#f2c9a8", "#e6b48c", "#cf976c", "#a8714b", "#7d4f33"]
HAIR = ["#1c1612", "#2e211a", "#4a3324", "#6e4c31", "#9c7346", "#c9a46a", "#3a3a44", "#7b3b2a", "#5a2f3a", "#e3cfa0", "#2c3550"]
HAIR_GREY = ["#b9b6b0", "#d8d4cc", "#8f8b85"]
EYES = ["#3a2a20", "#4a3526", "#2f4a6b", "#3e6b52", "#6b4a2a", "#55505e", "#1f1a18"]
M_STYLES = ["short", "side", "slick", "curly", "wavy", "crop", "comma", "quiff", "mop", "bald"]
F_STYLES = ["bob", "long", "pony", "bun", "wave", "pixie", "twin", "hime", "half", "curl"]
M_SUIT = ["#1f2a44", "#2d3038", "#17181c", "#4d515a", "#3f3329", "#22303f", "#3a2f3f", "#2f4038", "#5a4a3a", "#2a2f55"]
F_SUIT = ["#ece4d4", "#b48d5c", "#17181c", "#22304a", "#c99a94", "#2f5a4f", "#6b2e35", "#d9c7e0", "#a8c0d6", "#e8d5a0", "#f0b8a8"]
TIE = ["#7a1f2b", "#c9a24b", "#1f3a68", "#2f5a3f", "#8b8f99", "#5a2a5e", "#d06a4a", "#3a7a8a"]
F_SHOES = ["#17181c", "#c99a7a", "#6b1f2a", "#ece4d4"]
M_SHOES = ["#3a2418", "#17181c", "#5b3a24"]


SKIN_W = [0.24, 0.24, 0.2, 0.14, 0.09, 0.05, 0.04]  # 2026-12-31 오너 지시: 밝은 피부톤 비중을 높인다


def skin(r, salt=""):
    """예전과 같은 난수 하나를 쓰고(다른 외모가 바뀌지 않게) 그 순위를 가중 분포로 옮긴다. 칸 안의 위치는 salt 해시로 정한다."""
    import hashlib
    u = int(hashlib.md5(salt.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    q = (SKIN.index(r.choice(SKIN)) + u) / len(SKIN)
    acc = 0
    for c, w in zip(SKIN, SKIN_W):
        acc += w
        if q <= acc:
            return c
    return SKIN[-1]


def look(g, old, r):
    k = r.getstate()[1][:4]  # 이 사람의 난수 상태를 칸 안 위치의 씨앗으로 쓴다 (난수를 더 뽑지 않는다)
    return {
        "g": g, "skin": skin(r, str(k)), "hair": r.choice(HAIR_GREY if old and r.random() < 0.6 else HAIR),
        "style": r.choice(M_STYLES if g == "m" else F_STYLES), "eyes": r.choice(EYES),
        "eye": r.choice(["round", "round", "sparkle", "droopy", "sharp", "smile"]),
        "brow": r.choice(["soft", "thick", "arched", "worried"]), "mouth": r.choice(["smile", "smile", "cat", "open", "small"]),
        "face": r.choice(["round", "round", "soft", "long"]), "h": round(r.uniform(0.93, 1.07), 2),
        "suit": r.choice(M_SUIT if g == "m" else F_SUIT), "pattern": r.choice(["plain", "plain", "plain", "pinstripe", "check"]),
        "vest": g == "m" and r.random() < 0.25, "tie": r.choice(TIE), "tie_kind": r.choice(["tie", "tie", "tie", "bow"]) if g == "m" else r.choice(["none", "none", "ribbon"]),
        "shoes": r.choice(M_SHOES if g == "m" else F_SHOES), "bottom": "pants" if g == "m" or r.random() < 0.4 else "skirt",
        "beard": r.choice(["none"] * 7 + ["stubble", "mustache", "goatee"]) if g == "m" else "none",
        "freckles": r.random() < 0.15, "mole": r.random() < 0.12, "blush": r.choice(["#f4a39a", "#f7b0a0", "#f29aa8"]),
        "hairpin": g == "f" and r.choice([None, None, "pin", "band", "ribbon"]) or None,
        "glasses": r.choice([None, None, None, "round", "square", "half"]),
        "acc": sorted(r.sample(["watch", "square", "pearls", "scarf", "brooch", "earrings", "cuff"] if g == "f"
                               else ["watch", "square", "cuff"], 2)),
    }


KNIT = ["#d9cbb0", "#2f3b55", "#3f5a46", "#7a2e38", "#b8895a", "#8a8d93", "#e8e2d4", "#5a4a6a"]
CHINO = ["#c2ab84", "#4a5260", "#7b6a52", "#2f3440", "#9a8f7c"]


def casual(look, sid, rank):
    """연구소 복장: 니트·카디건·셔츠 차림, 넥타이 없음, 치노와 스니커즈. 소장·부소장·지사장은 넥타이 없는 정장."""
    import hashlib
    h = int(hashlib.md5(sid.encode()).hexdigest()[:8], 16)
    if rank in ("연구소장", "부소장", "지사장"):
        look.update({"dress": "suit", "tie_kind": "none", "vest": False})
        return look
    style = ["knit", "knit", "cardigan", "cardigan", "shirt", "suit"][h % 6]
    look.update({"dress": style, "tie_kind": "none", "vest": False, "pattern": "plain",
                 "suit": KNIT[(h >> 4) % len(KNIT)] if style != "suit" else look["suit"],
                 "pants": CHINO[(h >> 8) % len(CHINO)], "bottom": "pants" if look["g"] == "m" or (h >> 12) % 3 else look["bottom"],
                 "shoes": "#f2efe8" if (h >> 14) % 2 else look["shoes"], "sneaker": bool((h >> 14) % 2)})
    return look


# ---------- 과 분위기 (item 12): 방마다 말투와 속도가 다르다 ----------
# chat: 잡담 빈도(0~1), lines: 잡담·혼잣말, mood: 한 줄 설명
VIBE = {
    "quant_room": (0.10, "조용하고 건조하다. 키보드 소리와 숫자만 오간다", ["표본이 부족해요.", "p값 말고 효과 크기요.", "백테스트 다시 돌릴게요.", "…수렴했다."]),
    "ta_desk": (0.35, "모니터 여섯 대, 눈은 차트에. 말이 빠르다", ["이평선부터 그려 볼게요.", "거래량 확인했어요?", "여기가 지지선입니다."]),
    "compliance": (0.08, "엄숙하다. 빨간 펜과 규정집, 농담은 드물다", ["출처 주소가 안 열려요.", "이 문장, 근거 등급이 뭐죠?", "규정 3조 2항입니다."]),
    "macro_desk": (0.30, "세계 시계 아래 학구적인 토론이 이어진다", ["연준 의사록 보셨어요?", "실질금리로 봐야죠.", "고용 지표, 수정치도 봐야 해요."]),
    "oil_desk": (0.40, "원유 지도와 재고표. 새벽 뉴스에 가장 먼저 반응한다", ["재고표 업데이트했어요.", "OPEC+ 일정표 붙여 뒀어요.", "브렌트-WTI 스프레드 볼까요?"]),
    "semi_desk": (0.30, "가장 바쁜 층. 공급망 도표가 벽을 덮었다", ["공급망 도표 같이 봐요.", "가이던스가 관건이죠.", "수출 통제 일정 다시 봐요."]),
    "bigtech_desk": (0.45, "캐주얼하고 빠르다. 서서 하는 5분 회의가 많다", ["설비투자 표 정리했어요.", "클라우드 쪽 가정부터 맞춰요.", "이거 데모 써 봤는데요."]),
    "growth_desk": (0.50, "스타트업 같은 활기. 화이트보드가 낙서로 가득하다", ["일정표는 원문으로 확인해요.", "성장률 가정, 다시 흔들어 봐요.", "이 아이디어 화이트보드에 적어요!"]),
    "consumer_desk": (0.50, "취향이 좋다. 잡지와 시향지, 매장 답사 이야기", ["매장 답사 메모 공유할게요.", "그 스카프 색 정말 예뻐요.", "시장 조사하다 보면 배고파요."]),
    "health_desk": (0.25, "차분하고 정확하다. 임상 일정표가 붙어 있다", ["임상 일정표 업데이트했어요.", "부작용 표부터 봅시다.", "FDA 일정 확인했어요."]),
    "reg_desk": (0.30, "뉴스 채널이 항상 켜져 있다. 속보에 다 같이 고개를 든다", ["속보는 원문부터 확인합시다.", "법안 원문 구했어요.", "일정 캘린더에 넣었어요."]),
    "sns_desk": (0.55, "화면마다 타임라인. 말 한마디의 속뜻을 두고 토론한다", ["원문 전체를 읽어야 해요.", "단어 선택을 지난번과 비교해요.", "누구 들으라고 한 말일까요?", "말한 것보다 뺀 것을 봐요."]),
    "scout_desk": (0.45, "보물찾기 분위기. 후보 명단이 매일 바뀐다", ["이 회사 아세요?", "상장 서류 목록 훑을게요.", "실사표 채워 볼게요."]),
    "hr_desk": (0.50, "따뜻하다. 간식 바구니와 생일 달력", ["이번 달 생일자 세 분이에요.", "교육 일정 잡았어요.", "면담 어떠셨어요?"]),
    "lobby_cafe": (0.55, "원두 볶는 냄새와 낮은 재즈. 층이 다른 사람들이 여기서 만난다", ["라떼 아트 하트로 할게요.", "오늘 원두는 에티오피아예요.", "늘 드시던 걸로요?"]),
    "records_desk": (0.20, "서고처럼 조용하다. 라벨기 소리와 보존 기한 달력", ["이 자료 보존 기한이 언제죠?", "중복본은 정리했어요.", "원본은 절대 안 지웁니다."]),
    "admin_desk": (0.40, "묵묵하고 든든하다. 뭐든 여기 물어보면 된다", ["회의실 잡아 뒀어요.", "비품 채웠습니다."]),
    "client_desk": (0.60, "밝고 정중하다. 전화벨과 미소", ["요청서 잘 받았습니다.", "회신 문안 봐 주세요.", "고객 응대는 우리가 최고죠."]),
    "ops_desk": (0.20, "상황판 앞 야간 근무. 초록불이면 평화롭다", ["수집 정상입니다.", "배포 끝났어요.", "재시도 한 번 있었어요."]),
    "labs": (0.25, "대학 연구실 같다. 책 더미와 긴 침묵, 가끔 긴 토론", ["그 논문 읽어 보셨어요?", "가정이 너무 세요.", "각주에 답이 있어요."]),
    "chair_sec": (0.20, "빈틈없다. 일정표가 분 단위다", ["회장님 일정 5분 당겨졌어요.", "브리핑 다섯 줄로 줄였습니다."]),
    "vc_sec": (0.20, "조용하고 빠르다", ["부회장님 다음 일정은 10층입니다."]),
    "audit_sec": (0.10, "말수가 적다", ["감사 일정 확정됐습니다."]),
    "lab_sec": (0.30, "온화하다", ["세미나실 예약했어요."]),
}
SMALLTALK = ["점심 뭐 드실래요?", "어제 야근하셨어요?", "커피 한 잔 하실래요?", "주말에 뭐 하세요?", "새로 온 분 보셨어요?",
             "로비 꽃 바뀐 거 보셨어요?", "오늘 엘리베이터 빨리 오네요.", "이번 주 채점 기대돼요.", "넥타이 멋진데요?",
             "AURUM 다니길 잘했어요.", "우리 팀 요즘 분위기 좋죠?", "역시 우리 회사예요."]
