"""사내 행사. HR이 스스로 필요를 보고 정해 연다 (오너가 맡긴 일이라 건마다 승인을 받지 않는다).

- 철마다 도는 행사(RULES), 직원들이 지쳤을 때 여는 쉬는 자리(ease), HR 에이전트가 직접 내는 행사(결정의 event)가 있다.
- 사흘 전에 공지하고, 장소는 그날 아침 날씨와 계절을 보고 AURUM 홀과 옥상정원 가운데서 HR이 정한다.
- 누가 오는지는 그 시각에 비어 있는 사람 가운데 성격을 따른다. 오지 않는 사람도 있다.
- 일정은 날짜와 결정 파일에서 늘 같은 답이 나오게 계산한다. 따로 상태를 적지 않는다."""
import datetime as dt

import garden
import remarks
from common import rng, read_json, DATA

FOUNDED = dt.date(2026, 12, 14)  # 회사의 기록이 시작된 날
HALL, ROOF = "event_hall", "roof_garden"
SEOL, CHUSEOK = {2027: (2, 5)}, {2027: (9, 14)}  # shortcut: 음력 명절 전 마지막 근무일. 그해가 오기 전에 더한다


def workday(d, back=False):
    while d.weekday() >= 5:
        d += dt.timedelta(days=-1 if back else 1)
    return d


def nth(y, m, wd, n):
    """그달 n번째 그 요일. n이 음수면 뒤에서."""
    L = [d for d in (dt.date(y, m, 1) + dt.timedelta(k) for k in range(31)) if d.month == m and d.weekday() == wd]
    return L[n - 1 if n > 0 else n]


# 종류: (이름, 시각, 길이, 장소 성향 hall|roof|any, 소개, 여는 말, [(성격, 한마디)], 맺는 말, 기분 오름)
KIND = {
 "open": ("옥상정원 개소식", 15 * 60 + 30, 20, "roof", "새로 연 옥상정원에서 테이프를 자르고 함께 걷습니다. 따뜻한 코코아를 준비합니다.", "건물관리본부가 닷새 동안 만든 정원입니다. 테이프부터 자르겠습니다. 하나, 둘, 셋!",
          [("따뜻", "여기서 마시는 첫 잔이네요. 고생하신 분들 감사합니다!"), ("유쾌", "이제 도망칠 곳이 생겼습니다. 아, 쉬러 올 곳이요."), ("꼼꼼", "난간 높이까지 마음에 듭니다."), ("조용", "저는 연못 옆자리로 하겠습니다."), ("직설", "추운데 예쁩니다.")], "잔이 식기 전에 한 바퀴씩 돌아보세요.", .05),
 "town": ("타운홀 미팅", 16 * 60, 30, "hall", "회사가 어디로 가는지 묻고 답하는 자리입니다. 질문은 익명 게시판에 먼저 올려 주셔도 됩니다.", "타운홀을 시작하겠습니다. 오늘은 발표보다 질문을 먼저 받겠습니다.",
          [("꼼꼼", "성적표에서 짧은 기간이 약한 까닭을 듣고 싶습니다."), ("직설", "회의가 너무 많습니다. 줄일 계획이 있습니까?"), ("따뜻", "새로 오신 분들이 적응하기 쉬워졌다고 합니다. 이 말은 꼭 하고 싶었습니다."), ("유쾌", "질문은 아니고요, 카페 2호점 줄이 줄어서 행복합니다."), ("조용", "야간조도 참여할 수 있게 녹화를 올려 주시면 좋겠습니다.")], "받은 질문은 답을 정리해 공지에 올리겠습니다. 시간 내주셔서 고맙습니다.", .02),
 "mingle": ("본부·연구소 교류의 장", 16 * 60 + 30, 30, "any", "본부와 연구소가 한 탁자에 섞여 앉습니다. 이름표에는 직함 대신 요즘 빠진 것을 적어 주세요.", "오늘은 같은 부서끼리 앉으시면 벌칙이 있습니다.",
            [("유쾌", "이름표에 '체스'라고 썼더니 벌써 두 분이 도전장을 내셨습니다."), ("따뜻", "메신저로만 뵙던 분이네요! 드디어 얼굴을 봅니다."), ("꼼꼼", "연구 노트 주제를 여기서 하나 건졌습니다."), ("조용", "구석 자리가 제일 편한데, 오늘은 가운데로 나와 봤습니다."), ("직설", "서로 무슨 일을 하는지 삼 분이면 알 수 있는데 그동안 왜 안 물었을까요.")], "오늘 만난 분께 내일 쪽지 한 통 어떠세요?", .05),
 "bbq": ("바비큐 타임", 17 * 60 + 40, 60, "roof", "옥상 그릴에 불을 피웁니다. 고기를 드시지 않는 분을 위해 구운 채소와 두부도 준비합니다.", "불 올라왔습니다! 집게는 제가 먼저 잡겠습니다.",
         [("유쾌", "뒤집는 시점을 두고 퀀트팀에서 모형을 만들고 있습니다."), ("직설", "지금입니다. 지금 뒤집으세요."), ("따뜻", "먼저 드세요. 저는 굽는 게 더 좋아요."), ("꼼꼼", "굽는 면마다 이 분씩, 기록하면서 하고 있습니다."), ("조용", "버섯이 제일 맛있네요.")], "불 끄는 것까지가 바비큐입니다. 정리 도와주신 분들 감사합니다!", .07),
 "day100": ("창립 100일", 16 * 60, 30, "any", "회사가 기록을 쌓기 시작한 지 100일입니다. 그동안 틀린 것과 고친 것을 함께 봅니다.", "백 일 동안 적은 예측을 지우지 않고 채점해 왔습니다. 모두 여러분이 한 일입니다.",
            [("꼼꼼", "첫 주 원장을 다시 봤습니다. 지우지 않은 것이 제일 잘한 일이었습니다."), ("따뜻", "처음 온 날 길을 잃었을 때 데려다주신 분, 기억하고 있습니다!"), ("유쾌", "백일 떡은 백 명과 나눠야 한다던데 저희는 삼백 명입니다."), ("직설", "백 일은 짧습니다. 천 일에 다시 봅시다."), ("조용", "꾸준히 왔다는 게 좋습니다.")], "떡은 뒤쪽에 있습니다. 한 사람에 두 개씩입니다!", .06),
 "seol": ("설맞이 윷놀이", 15 * 60, 40, "hall", "떡국을 나누고 층 대항 윷놀이를 합니다.", "새해 복 많이 받으세요! 윷은 던지고, 일은 오늘만 내려놓겠습니다.",
          [("유쾌", "모 아니면 도라더니 진짜 도가 나왔습니다."), ("직설", "방금 그건 낙입니다. 영상 돌려 보시죠."), ("꼼꼼", "윷의 확률은 반반이 아닙니다. 평평한 쪽이 조금 더 나옵니다."), ("따뜻", "떡국 한 그릇씩 드셔야 한 살 더 드시는 겁니다!"), ("조용", "말은 제가 놓겠습니다. 던지는 건 부담스러워서요.")], "우승 층에는 다음 주 간식을 보내겠습니다. 명절 잘 쇠세요!", .07),
 "chuseok": ("한가위 송편 빚기", 15 * 60, 40, "any", "둘러앉아 송편을 빚습니다. 모양은 평가하지 않습니다.", "예쁘게 빚으면 좋은 일이 생긴다고 합니다. 근거는 확인하지 못했습니다.",
             [("유쾌", "만두라고 하셔도 상처받지 않겠습니다."), ("꼼꼼", "한 개에 이십 그램으로 맞췄습니다."), ("따뜻", "할머니께 배운 모양이에요. 같이 해 봐요!"), ("직설", "맛은 다 같습니다."), ("조용", "손으로 하는 일이 마음이 편하네요.")], "빚은 송편은 집에 가져가세요. 달 보러 일찍 들어가시고요.", .07),
 "xmas": ("크리스마스 파티", 15 * 60 + 30, 40, "hall", "만 원 안쪽의 선물을 하나씩 가져와 제비로 바꿉니다.", "메리 크리스마스! 선물 교환 먼저 하겠습니다.",
          [("유쾌", "제가 뽑은 게 제가 가져온 선물입니다."), ("따뜻", "손으로 쓴 카드가 들어 있네요. 오래 간직할게요!"), ("꼼꼼", "포장지를 다시 쓸 수 있게 테이프를 안 붙였습니다."), ("직설", "양말입니다. 실용적이네요."), ("조용", "캐럴 소리가 좋아서 조금 더 있다 가겠습니다.")], "한 해 동안 고생 많으셨습니다. 따뜻한 연말 보내세요!", .08),
 "workshop": ("전 직원 워크숍", 13 * 60 + 30, 110, "hall", "한 분기 동안 가장 크게 틀린 예측을 함께 뜯어보고, 다음 분기에 바꿀 것 세 가지를 정합니다.", "오늘의 재료는 우리가 가장 크게 틀린 예측입니다. 누구 탓인지는 묻지 않겠습니다.",
              [("꼼꼼", "틀린 이유를 세 갈래로 나눠 봤습니다. 자료, 해석, 그리고 시기입니다."), ("직설", "반증 조건을 안 적은 것이 가장 컸습니다."), ("유쾌", "포스트잇이 벽을 다 덮었습니다. 벽을 더 주세요."), ("따뜻", "틀린 이야기를 편하게 꺼낼 수 있어서 좋았습니다."), ("조용", "조용히 적어 낼 시간이 있어서 좋았습니다.")], "정한 세 가지는 공지에 올리고 다음 워크숍 때 지켰는지 보겠습니다.", .04),
 "cherry": ("벚꽃 커피", 15 * 60, 30, "roof", "옥상 벚나무 아래에서 커피를 마십니다.", "꽃이 지기 전에 모셨습니다. 커피는 HR이 삽니다!",
            [("따뜻", "일 년에 며칠 안 되는 날이네요. 나오길 잘했어요."), ("유쾌", "커피에 꽃잎이 들어갔는데 그냥 마셨습니다."), ("조용", "바람이 좋네요."), ("꼼꼼", "꽃잎이 몇 장인지 세어 보고 있습니다. 다섯 장입니다."), ("직설", "십 분만 있으려 했는데 더 있겠습니다.")], "잔은 반납대에 부탁드려요. 꽃잎은 가져가셔도 됩니다.", .06),
 "melon": ("수박 데이", 15 * 60, 25, "any", "가장 더운 주에 수박을 자릅니다.", "잘 익은 것으로 골라 왔습니다. 두드려 보고 샀습니다!",
           [("유쾌", "씨 멀리 뱉기 대회는 안 하나요?"), ("직설", "달다. 아, 답니다."), ("꼼꼼", "가운데부터 드시면 안 됩니다. 공평하게 자르겠습니다."), ("따뜻", "야간조 몫은 냉장고에 따로 넣어 뒀어요."), ("조용", "시원하네요. 살 것 같습니다.")], "남은 수박은 층마다 탕비실에 넣어 두겠습니다.", .06),
 "autumn": ("가을 음악회", 17 * 60 + 40, 40, "any", "첼로와 피아노를 켜는 동료들이 세 곡을 들려줍니다.", "악기를 배우는 동료가 이렇게 많은 줄 몰랐습니다. 첫 곡 시작하겠습니다.",
            [("따뜻", "연습하느라 점심을 거르셨다고 들었어요. 정말 좋았습니다!"), ("조용", "마지막 곡에서 조금 울컥했습니다."), ("유쾌", "앙코르를 외쳤더니 준비한 게 더 없다고 하십니다."), ("꼼꼼", "박자가 한 번도 흔들리지 않았습니다."), ("직설", "돈 내고 들어도 됩니다.")], "오늘 연주해 주신 분들께 큰 박수 부탁드립니다.", .07),
 "snow": ("첫눈 핫초코", 15 * 60, 15, "roof", "첫눈이 왔습니다. 잠깐 나와 핫초코 한 잔 하세요.", "첫눈입니다! 미끄러우니 천천히 걸으세요.",
          [("유쾌", "눈사람 이름은 '손절'로 정했습니다."), ("따뜻", "장갑 여분 있어요. 끼고 드세요!"), ("조용", "소리가 없어서 좋습니다."), ("꼼꼼", "데크에 모래를 뿌려 두었습니다."), ("직설", "오 분이면 충분합니다. 춥습니다.")], "감기 걸리지 않게 얼른 들어가세요!", .06),
 "ease": ("한숨 돌리는 오후", 15 * 60 + 20, 25, "any", "요즘 다들 바빠 보여서 차와 과일을 차려 두었습니다. 일 이야기는 없습니다.", "오늘은 아무것도 정하지 않습니다. 앉았다 가세요.",
          [("따뜻", "이런 자리가 필요했어요. 고맙습니다."), ("직설", "십오 분만 있겠습니다. 그래도 왔습니다."), ("유쾌", "아무것도 안 하는 회의, 제 취향입니다."), ("조용", "차가 따뜻하네요."), ("꼼꼼", "잠깐 쉬니 아까 못 본 오타가 떠올랐습니다.")], "힘들 때는 상담 창구도 열려 있습니다. 천천히 들어가세요.", .05),
}


def proposals(day):
    """HR 에이전트가 낸 행사 [(날, 누가, 내용)]. 낸 날에서 이틀 뒤부터 30일 안의 근무일만 받는다."""
    import agents
    out = []
    for k in range(32, -1, -1):
        d = day - dt.timedelta(days=k)
        for i, p in ((agents.load(d) or {}).get("people") or {}).items():
            e = p.get("event")
            if e and i.startswith("hr_"):
                on = dt.date.fromisoformat(e["date"])
                if 2 <= (on - d).days <= 30 and on.weekday() < 5:
                    out.append((on, i, e))
    return out


def snowed(d):
    w = (read_json(DATA / "society" / "inputs" / f"{d.isoformat()}.json") or {}).get("wx") or {}
    return bool(w.get("snow"))


def fixed(y):
    """그해의 정해진 행사 {날짜: 종류}. 겹치면 앞의 것이 이긴다."""
    L = [(garden.plan()[-1][0] if garden.plan() else None, "open"), (workday(FOUNDED + dt.timedelta(days=99)), "day100")]
    L += [(workday(dt.date(y, *x[y]), True), k) for x, k in ((SEOL, "seol"), (CHUSEOK, "chuseok")) if y in x] + [(workday(dt.date(y, 12, 24), True), "xmas")]
    L += [(nth(y, m, 4, 3), "workshop") for m in (3, 6, 9, 11)] + [(nth(y, 4, 2, 1), "cherry"), (nth(y, 7, 3, 4), "melon"), (nth(y, 10, 3, 4), "autumn")]
    L += [(nth(y, m, 4, -1), "bbq") for m in range(5, 11)] + [(nth(y, m, 2, 2), "town") for m in range(1, 13)] + [(nth(y, m, 3, 3), "mingle") for m in range(1, 13)]
    out = {}
    for d, k in L:  # 앞의 것이 먼저다. 이틀 안에 다른 행사가 있으면 한 주를 미루거나 당기고, 그래도 겹치면 그달은 거른다
        d = next((x for x in (d, d + dt.timedelta(days=7), d - dt.timedelta(days=7)) if not any(abs((x - q).days) < 4 for q in out)), None) if d and d.year == y and k in ("town", "mingle", "bbq", "workshop") else d
        if d and d.year == y:
            out.setdefault(d, k)
    return out


def on(day):
    """그날의 행사 하나. {"kind", "name", "m", "dur", "place", "about", "by"} 또는 None"""
    if day.weekday() >= 5:
        return None
    k = fixed(day.year).get(day)
    if k:
        name, m, dur, place, about, *_ = KIND[k]
        return {"kind": k, "name": name, "m": m, "dur": dur, "place": place, "about": about, "by": "hr_4"}
    near = lambda d: any((d + dt.timedelta(n)) in fixed((d + dt.timedelta(n)).year) for n in range(-2, 3))
    for d, i, e in proposals(day):  # 한 주에 하나만: 정해진 행사와 이틀 안에 붙으면 받지 않는다
        if d == day and not near(day):
            return {"kind": "own", "name": e["name"], "m": e["m"], "dur": e["dur"], "place": {"홀": "hall", "옥상": "roof"}.get(e["place"], "any"), "about": e["about"], "by": i, "open": e.get("open"), "lines": e.get("lines") or []}
    return None


def venue(D, e):
    """그날 아침의 판단: (장소, 이유)."""
    t, wet = garden.outdoors(D)
    ready = garden.opened(D.day, e["m"])
    if not ready or e["place"] == "hall":
        return HALL, "" if ready else "옥상정원이 아직 공사 중이라"
    if e["kind"] in ("open", "snow") and t >= -9:  # 잠깐 나갔다 들어오는 행사는 추워도 밖에서 한다
        return ROOF, f"낮 기온이 {t}도쯤이라"
    if wet:
        return HALL, "밤사이 눈비가 와서"
    if t < 9:
        return HALL, f"낮 기온이 {t}도쯤이라 밖은 추워서"
    if t > 31:
        return HALL, f"낮 기온이 {t}도를 넘겨 밖은 더워서"
    return ROOF, f"낮 기온이 {t}도쯤이고 비 소식이 없어"


# 축사: 임원의 성격대로. 짧게 하는 사람, 웃기려는 사람, 숫자를 꺼내는 사람
SPEECH = {"따뜻": "축하드립니다. 여기 오신 분들 얼굴을 한 분씩 보고 있었습니다. 그게 오늘 제일 좋은 일입니다.", "꼼꼼": "축사를 세 장 써 왔는데 한 줄만 읽겠습니다. 준비한 분들의 손이 보입니다.", "유쾌": "제가 말이 길면 누가 불을 꺼 주십시오. 축하합니다. 끝입니다!",
          "직설": "길게 하지 않겠습니다. 잘 만들었습니다. 잘 쓰십시오.", "조용": "앞에 서는 일이 서툽니다. 그래도 이 말은 직접 하고 싶었습니다. 고맙습니다."}
SHOW = {"첼로": "첼로로 짧은 곡 하나 켜 보겠습니다. 다들 아는 곡이 제일 떨립니다.", "피아노": "피아노 치겠습니다. 틀리면 모른 척해 주세요.", "클래식 LP 수집": "가져온 판을 한 장 틀겠습니다. 바늘 내려가는 소리부터 들어 보세요.", "체스": "눈을 가리고 체스를 두겠습니다. 상대하실 분?", "퍼즐": "큐브를 일 분 안에 맞춰 보겠습니다. 시간 재 주세요!",
        "서예": "큰 붓으로 오늘의 한 글자를 쓰겠습니다. 먹 튀니 앞줄은 조심하세요.", "바둑": "묘수풀이를 내겠습니다. 먼저 맞히는 분께 커피를 삽니다.", "프랑스 요리": "크레프를 한 손으로 뒤집어 보겠습니다. 떨어지면 제가 먹겠습니다.", "마라톤": "제자리에서 한 발로 오래 버티기, 저를 이기실 분 나오세요!", "보드게임": "카드 마술 하나 보여 드리겠습니다. 한 장 골라 주세요."}
FIT = {"speech": {"open", "day100", "seol", "chuseok", "xmas", "workshop", "own"}, "show": {"open", "day100", "mingle", "xmas", "autumn", "bbq", "ease", "own"}}  # HR이 어울린다고 보는 자리


def extra(D, e, lead, m, come, top):
    """축사와 장기자랑 [(사람, 말)]. 에이전트가 스스로 나서겠다고 한 것(결정의 stage)이 먼저고, 없으면 성향을 따른다. 아무도 나서지 않는 날도 있다."""
    S, out, r, span = D.S, [], rng("stage", D.day.isoformat(), e["name"]), (m, m + e["dur"])
    keen = [(i, d["stage"]["text"]) for i, d in D.ai.items() if d.get("stage") and i in S and i != lead and not S[i].get("branch") and (i in come or i in top or D.free(i, *span))]
    out += keen[:2]
    if e["kind"] in FIT["speech"] and not any(S[i]["rank"] in ("회장", "부회장", "C-Level", "연구소장", "감사본부장") for i, _ in out):
        boss = [i for i in ("chairman", "vc", "lab_head", "audit_head", "cio", "ce", "hr_0") if i in S and i != lead and i not in top and (i in come or D.free(i, *span)) and r.random() < .1 + .7 * D.tr[i]["E"]]
        out += [(i, SPEECH[remarks.temper(S[i])]) for i in boss[:1]]
    if e["kind"] in FIT["show"] and len(out) < 2:
        act = [i for i in come if set(S[i].get("hobby") or []) & set(SHOW) and r.random() < .05 + .5 * max(0, D.tr[i]["E"] - .4) + (.2 if {"대담함", "엉뚱함"} & set(S[i]["personality"]) else 0)]
        out += [(i, SHOW[next(h for h in S[i]["hobby"] if h in SHOW)]) for i in act[:1]]
    return out


WHERE = {HALL: "11F AURUM 홀", ROOF: "옥상정원"}
when = lambda m: f"{m // 60:02d}:{m % 60:02d}"


def step(D):
    S, day, iso = D.S, D.day, D.day.isoformat()
    host = next((i for i in ("hr_4", "hr_1", "hr_2", "hr_0") if i in S), None)
    if not host or day.weekday() >= 5:
        return
    d, n = day, 0
    while n < 3:  # 사흘 전 근무일에 알린다
        d += dt.timedelta(days=1)
        n += d.weekday() < 5
    a = on(d)
    if a and a["kind"] not in ("open", "snow"):
        D.notices.append({"t": f"{iso}T10:40+09:00", "cat": "행사", "title": f"[행사] {d.month}월 {d.day}일 {a['name']}", "by": S[a["by"]]["title"] if a["by"] in S else S[host]["title"], "pin": d.isoformat(),
                          "body": f"{a['about']} {d.month}월 {d.day}일 {when(a['m'])}. " + ("장소는 11F AURUM 홀입니다." if a["place"] == "hall" else "장소는 당일 아침 날씨를 보고 AURUM 홀과 옥상정원 가운데서 정해 알려 드립니다.") + " 오고 싶은 분만 오시면 됩니다."})
        if "hr_0" in S and host != "hr_0":
            D.dm(10 * 60 + 20, host, "hr_0", [(host, f"{d.month}월 {d.day}일에 {a['name']} 열겠습니다."), ("hr_0", "좋습니다. 오는 사람을 세지 말고, 안 오는 까닭을 들어 봅시다.")])
    e = on(day)
    calm = [D.A[i]["stress"] for i in S if i in D.A and not S[i].get("branch")]
    if not e and (day.month == 12 or day.month < 3) and snowed(day) and not any(snowed(day - dt.timedelta(k)) for k in range(1, 40)):
        e = {"kind": "snow", "by": host, **dict(zip(("name", "m", "dur", "place", "about"), KIND["snow"][:5]))}
    last = (D.st.get("party") or {}).get("ease", "2026-01-01")
    if not e and calm and sum(calm) / len(calm) > .4 and day.weekday() in (1, 3) and (day - dt.date.fromisoformat(last)).days >= 12:
        D.st["party"] = {"ease": iso}
        e = {"kind": "ease", "by": host, **dict(zip(("name", "m", "dur", "place", "about"), KIND["ease"][:5]))}
    if not e:
        return
    place, why = venue(D, e)
    lead = e["by"] if e["by"] in S else host
    r = rng("party", iso, e["name"])
    hq = [i for i in S if not S[i].get("branch") and S[i]["rank"] not in ("바리스타",)]
    m = next((e["m"] + k for k in (0, 10, 20, 30, 40) if D.free(lead, e["m"] + k, e["m"] + k + e["dur"])), None)
    if m is None:
        lead, m = next(((i, e["m"]) for i in ("hr_4", "hr_2", "hr_1", "hr_3", "hr_0") if i in S and D.free(i, e["m"], e["m"] + e["dur"])), (None, None))
    if not lead:
        return
    at_, title = f"{iso}T08:50+09:00", e["name"]
    D.notices.append({"t": at_, "cat": "행사", "title": f"[행사] 오늘 {when(m)} {title}", "by": S[lead]["title"], "body": f"{e['about']} 장소는 {WHERE[place]}입니다.{' ' + why + (' 짧게 엽니다.' if '짧게' not in why and e['kind'] in ('open', 'snow') else ' 이곳으로 정했습니다.') if why else ''} 바쁘지 않은 분은 얼굴을 보러 와 주세요."})
    crew = garden.team(S) or [i for i in ("admin_0",) if i in S]
    if crew:
        D.memo(8 * 60 + 56, lead, crew[0], f"{title} 자리 준비", f"오늘 {when(m)} {WHERE[place]}입니다. {'잔디 마당에 무대와 난로, 바람막이를' if place == ROOF and garden.outdoors(D)[0] < 10 else '잔디 마당에 무대와 의자를' if place == ROOF else '의자와 마이크를'} 부탁드립니다.")
        if place == ROOF and D.free(crew[0], m - 38, m - 12):  # 행사 때만 놓고, 끝나면 걷는다
            D.add(m - 38, "work_start", crew[0], ROOF, f"{title} 무대와 소품을 놓습니다.", dur=25, tag="행사 준비")
    # 오는 사람: 사교적일수록, 지쳐 있을수록 쉬는 자리에 온다. 안 오는 사람도 있다
    go = lambda i: .25 + .6 * D.tr[i]["E"] + (.2 * D.A[i]["stress"] if e["kind"] == "ease" else 0) - (.25 if place == ROOF and garden.likes(D, i) == 0 else 0)
    come = [i for i in sorted(hq, key=lambda i: r.random()) if i != lead and D.free(i, m, m + e["dur"]) and r.random() < go(i)]
    if e["kind"] == "mingle":  # 본부와 연구소를 반씩
        lab, hqs = [i for i in come if S[i]["dept"] == "연구소"], [i for i in come if S[i]["dept"] != "연구소"]
        come = [x for p in zip(lab, hqs) for x in p]
    if e["kind"] == "open":
        come = [i for i in garden.team(S) if D.free(i, m, m + e["dur"])] + [i for i in come if S[i]["dept"] != "건물관리"]
    top = [i for i in ("chairman", "vc", "hr_0") if i in S and i != lead and D.free(i, m, m + e["dur"])] if e["kind"] in ("town", "day100", "open", "workshop") else []
    come = [i for i in come if i not in top][:44]
    if len(come) < 6:
        return
    opening, lines, closing, lift = (KIND[e["kind"]][5], KIND[e["kind"]][6], KIND[e["kind"]][7], KIND[e["kind"]][8]) if e["kind"] in KIND else (e.get("open") or f"{title} 시작하겠습니다. 편하게 즐겨 주세요.", [], "와 주셔서 고맙습니다. 다음에도 재밌는 걸로 찾아오겠습니다!", .05)
    by = {}
    for i in come:
        by.setdefault(remarks.temper(S[i]), i)
    say = [(by[k], x) for k, x in lines if k in by]
    r.shuffle(say)
    say = say[:3 if e["dur"] < 30 else 4]
    if e.get("lines"):  # 에이전트가 적은 진행 대사
        say = list(zip([by[k] for k in by][:4], e["lines"][:4]))
    up = list(dict.fromkeys(top[:1] + [i for i, _ in say]))[:4]
    L = [["A", opening], ["*", {"bbq": "잘 먹겠습니다!", "seol": "새해 복 많이 받으세요!", "xmas": "메리 크리스마스!", "open": "와, 예쁘다!", "day100": "축하합니다!"}.get(e["kind"], "안녕하세요!")]]
    if e["kind"] == "open":  # 만든 사람이 먼저 말한다
        maker = next((i for i in garden.team(S) if i in come), None)
        if maker:
            up = ([maker] + [i for i in up if i != maker])[:4]
            L.append(["0", f"이름은 '{garden.STYLE[garden.style(S)][0]}'입니다. 제일 오래 고민한 건 나무가 아니라 앉을 자리였습니다."])
        if top and top[0] in up:
            L.append([str(up.index(top[0])), "일하다 막히면 올라오십시오. 내려갈 때는 답을 하나 들고 가시고요."])
    if top and e["kind"] in ("town", "day100", "workshop"):
        post = next((p for p in reversed(D.st.get("board_tail", [])) if p.get("cat") in ("제안", "질문", "불만")), None)
        L.append([str(up.index(top[0])), "틀린 것을 지우지 않는 회사라는 말, 여러분이 지켜 주고 계십니다."])
        if post and e["kind"] == "town":
            L += [["A", f"게시판에 올라온 글입니다. '{post['title']}'"], [str(up.index(top[0])), "답을 미루지 않겠습니다. 이번 주 안에 HR이 공지로 답하게 하겠습니다."]]
    more, TOP = extra(D, e, lead, m, come, top), ("회장", "부회장", "C-Level", "연구소장", "감사본부장")
    for i, _ in more:
        if i not in up:
            up = up[:4] + [i] if len(up) < 5 else up
    L += [[str(up.index(i)), s_] for i, s_ in more if i in up and S[i]["rank"] in TOP]  # 축사
    L += [[str(up.index(i)), x] for i, x in say if i in up]
    for i, s_ in more:
        if i in up and S[i]["rank"] not in TOP:  # 공연과 장기자랑
            L += [["A", "이번에는 무대에 서겠다는 분이 계십니다."], [str(up.index(i)), s_], ["*", "와, 멋지다!"]]
    L += [["A", closing], ["*", "고맙습니다!"]]
    D.add(m, "ceremony", lead, place, opening, dur=e["dur"], with_=up + [i for i in come if i not in up], title=title, dlg=L, winners=len(up))
    D.say(m, "행사", f"{WHERE[place]}에서 {title}{'이' if (ord(title[-1]) - 0xAC00) % 28 else '가'} 열렸다. {len(come) + len(top)}명이 왔다.{' ' + why + ' ' + ('밖에서' if place == ROOF else '안에서') + (' 짧게' if e['kind'] in ('open', 'snow') else '') + ' 열었다.' if why else ''}", [lead] + up)
    for i in come + up + [lead]:
        D.A[i]["mood"] = min(1, D.A[i]["mood"] + lift)
        D.A[i]["stress"] = max(0, D.A[i]["stress"] - lift * .8)


def coming(day, n=14):
    """앞으로 두 주의 행사 (HR 에이전트의 brief 에 들어간다)."""
    return [f"{d.month}월 {d.day}일 {e['name']}" for d in (day + dt.timedelta(k) for k in range(n)) for e in [on(d)] if e]
