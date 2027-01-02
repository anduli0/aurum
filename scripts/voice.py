"""사람마다 다른 말투. 성격에서 격식(말끝), 말 꺼내는 버릇, 끝맺음을 정하고 말버릇은 회사 안에서 겹치지 않게 준다.
에이전트가 직접 쓴 말은 건드리지 않고, 대본에서 나온 말에만 입힌다. 같은 사람이 같은 말을 하면 늘 같은 모양이 된다(재현 가능)."""
import datetime as dt
import re

OPEN = {  # 성격 → 말 꺼내는 버릇
    "예민함": ["아, 잠깐만요.", "저만 걸리나요?"], "차분함": ["음,", "천천히 보면,"], "대담함": ["그냥 말할게요.", "질러 보면,"], "뚝심": ["저는 그대로예요.", "다시 말하지만,"],
    "수줍음": ["저기…", "별건 아닌데요…"], "고집 셈": ["아니요,", "제 생각은 달라요."], "모범생": ["확인해 봤는데요,", "정리하면,"], "냉철함": ["사실만 보면,", "감정은 빼고,"],
    "카리스마": ["자,", "들어 보세요."], "유머러스": ["농담 아니고,", "웃긴 게,"], "직설적": ["바로 말할게요.", "솔직히,"], "분석적": ["나눠 보면,", "이유가 두 가지예요."],
    "겸손함": ["제가 틀릴 수도 있는데,", "부족하지만,"], "허당미": ["아 맞다,", "어, 뭐였지."], "완벽주의": ["한 가지만 더요.", "끝까지 보면,"], "경쟁적": ["제가 먼저요.", "지기 싫어서요."],
    "신중함": ["조심스럽지만,", "단정하긴 이른데,"], "의리파": ["우리끼리니까,", "걱정 마요."], "열정적": ["이거 진짜예요!", "와,"], "승부욕 강함": ["이번엔 이겨요.", "승부 보죠."],
    "다정함": ["고생했어요.", "있잖아요,"], "츤데레": ["뭐, 딱히…", "신경 쓰는 건 아닌데,"], "사교적": ["오, 마침 잘 만났다.", "들었어요?"], "느긋함": ["급할 거 없죠.", "글쎄요…"],
    "꼼꼼함": ["숫자 다시 보면,", "메모해 뒀는데요,"], "수다쟁이": ["아니 글쎄,", "그러니까 있잖아요,"], "호기심 많음": ["궁금한데,", "왜 그럴까요?"], "눈치 빠름": ["표정 보니까,", "짐작은 했는데,"],
    "자유분방": ["그냥 떠오른 건데,", "틀을 깨 보면,"], "낙천적": ["잘될 거예요.", "오히려 좋아요."], "원칙주의": ["원칙대로면,", "기준부터 보죠."], "섬세함": ["미묘한데,", "느낌이 조금 달라요."],
    "끈질김": ["아직 안 끝났어요.", "한 번 더 파 보면,"], "엉뚱함": ["갑자기 생각났는데,", "상상해 보면,"], "쿨함": ["됐고,", "간단해요."], "과묵함": ["…", "짧게요."],
}
QUIRK = ["숫자로 말씀드리면요", "그래서 결론이 뭐예요?", "출처부터 볼게요", "반증 조건은요?", "리스크부터 봅시다", "한 줄로 줄이면요", "그림이 그려지네요", "단위 확인했어요?", "표로 보여 주세요", "반대로 생각해 보면요",
         "거기까지는 동의해요", "다시 한번 볼까요?", "그건 가설이죠", "지난번이랑 뭐가 달라요?", "일단 적어 둘게요", "기준일이 언제예요?", "그 말 좋네요", "제가 맡을게요", "근거 등급이요?", "커피 마시면서 하죠",
         "시간 얼마나 있어요?", "하나씩 가요", "그럴 수도 있죠", "느낌 말고 자료로요", "끝까지 읽어 봤어요?", "우선순위가 뭐죠?", "그건 내일 봐요", "표본이 몇 개예요?", "쉽게 말하면요", "역시 그렇죠?",
         "이건 저장해 둬야지", "질문 있어요", "말이 되네요", "오타 하나 봤어요", "저라면 뺄게요", "그 부분이 핵심이에요"]
FORMAL = {"차분함", "모범생", "냉철함", "원칙주의", "신중함", "과묵함", "완벽주의", "카리스마"}
BRIGHT = {"열정적", "사교적", "낙천적", "수다쟁이", "유머러스", "자유분방"}
SHY = {"수줍음", "겸손함", "예민함", "섬세함", "느긋함"}
END = [(r"했어요", "했습니다"), (r"됐어요", "됐습니다"), (r"있어요", "있습니다"), (r"없어요", "없습니다"), (r"이에요", "입니다"), (r"할게요", "하겠습니다"), (r"같아요", "같습니다"), (r"좋아요", "좋습니다"), (r"볼게요", "보겠습니다"),
       (r"알겠어요", "알겠습니다"), (r"맞아요", "맞습니다"), (r"네요", "는군요")]
SAME = {  # 여러 사람이 똑같이 하던 말 → 사람마다 고르는 다른 말
    "결론부터 보고드리겠습니다.": ["결론 먼저 말씀드리겠습니다.", "한 문장으로 시작하겠습니다.", "먼저 답부터 드리겠습니다.", "바뀐 것부터 보고드리겠습니다.", "핵심 하나만 먼저 말씀드리겠습니다.", "오늘은 짧습니다. 결론은 이렇습니다."],
    "통과!": ["됐습니다. 올리세요.", "좋습니다. 통과요.", "이대로 갑시다.", "흠잡을 데가 없네요.", "승인합니다."], "통과! 수고했어요.": ["수고했어요. 올립시다.", "이번 건은 깔끔하네요. 통과요.", "고칠 데가 없네요. 수고 많았어요."],
    "재무 항목 점검 끝났습니다.": ["재무 쪽은 다 봤습니다.", "재무제표 항목 확인을 마쳤습니다.", "숫자 점검 끝냈습니다. 재무는 이상 없습니다."], "이상한 숫자는 없었고요?": ["튀는 숫자는 없었어요?", "눈에 걸리는 항목은요?", "작년이랑 안 맞는 건 없었나요?"],
    "두 곳은 각주까지 확인했습니다.": ["두 군데는 각주까지 읽었습니다.", "의심 가는 두 곳은 원문을 봤습니다.", "두 항목은 원자료와 맞춰 봤습니다."],
    "담당 지표 점검 시작합니다.": ["맡은 지표부터 보겠습니다.", "지표 확인 들어갑니다.", "제 담당 지표를 열었습니다."], "지표 원자료 내려받습니다.": ["원자료 받는 중입니다.", "지표 원문부터 내려받겠습니다.", "자료부터 받아 두겠습니다."],
    "고쳐서 다시 오세요. 기다리겠습니다.": ["여기만 고쳐서 다시 봅시다.", "아직이에요. 한 번만 더 다듬어 주세요.", "근거를 채워서 다시 가져오세요."], "수정본입니다. 지적하신 곳부터 보여 드리겠습니다.": ["고쳐 왔습니다. 바뀐 문장에 표시해 뒀습니다.", "말씀하신 부분부터 다시 썼습니다.", "수정했습니다. 어디가 바뀌었는지 먼저 보시죠."],
    "이거 다른 데서도 다 하는 얘기 아닌가요?": ["우리만 할 수 있는 얘기가 뭐예요?", "이미 다 아는 내용 같은데요.", "남들과 다른 점이 어디죠?"], "네, 그래서 저희만 본 자료를 따로 표시했습니다.": ["그래서 직접 계산한 표를 넣었습니다.", "다른 점은 두 번째 문단에 적었습니다."],
    "현지 언론 동향 정리했습니다.": ["현지 신문 기사 묶어 뒀습니다.", "여기 언론 분위기를 한 장으로 줄였습니다."], "현지 시장 마감 요약 올렸습니다.": ["현지 마감 정리 올려 뒀습니다.", "오늘 장 마감 요약 공유했습니다."],
    "이제 들어가 봐야지.": ["슬슬 일어나야겠다.", "오늘은 여기까지.", "나머지는 내일의 내가."], "이 부분 초안 맡겨도 될까요?": ["이 문단 초안을 부탁해도 돼요?", "여기 초안은 먼저 써 볼래요?"], "맡겨 주세요. 점심 전까지 할게요!": ["제가 해 볼게요. 점심 전에 드릴게요.", "네, 한 시간이면 돼요."],
    "과거 같은 경우가 있었는지 봐 줘요.": ["예전에 비슷한 때가 있었는지 찾아 줘요.", "과거 사례를 좀 뽑아 줄래요?"],
}
_h = lambda s: sum(ord(ch) * (k * 31 + 7) for k, ch in enumerate(s))


def assign(staff):
    """사람마다 말투를 정한다. 말버릇은 (말 꺼내는 버릇, 입버릇) 짝이 겹치지 않는다."""
    seen = set()
    for s in staff:
        P, h = s["personality"], _h(s.get("pid", s["id"]))
        own = [x for p in P for x in OPEN.get(p, [])] or ["음,"]
        reg = "격식" if len(FORMAL & set(P)) >= 2 or (FORMAL & set(P) and not (BRIGHT | SHY) & set(P)) else "밝게" if BRIGHT & set(P) else "조심" if SHY & set(P) else "담백"
        opens = [own[h % len(own)], own[(h // 7 + 1) % len(own)]]
        s["voice"] = {"reg": reg, "open": list(dict.fromkeys(opens))}
        if s.get("speech"):
            continue
        n = h
        while (opens[0], QUIRK[n % len(QUIRK)]) in seen:
            n += 1
            if n - h > len(QUIRK):  # 이 버릇의 짝이 다 찼으면 다른 버릇으로
                opens[0], h, n = OPEN[sorted(OPEN)[n % len(OPEN)]][n % 2], n, n
        seen.add((opens[0], QUIRK[n % len(QUIRK)]))
        s["voice"]["open"] = list(dict.fromkeys(opens))
        s["quirk"] = f'"{opens[0].rstrip(",")}", "{QUIRK[n % len(QUIRK)]}"'


def say(s, x, seed=""):
    """대본의 말 x 를 이 사람의 말투로. 수치와 뜻은 바꾸지 않는다."""
    v = s.get("voice")
    if not v or not x or s.get("speech"):
        return x
    h = _h(s.get("pid", s["id"]) + x + seed)
    if x in SAME:
        x = ([x] + SAME[x])[h % (len(SAME[x]) + 1)]
    if v["reg"] == "격식":
        for a, b in END:
            y = re.sub(a + r"([.!]?)$", b + r"\1", x)
            if y != x:
                x = y if a != "네요" or not re.search(r"(좋|있|없|겠|았|었|했|됐)네요[.!]?$", x) else x
                break
    elif v["reg"] == "밝게" and h % 3 == 0:
        x = re.sub(r"요\.$", "요!", x)
    elif v["reg"] == "조심" and h % 3 == 0:
        x = re.sub(r"요\.$", "요…", x)
    return x  # 말문 여는 버릇은 뜻을 모르면 어색해져서 자동으로 붙이지 않는다. 에이전트가 문맥에 맞을 때만 쓴다


def ease(s, day):
    """일이 몸에 밴 정도 0~1. 다닌 날과 평판(해낸 일)으로 자라고, 빠르기는 성격이 정한다. 수줍은 사람은 끝까지 조금 남는다."""
    try:
        days = max(0, (dt.date.fromisoformat(str(day)[:10]) - dt.date.fromisoformat(s["joined"])).days)
    except (KeyError, TypeError, ValueError):
        return 0.0
    P = set(s.get("personality") or [])
    half = 60 * 1.5 ** len(P & (SHY | {"조용함", "과묵함", "신중함"})) * .7 ** len(P & {"꼼꼼함", "똑부러짐", "카리스마", "대담함", "끈질김", "열정적", "사교적"})
    deeds = 1 + max(0, (s.get("power_parts") or {}).get("평판", 45) - 45) / 30
    return min(.7 if "수줍음" in P else 1, 1 - .5 ** (days * deeds / half))


_HEDGE = re.compile(r"(^|[.!?] )(?:혹시(?:\.\.\.|…)|저기…|음…) ?")


def poise(s, x, day):
    """머뭇거리는 말머리는 일이 익을수록 드물어진다. 그 말뿐이면 그대로 둔다."""
    return (_HEDGE.sub(r"\1", x) or x) if _HEDGE.search(x) and _h(s["id"] + x) % 100 < ease(s, day) * 100 else x


def dress(events, msgs, S, keep, seed):
    """그날 새로 만든 이벤트와 메신저에 말투를 입힌다. keep: 에이전트가 직접 쓴 말 (그대로 둔다)."""
    out = []
    for e in events:
        e = dict(e)
        W = e.get("with_") or e.get("with") or []
        crew = [e["actor"], *W] if e["type"] in ("coffee", "lunch", "dinner") else None

        def who(k):
            k = str(k)
            if crew:
                return crew[int(k)] if k.isdigit() and int(k) < len(crew) else None
            return e["actor"] if k == "A" else e.get("target") if k == "B" else W[int(k)] if k.isdigit() and int(k) < len(W) else None
        first = (e.get("dlg") or [[None, None]])[0][1]
        if e.get("dlg"):
            e["dlg"] = [[k, poise(S[who(k)], say(S[who(k)], x, seed), seed) if who(k) in S and x not in keep else x] for k, x in e["dlg"]]
        if e.get("text"):
            if e["text"] == first:
                e["text"] = e["dlg"][0][1]
            elif e.get("demo") and e["actor"] in S and e["text"] not in keep and e["type"] in ("report", "approve", "reject", "work_start", "work_done", "leave", "praise", "scold", "consult"):
                e["text"] = say(S[e["actor"]], e["text"], seed)
        out.append(e)
    ms = [{**m, "text": poise(S[m["from"]], say(S[m["from"]], m["text"], seed), seed)} if m.get("kind") != "memo" and m["from"] in S and m["text"] not in keep else m for m in msgs]
    return out, ms


if __name__ == "__main__":
    a = {"id": "a", "personality": ["차분함", "모범생"], "quirk": ""}
    b = {"id": "b", "personality": ["열정적", "사교적"], "quirk": ""}
    assign([a, b])
    assert a["quirk"] != b["quirk"] and a["voice"]["reg"] == "격식" and b["voice"]["reg"] == "밝게"
    assert say(a, "자료 확인했어요.").endswith("했습니다.") and "2.5%" in say(b, "엔비디아가 -2.5% 움직였어요.")
    many = [{"id": f"x{i}", "personality": ["차분함"], "quirk": ""} for i in range(400)]
    assign(many)
    assert len({m["quirk"] for m in many}) == 400
    print("ok")


# ---------- 말끝 맞추기 ----------
# 이 회사 사람들은 서로 존댓말을 쓴다. 한 사람이 한 대화에서 '-습니다'와 '-다'를 섞지 않게, 글말로 끝난 문장을 존댓말로 바꾼다.
_END = re.compile(r"([가-힣])다(?=[.!?…]+(?:\s|$)|$)")  # 문장 끝의 '-다'만 (문장 가운데의 '날마다', '보다' 같은 말은 건드리지 않는다)


def _polite(m):
    ch = m.group(1)
    code = ord(ch) - 0xAC00
    jong = code % 28
    if ch in "니시":  # 이미 '-니다', '-ㅂ시다'
        return m.group(0)
    if ch == "는":  # 먹는다 → 먹습니다
        return "습니다" if m.start(1) and m.string[m.start(1) - 1].strip() else "늡니다"  # 는다 혼자면 '늘다'
    if jong == 0:  # 하다 → 합니다, 크다 → 큽니다. 그 밖에 받침 없는 말 뒤의 '-다'는 '-이다'가 줄어든 것이라 '-입니다'로 (22일자다 → 22일자입니다)
        return chr(ord(ch) + 17) + "니다" if ch in "이하되크오가주보쓰서사지치키리히르프쁘내려져여워와봐해돼줘" else ch + "입니다"
    if jong in (4, 8):  # 한다 → 합니다, 길다 → 깁니다
        return chr(ord(ch) - jong + 17) + "니다"
    return ch + "습니다"  # 했다 → 했습니다, 적다 → 적습니다


# 권하는 말 '-자' → '-ㅂ시다'. '투자', '담당자'처럼 '자'로 끝난 이름씨는 건드리지 않는다
_STOP = r"(?=[.!?…]+(?:\s|$)|$)"
_LETS = re.compile(r"(\S*?)(하|리|루|추|기|키|꾸|치|우|내|보|두|쓰|가|놓|넣|찾|읽|받|묶|잡|적|맡|남|나누|세우|빼|떼|재|꺼내|싣|말|르|달)자" + _STOP)
_NOUN = re.compile(r"(투|관리|대리|처리|심리|수리|배우|소지|유지|참가|평가|전문가|작가|사용|담보|후보|정보|기|흑|적|숫|이|주|독|환|소비|연기|경기|전기|선두|피해|가해|이해관계|남|초보|안내|중재|제보|홍보|통보|배달)자$")
_LAST = r"(?=[.!?…]*$|[.!?]+\s)"  # 말을 흐리며 이어 가는 '…' 뒤에 말이 더 있으면 끝이 아니다
_TAIL = [(re.compile(r"((?:는|은|인|던|텐|닌|한|된|른|쁜|큰|긴)데|거든|잖아|지만)" + _LAST), r"\1요"), (re.compile(r"더라" + _LAST), "더라고요"), (re.compile(r"(?<!뭐)(겠|았|었|였|했|됐|랬|렇|하|맞)지" + _LAST), r"\1죠"), (re.compile(r"야지" + _LAST), "야죠"), (re.compile(r"(?<!누)(?<!친)구나" + _LAST), "군요")]
_ME = re.compile(r"(^|[.!?,] )(나는|난|나도|내가|나한테)(?= )")


def _lets(m):
    a, v = m.group(1), m.group(2)
    if _NOUN.search(a + v + "자") and not (v in "적가보" and re.search(r"(?:[을를게도만이로에]|줄|눠) $", m.string[:m.start()])):
        return m.group(0)
    if v in "말싣":  # 말자 → 맙시다, 싣자 → 실읍시다
        return a + {"말": "맙시다", "싣": "실읍시다"}[v]
    jong = (ord(v[-1]) - 0xAC00) % 28
    return a + (v + "읍시다" if jong else v[:-1] + chr(ord(v[-1]) + 17) + "시다")


def polite(text, talk=False):
    """글말('-다')과 권하는 반말('-자')로 끝난 문장을 존댓말로. 이미 존댓말이거나 명사로 끝난 말은 그대로 둔다. talk: 사람에게 하는 말이면 흐리는 말끝('-는데')에도 '요'를 붙인다."""
    if not isinstance(text, str):
        return text
    text = _LETS.sub(_lets, _END.sub(_polite, text))
    if talk:
        ask = re.search(r"(어디|뭐|뭘|누구|누가|언제|왜|몇|어떻게)[^.!?…]*더라[.!?…]*$", text)  # 혼잣말로 되묻는 말은 그대로 둔다
        for a, b in _TAIL:
            if not (ask and "더라" in b):
                text = a.sub(b, text)
        text = _ME.sub(lambda m: m.group(1) + {"나는": "저는", "난": "전", "나도": "저도", "내가": "제가", "나한테": "저한테"}[m.group(2)], text)
    return text


def level(events, msgs):
    """대화와 메신저의 말끝을 한 가지(존댓말)로 맞춘다. 고친 문장을 인용하는 쪽지(교체·추가)는 원문을 건드리지 않는다."""
    for e in events:
        if e.get("dlg"):
            e["dlg"] = [[w, polite(x, True)] for w, x in e["dlg"]] if e["type"] != "rest" else e["dlg"]  # 혼자 쉬며 하는 말은 그대로
    for m in msgs:
        if not (m.get("kind") == "memo" and re.search(r"교체: |추가: |요지는 이렇습니다", m["text"])):
            m["text"] = polite(m["text"], True)
    return events, msgs
