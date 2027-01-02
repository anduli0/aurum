"""프로필에 적힌 특성이 실제 행동이 된다. 일하는 방식, 강점, 약점마다 하루에 드러나는 일이 정해져 있다.

- 근무 시간: 출퇴근 시각은 직급이 아니라 성격이 정한다. 모범생과 새벽형은 일찍 나오고, 느긋한 사람은 늦게 나온다. 퇴근은 19:30이고 남고 먼저 가는 것은 attend.py 가 정한다 (hours → 명부, 화면의 출퇴근에 반영)
- 보고: 일하는 방식에 따라 말하는 순서와 내용이 다르다 (shape)
- 어울림: 월요일 아침, 헤드폰을 낀 오후, 혼자 파고드는 오전에는 커피 청을 넘긴다 (open_to)
- 하루 한 번쯤 그 사람다운 일이 일어난다 (daily)
- 칭찬·반려를 받았을 때의 기분 변화가 사람마다 다르다 (feel)"""
from chatter import josa
from common import rng

# 성격과 일하는 방식이 (출근, 퇴근)을 몇 분 당기고 미는지
HOURS = {"새벽형. 개장 세 시간 전에 이미 자리에 있다": (-120, -30), "마감 직전 집중력이 폭발한다": (20, 60), "완벽주의라 마감이 아슬아슬하다": (0, 40), "커피 없이는 오전이 없다": (15, 0),
         "월요일 아침에 말수가 없다": (10, 0), "혼자 깊게 파고든 뒤 한 번에 공유한다": (-15, 10),
         "느긋함": (40, -15), "자유분방": (45, -20), "엉뚱함": (20, 0), "허당미": (25, 5), "쿨함": (15, -25), "낙천적": (10, -10), "수다쟁이": (5, 5),
         "모범생": (-35, 10), "원칙주의": (-25, 0), "열정적": (-25, 25), "완벽주의": (-20, 40), "승부욕 강함": (-20, 25), "경쟁적": (-20, 20), "꼼꼼함": (-15, 10), "똑부러짐": (-20, 0),
         "신중함": (-10, 0), "끈질김": (-10, 30), "뚝심": (-10, 15), "조용함": (-10, 0), "예민함": (-5, 0), "다정함": (0, -5)}
FREE = ("회장", "부회장", "C-Level", "연구소장", "부소장", "감사본부장")  # 출근 시각을 스스로 정하는 사람들


def hours(s):
    """그 사람의 평소 [출근, 퇴근] 시각(분). 출근은 07:00 (오너 지시: 이용자가 출근길에 리포트를 본다). 얼마나 일찍 나오는지는 성격이 정한다."""
    k = [HOURS.get(x, (0, 0)) for x in [s.get("work_style"), s.get("weakness"), *s.get("personality", [])]]
    free = s["rank"] in FREE
    a = round(max(375, min(414, (404 if free else 398) + sum(x[0] for x in k) * .35)))
    return [a, 1170]  # 퇴근은 19:30 (오너 지시). 야근, 반차, 조기 퇴근은 그날그날 정한다 (attend.py)


def open_to(D, i, m):
    """지금 커피·식사 청을 받을 사람인가. 아니면 이유를 돌려준다."""
    s = D.S[i]
    if s["weakness"] == "월요일 아침에 말수가 없다" and D.wd == 0 and m < 12 * 60:
        return "월요일 아침이라 말수가 없어"
    if s["work_style"] == "헤드폰을 끼면 아무도 못 말린다" and 14 * 60 <= m < 16 * 60:
        return "헤드폰을 끼고 집중하고 있어"
    if s["work_style"] == "혼자 깊게 파고든 뒤 한 번에 공유한다" and m < 11 * 60 + 30:
        return "오전에는 혼자 파고드는 사람이라"
    return None


def shape(s, p, lines):
    """보고 대사를 그 사람의 일하는 방식대로 고친다. lines: [[화자, 말]...] (0: 주장, 1: 근거, 2: 상사 질문, 3: 조건, 4: 상사 말)"""
    w, g = s["work_style"], s["strength"]
    L = [list(x) for x in lines]
    if w == "반대 논리부터 세우고 시작한다":
        L = [["A", "제가 틀릴 조건부터 말씀드리겠습니다. " + p["flip"]], ["A", p["claim"]], ["A", p["why"]], ["B", L[4][1]]]
    elif w == "질문을 먼저 던지고 답은 나중에 한다":
        L = [["A", f"먼저 여쭙겠습니다. {p['subj']}, 어떻게 보고 계십니까?"], ["B", "본인 판단부터 듣겠습니다."]] + L
    elif w == "말보다 표로 설득한다":
        L[1][1] = "표로 정리해 왔습니다. " + L[1][1]
    elif w == "숫자를 세 번 검산한 뒤에야 보낸다":
        L[1][1] += " 세 번 검산한 값입니다."
    elif w == "모든 판단을 한 장으로 줄여야 직성이 풀린다" or g == "복잡한 것을 한 문장으로 줄인다":
        L[0][1] = L[0][1].split(". ")[0].rstrip(".") + "."
        L.insert(0, ["A", "한 장으로 줄였습니다."])
    elif w == "체크리스트를 만들고 하나씩 지운다":
        L.insert(0, ["A", "점검표 항목을 모두 지우고 왔습니다."])
    if g in ("출처를 끝까지 추적한다", "남들이 안 보는 각주를 읽는다"):
        L[-1:-1] = [["A", "수치는 원자료에서 직접 다시 확인했습니다." if g.startswith("출처") else "각주에 있던 단서 조항까지 읽고 반영했습니다."]]
    return L


READ = {"과묵함", "조용함", "분석적", "꼼꼼함", "신중함", "완벽주의", "냉철함", "원칙주의", "섬세함"}
HEAR = {"열정적", "사교적", "수다쟁이", "직설적", "카리스마", "대담함", "자유분방", "유머러스", "느긋함"}


def takes(s):
    """보고를 받는 방식. read: 먼저 읽고 묻는다, hear: 설명을 듣고 묻는다, along: 읽으면서 듣는다. 성격이 정한다."""
    n = sum(x in READ for x in s["personality"]) - sum(x in HEAR for x in s["personality"])
    return "read" if n > 0 else "hear" if n < 0 else "along"


def receive(boss, lines):
    """보고 대사 앞부분에 보고서를 건네고, 읽거나 듣는 순서를 넣는다."""
    how = takes(boss)
    if how == "read":
        return [["A", "보고서 가져왔습니다."], ["B", "이리 주세요. 먼저 읽고 묻겠습니다."]] + lines
    if how == "hear":
        return [["A", "보고서 여기 있습니다. 요점부터 말씀드리겠습니다."]] + lines
    k = next((i + 1 for i, x in enumerate(lines) if x[0] == "A"), 0)
    return lines[:k] + [["B", "네, 읽으면서 듣고 있습니다. 계속하세요."]] + lines[k:]


def feel(D, i, kind):
    """칭찬·반려 뒤의 기분: (기분 변화 배수, 스트레스 변화 배수)"""
    s = D.S[i]
    if kind == "praise":
        return (2.0, 1) if s["weakness"] == "칭찬에 약하다" else (1, 1)
    if s["strength"] == "압박 속에서 더 침착해진다":
        return .5, .3
    if s["strength"] == "틀렸을 때 가장 먼저 인정한다":
        return .5, .6
    return 1, 1


def daily(D):
    """그 사람다운 일. 사람마다 하루에 한 가지, 날마다 돌아가며."""
    S, A = D.S, D.A
    if D.wd >= 5:
        return
    n = 0
    for i, s in S.items():
        if s.get("branch") or "seat" not in s or s["rank"] in ("회장", "부회장"):
            continue
        r = rng("habit", i, D.day.isoformat())
        k = [s["work_style"], s["strength"], s["weakness"]][(D.day.toordinal() + sum(map(ord, i))) % 3]
        T, mate = s["title"], next((j for j in s["rel"]["collab"] + s["rel"]["mentees"] + [s["rel"]["mentor"]] if j in S and not S[j].get("branch")), None)
        free = lambda m, d=6, who=(i,): all(D.free(x, m, m + d) for x in who)
        if k == "새벽형. 개장 세 시간 전에 이미 자리에 있다":
            if free(s["hours"][0] + 8, 25):
                D.add(s["hours"][0] + 8, "work_start", i, None, "아무도 없을 때 어제 자료부터 다시 봅니다.", dur=25, tag="새벽 점검")
        elif k == "마감 직전 집중력이 폭발한다":
            m = 17 * 60 + 40 + r.randint(0, 20)
            if free(m, 30):
                D.add(m, "work_start", i, None, "지금부터가 제일 잘 됩니다. 남은 것 끝내고 갑니다.", dur=30, tag="막판 집중")
        elif k == "화이트보드 없이는 생각을 못 한다":
            m = 13 * 60 + 20 + r.randint(0, 60)
            if free(m, 12):
                D.add(m, "work_start", i, None, "화이트보드에 쟁점부터 그려 봅니다.", dur=12, tag="화이트보드")
        elif k == "체크리스트를 만들고 하나씩 지운다":
            m, q = 9 * 60 + 10 + r.randint(0, 30), 5 + r.randint(0, 3)
            if free(m, 8):
                D.add(m, "work_start", i, None, f"오늘 점검표 {q}항목 적었습니다. 하나씩 지웁니다.", dur=8, tag=f"점검표 0/{q}")
                if free(16 * 60 + 30, 4):
                    D.add(16 * 60 + 30 + r.randint(0, 20), "work_done", i, None, f"점검표 {q}항목 모두 지웠습니다.", dur=3, tag=f"점검표 {q}/{q}")
        elif k == "헤드폰을 끼면 아무도 못 말린다":
            if free(14 * 60 + 5, 40):
                D.add(14 * 60 + 5 + r.randint(0, 10), "work_start", i, None, "헤드폰 끼고 한 시간만 집중합니다.", dur=40, tag="헤드폰 집중")
        elif k == "옆자리와 계속 떠들면서 일한다" and mate:
            m = 10 * 60 + r.randint(0, 80)
            if free(m, 4, (i, mate)):
                D.add(m, "consult", i, mate, "이 숫자 좀 같이 봐 줄래요?", dur=4, dlg=[["A", "이 숫자 좀 같이 봐 줄래요? 말하면서 해야 생각이 정리돼서요."], ["B", "네, 읽어 보세요. 듣고 있을게요."], ["A", "말하다 보니 답이 나왔네요. 고마워요."]])
                D.soc.bump(D.st, i, mate, aff=.8)
        elif k == "혼자 깊게 파고든 뒤 한 번에 공유한다" and mate:
            p = next((x for x in D.products if x["by"] == i), None)
            if p:
                D.dm(13 * 60 + 30 + r.randint(0, 40), i, mate, [(i, f"오전 내내 본 것 한 번에 공유합니다. {p['claim']}"), (mate, "정리된 걸 받으니 좋네요. 근거도 같이 주세요."), (i, p["why"])])
        elif k == "누구와도 금방 친해진다":
            j = r.choice([x for x in S if x != i and not S[x].get("branch") and S[x]["dept"] != s["dept"]])
            m = 15 * 60 + r.randint(0, 50)
            if free(m, 4, (i, j)):
                D.add(m, "consult", i, j, "지나가다 인사드리러 왔어요.", dur=3, dlg=[["A", "지나가다 인사드리러 왔어요. 요즘 그 팀은 어때요?"], ["B", "덕분에 숨 좀 돌리네요. 다음에 커피 한잔해요."]])
                D.soc.bump(D.st, i, j, aff=2.5, why="먼저 건넨 인사", day=D.day)
        elif k == "커피 없이는 오전이 없다":
            m = s["hours"][0] + 6 + r.randint(0, 6)
            if free(m, 6):
                D.add(m, "work_start", i, None, "커피부터 내리고 시작하겠습니다.", dur=5, tag="커피 먼저")
                A[i]["mood"] = min(1, A[i]["mood"] + .02)
        elif k == "디저트를 못 지나친다":
            m = 15 * 60 + 20 + r.randint(0, 30)
            if free(m, 5):
                D.add(m, "work_start", i, None, "탕비실 간식 바구니만 보고 올게요.", dur=5, tag="간식")
                A[i]["mood"] = min(1, A[i]["mood"] + .03)
        elif k == "경쟁 상대의 성적표를 자꾸 확인한다" and s["rel"]["rival"] in S:
            m, v = 11 * 60 + r.randint(0, 40), s["rel"]["rival"]
            if free(m, 4):
                D.add(m, "work_start", i, None, f"{S[v]['title']} 성적표만 잠깐 보고요.", dur=4, tag="성적표 확인")
                D.soc.bump(D.st, i, v, riv=1.2, why="성적표 확인", day=D.day)
        elif k == "메모가 본인만 알아보는 암호다" and s["rel"]["mentees"]:
            m, j = 10 * 60 + 30 + r.randint(0, 60), s["rel"]["mentees"][0]
            if j in S and free(m, 4, (i, j)):
                D.add(m, "consult", j, i, "이 메모 무슨 뜻인지 여쭤봐도 될까요?", dur=3, dlg=[["A", "남겨 주신 메모가 잘 안 읽혀서요. 이 화살표는 무슨 뜻인가요?"], ["B", "아, 그건 '전년 대비'예요. 저만 알아보게 썼네요. 풀어서 다시 줄게요."]])
        elif k == "회의가 길어지면 낙서를 한다":
            mt = next((x for x in D.meetings if i in x["with"] and x["dur"] >= 30), None)
            if mt:
                D.say(int(mt["t"][11:13]) * 60 + int(mt["t"][14:16]) + 25, "회의", f"{mt['title']}가 길어지자 {josa(T, '은', '는')} 회의 자료 귀퉁이에 낙서를 하고 있었다.", [i])
        elif k == "월요일 아침에 말수가 없다" and D.wd == 0:
            D.say(9 * 60 + 5, "일정", f"{josa(T, '은', '는')} 월요일 아침이라 인사만 하고 말없이 자리에 앉았다.", [i])
        else:
            continue
        n += 1
    return n
