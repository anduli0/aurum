"""사내 시뮬레이션의 말. 커피챗, 식사, 회의, 메신저, 익명 게시판 글을 상태에 맞춰 고른다.

말풍선은 40자 이내(voice-style.md C-1). 사람은 직책으로 부른다. 소식(시장 수치)은 실제 수집 자료에서 온 것만 말한다.
"""
import re

import threads

def josa(w, a, b):
    """받침이 있으면 a, 없으면 b. '으로/로'는 ㄹ받침도 '로'."""
    c = w.rstrip("')\"")[-1:] or "가"
    if "가" <= c <= "힣":
        jong = (ord(c) - 0xAC00) % 28
        return w + (b if a == "으로" and jong == 8 else a if jong else b)
    return w + (a if c in "0136780LMNRlmnr" else b)


TONE = {"낙관": "회의는 조금 낙관 쪽으로 기울었다.", "신중": "회의는 신중론으로 기울었다.", "중립": "회의는 기존 판단을 유지하기로 했다."}


def vary(r, lines):
    """{가|나}는 하나를 고르고 {x=가|나}로 고른 말은 {x}, {x:을/를}로 다시 쓴다. 같은 이야기도 그때마다 조금씩 다르게 나온다."""
    mem = {}

    def one(m):
        b = m[1]
        if "|" in b:
            k, _, o = b.rpartition("=")
            mem[k] = r.choice(o.split("|"))
            return mem[k]
        k, _, p = b.partition(":")
        return josa(mem[k], *p.split("/")) if p else mem[k]
    tidy = lambda x: re.sub(r"([?!])\.", r"\1", x if x[-1] in ".?!…" else x + ".")  # 고른 말의 끝에 맞춰 마침표를 떼거나 붙인다
    return [(k, tidy(re.sub(r"\{([^{}]*)\}", one, x))) for k, x in lines]


def personal(r, S, A, g, used=None, m=None, wd=None, ctx=None):
    """때에 맞는 이야기를 고른다: 그 시각·요일에 할 수 없는 말이 든 대화는 바꿔 말하거나 다른 대화를 고른다 (timely.py)."""
    import timely
    res = None
    for _ in range(10):
        res = _personal(r, S, A, g, used, m, wd, ctx)
        if m is None:
            return res
        lines = [(k, timely.adapt(x, m, wd)) for k, x in res["lines"]]
        if all(x for _, x in lines):
            return {**res, "lines": lines}
    return {**res, "lines": [(k, x) for k, x in res["lines"] if timely.fits(x, m, wd)] or res["lines"]}


def _personal(r, S, A, g, used=None, m=None, wd=None, ctx=None):
    """사적인 이야기 한 편. 한 사람이 꺼내면 상대가 그 말을 받아 이어 간다 (threads.py).
    돌려주는 것: 말 목록 [(화자 번호, 말)], 주제, 위로받은 사람. used 는 오늘 이미 나온 대화라 다시 쓰지 않는다."""
    used = used if used is not None else set()
    a, b = g[0], g[1]
    flip = lambda th: [(1 - k if k < 2 else k, x) for k, x in th]
    told = lambda i: A[i].setdefault("told", [])  # 이 사람이 최근에 나눈 이야기. 같은 사람이 며칠 사이에 같은 말을 또 하지 않는다
    key = lambda t: str(t[1][0][1] if isinstance(t, tuple) else t[0][1])[:14]

    def out(th, topic, vent=None):
        for i in (a, b):
            A[i]["told"] = (told(i) + [key(th)])[-16:]
        return {"lines": [(k, x) for k, x in vary(r, th) if k < len(g)], "topic": topic, "vent": vent}

    def fresh(ths):
        mine = {*told(a), *told(b)}
        new = [t for t in ths if key(t) not in mine]
        t = r.choice([t for t in new if str(t) not in used] or new or ths)
        used.add(str(t))
        return t
    stressed = max((a, b), key=lambda i: A[i]["stress"])
    if A[stressed]["stress"] > .55 and r.random() < .6:
        th = fresh(threads.VENT)
        return out(th if stressed == b else flip(th), "고민 상담", stressed)
    if S[b]["rel"]["mentor"] == a or S[a]["rel"]["mentor"] == b:
        if r.random() < .3:
            th = fresh(threads.MENTOR)
            return out(th if S[a]["rel"]["mentor"] == b else flip(th), "일 배우기")
    if S[b].get("new") and not S[a].get("new") and r.random() < .2:
        return out(fresh(threads.NEWBIE), "신입 적응")
    if ctx and b in ctx.get("off", ()) and r.random() < .7:
        t = threads.back(r)
        return out(t[1], t[0])
    now = [t for t in threads.timely_threads(ctx or {}, m, wd) if str(t) not in used or r.random() < .06] if m is not None else []  # 오늘이라서 하는 이야기: 날씨, 식단, 요일, 계절
    now = [t for t in now if key(t) not in {*told(a), *told(b)}]
    if now and r.random() < .4:
        t = fresh(now)
        return out(t[1], t[0])
    alt = lambda L: [(k % 2, x) for k, x in enumerate(L)]
    hob = [(h, alt(L)) for h in S[b]["hobby"] for L in (threads.HOBBY.get(h), threads.MORE_HOBBY.get(h)) if L]
    hob = [t for t in hob if str(t) not in used and key(t) not in {*told(a), *told(b)}]
    if hob and r.random() < .4:
        t = fresh(hob)
        return out(t[1], t[0])
    pool = [t for t in threads.THREADS if t[0] != "다른 팀 사정" or S[a]["dept"] != S[b]["dept"]]
    t = fresh(pool)
    return out(t[1], t[0])


def tone(A, tr, i, line):
    """말투: 기분이 처지거나 신난 것이 말에 드러나는 정도는 성격마다 다르다."""
    show = (tr[i]["N"] + tr[i]["E"]) / 2 + .15 - tr[i]["C"] * .3
    if show < .4:
        return line
    if A[i]["stress"] > .58 or A[i]["mood"] < .38:
        return ("하아… " + line)[:40]
    if A[i]["mood"] > .78:
        return (line.rstrip(".") + "!")[:40] if not line.endswith(("?", "!")) else line
    return line


def info_lines(r, it):
    """소식을 주고받는 대화. 수치는 실제 수집 자료의 것."""
    return [(k, x[:48]) for k, x in vary(r, threads.info(r, it["short"], it["sent"] > 0))]


BOSS = 70  # 이 파워부터는 임원: 말에 격이 있어야 한다


def accept(r, S, x, a):
    """x가 a의 식사·커피 청에 답한다. 말투는 두 사람의 위아래를 따른다."""
    px, pa = S[x].get("power_base", S[x]["power"]), S[a].get("power_base", S[a]["power"])
    if px >= BOSS:
        return r.choice(["좋습니다. 나도 함께하지요.", "시간 됩니다. 같이 합시다.", "좋지요. 그때 봅시다."])
    if px - pa >= 12:
        return r.choice(["좋아요. 같이 갑시다.", "나도 가죠. 자리 부탁해요.", "그럽시다. 시간 맞춰 갈게요."])
    if pa - px >= 12:
        return r.choice(["네, 함께하겠습니다.", "감사합니다. 시간 맞춰 가겠습니다.", "네, 먼저 가서 기다리겠습니다."])
    return r.choice(["저요!", "갈게요.", "저도 껴 주세요.", "좋아요!", "콜이요."])


def invite(r, kind, S, a, b, group=None):
    up = lambda x: S[x].get("power_base", S[x]["power"]) - S[a].get("power_base", S[a]["power"]) >= 12  # 윗사람에게 청할 때
    if group:
        top = S[a].get("power_base", S[a]["power"]) >= BOSS
        return [(a, f"오늘 {kind} 같이 합시다. 13층에서 봅시다." if top else f"오늘 {kind} 함께하실 분 계신가요? 13층에서 뵙겠습니다." if any(up(x) for x in group[1:]) else f"오늘 {kind} 같이 하실 분! 13층에서 봬요.")] +             [(x, accept(r, S, x, a)) for x in group[1:]] + [(a, f"{len(group)}명이군요. 자리는 잡아 두라고 하겠습니다." if top else f"{len(group)}명이네요. 제가 자리 잡아 두겠습니다.")]
    if kind == "저녁":
        ask = "오늘 저녁 시간 괜찮으십니까? 드릴 말씀도 있습니다." if up(b) else r.choice(["오늘 저녁 시간 돼요? 한잔 살게요.", "퇴근하고 저녁 어때요? 할 얘기도 있고요."])
        return [(a, ask), (b, accept(r, S, b, a) if abs(S[a].get("power_base", S[a]["power"]) - S[b].get("power_base", S[b]["power"])) >= 12 or S[b].get("power_base", S[b]["power"]) >= BOSS else r.choice(["좋아요. 일곱 시쯤?", "오늘 딱 그게 필요했어요."]))]
    ask = f"오늘 {kind} 함께하실 시간 있으십니까?" if up(b) else r.choice([f"오늘 {kind} 같이 해요?", "13층 식당 같이 가요?", "점심 약속 있어요?"])
    return [(a, ask), (b, accept(r, S, b, a) if abs(S[a].get("power_base", S[a]["power"]) - S[b].get("power_base", S[b]["power"])) >= 12 or S[b].get("power_base", S[b]["power"]) >= BOSS else r.choice(["좋아요! 11시 반?", "콜이요.", "네, 거기서 봬요."]))]


def meeting_lines(r, title, S, chair, att, order, hold, shared, tone):
    """회의 대본: 개회 → 발언 순서대로 의견 → 소식 공유 → 반론 → 결론. 화자 A는 주재자, 숫자는 참석자 순번."""
    code = lambda i: "A" if i == chair else str(att.index(i))
    L = [["A", r.choice([f"{title} 시작합시다. 결론부터 짧게.", "시작하죠. 각자 한 문장씩.", "안건 하나씩 갑시다."])]]
    for i in [x for x in order if x != chair][:3]:
        L.append([code(i), r.choice(["저희 쪽은 방향 유지입니다.", "근거 하나 바뀌었습니다.", "표로 붙였습니다. 2쪽입니다.", "신뢰도는 한 단계 낮췄습니다."])])
    for it in shared[:2]:
        L.append(["A", f"공유할 소식, {it['short']}."[:40]])
    for i in hold[:2]:
        L.append([code(i), r.choice(["저는 다르게 봅니다. 근거 있습니다.", "그 결론엔 동의하기 어렵습니다.", "반대 의견 기록해 주세요."])])
        L.append(["A", "좋아요. 소수 의견으로 남깁시다."])
    L.append(["A", {"낙관": "정리합니다. 조금 낙관 쪽으로 갑니다.", "신중": "정리합니다. 신중하게 갑니다.", "중립": "정리합니다. 판단은 유지합니다."}[tone]])
    return L


def minutes(title, S, chair, order, hold, shared, tone):
    """회의록: 쟁점 → 주장과 근거 → 반론 → 결론 (voice-style.md C-3)."""
    t = lambda i: S[i]["title"]
    out = [f"쟁점: {title}의 정례 안건과 오늘 들어온 소식의 반영 여부."]
    if shared:
        out.append("공유된 소식: " + "; ".join(it["short"] for it in shared[:3]) + " (수집 자료).")
    out.append(f"발언 순서: {', '.join(t(i) for i in order[:5])} (파워 순).")
    if hold:
        out.append(f"반론: {josa(', '.join(t(i) for i in hold), '이', '가')} 다수 의견과 다른 판단을 유지했고, 소수 의견으로 기록했다.")
    out.append(f"결론: {TONE[tone]} 이 결론은 사내 토론의 기록이며 예측 원장 수치를 바꾸지 않는다.")
    return out


def branch_lines(r, S, head, city):
    return [["A", f"{city} 아침 회의 시작합니다."], ["0", "현지 언론 동향 정리했습니다."], ["1", "현지 시장 마감 요약 올렸습니다."],
            ["A", r.choice(["좋아요. 본사엔 열 시에 올립니다.", "본사 해외협력실에 바로 공유합시다."])]]


def short_report(r, ok):
    if ok:
        return [["A", "결론부터 보고드리겠습니다."], ["B", r.choice(["근거는요?", "출처 확인했어요?"])], ["A", "표와 출처 붙였습니다."], ["B", "좋습니다. 통과."]]
    return [["A", "결론부터 보고드리겠습니다."], ["B", r.choice(["그 가정이 틀리면요?", "반대 근거는요?"])], ["A", "그건 아직…"], ["B", "보완해서 다시 오세요."]]


def after_meeting(r, rec, S, a, b):
    t = rec["title"]
    lines = [(a, f"방금 {t} 끝났어요."[:40])]
    if rec["held"]:
        lines.append((b, "분위기 어땠어요?"))
        lines.append((a, f"{josa(S[rec['held'][0]]['title'], '이', '가')} 끝까지 버텼어요."[:40]))
    else:
        lines.append((b, "결론은요?"))
        lines.append((a, {"낙관": "조금 낙관 쪽으로 갔어요.", "신중": "신중하게 가기로 했어요.", "중립": "판단은 그대로 가요."}[rec["tone"]]))
    if rec["shared"]:
        lines.append((a, f"참, {rec['shared'][0]}래요."[:40]))
        lines.append((b, "오, 몰랐어요. 고마워요."))
    return lines


def console(r, S, a, b):
    return [(a, r.choice(["오늘 보고 힘들었죠? 커피 한 잔 해요.", "반려 얘기 들었어요. 괜찮아요?", "내일은 잘될 거예요. 질문 같이 뽑아요."])),
            (b, r.choice(["고마워요. 좀 나아졌어요.", "말만 들어도 힘이 나네요.", "내일 아침에 같이 봐 줄래요?"]))]


def board_post(r, cat, S, i, mates, meetings, outcome):
    """익명 게시판 글. 글쓴이를 짐작할 수 있는 이름은 쓰지 않는다. 칭찬은 직책으로 상대를 밝힌다."""
    long_m = [m for m in meetings if m["dur"] >= 35]
    if cat == "불만":
        opts = []
        if long_m:
            m = r.choice(long_m)
            opts.append((f"{m['title']}, 꼭 {m['dur']}분이어야 하나요", "결론 먼저 말하자는 회사에서 회의가 제일 길어요. 안건을 미리 돌리고 20분 안에 끝내면 좋겠습니다."))
        if outcome.get(i, [0, 0])[1] >= 2:
            opts.append(("반려 사유를 한 번에 알려 주시면 좋겠어요", "같은 보고서가 질문 하나씩 세 번 돌아오니 고치는 시간보다 기다리는 시간이 더 깁니다. 체크리스트로 한 번에 받고 싶습니다."))
        opts.append(("휴게실 가는 것도 눈치가 보여요", "쉬라고 만든 휴게실인데 10분만 자리를 비워도 시선이 느껴집니다. 쉬는 시간을 공식적으로 정해 주시면 마음 편히 쓰겠습니다."))
        opts += [("야간조 다음 날 오전 회의는 빼 주세요", "밤새 장을 보고 아침 회의에 들어가면 머리가 안 돌아갑니다. 일정표에 야간조를 반영해 주세요."),
                 ("탕비실 원두가 오후면 떨어집니다", "15시쯤이면 원두가 없습니다. 오후 보충을 한 번 더 부탁드립니다.")]
        t, b = r.choice(opts)
        return {"title": t, "body": b}
    if cat == "고충":  # 업무 과다와 힘든 마음을 털어놓는다. 숫자는 글쓴이의 실제 하루에서 온다
        ok, no = outcome.get(i, [0, 0])
        opts = [("오늘 보고만 %d번 들어갔어요" % (ok + no), "보고 준비하다 하루가 갑니다. 분석할 시간이 남지 않아요. 보고 횟수를 줄일 방법이 없을까요.")] if ok + no >= 2 else []
        if no:
            opts.append(("돌려받은 보고서를 보면 숨이 막혀요", "고치라는 말은 맞는데, %d번째 돌려받으니 제가 이 일에 맞는 사람인지 모르겠습니다. 그냥 어디엔가 말하고 싶었어요." % no))
        opts += [("퇴근해도 숫자가 머리에서 안 떠나요", "집에 와서도 구간이 틀렸을까 봐 휴대폰을 봅니다. 다들 이런가요."), ("요즘 일이 손에 안 잡힙니다", "할 일은 쌓이는데 속도가 안 납니다. 잠깐 쉬어 가도 되는 건지 모르겠어요.")]
        t, b = r.choice(opts)
        return {"title": t, "body": b}
    if cat == "지원 요청":
        return r.choice([{"title": "우리 팀에 손이 하나만 더 있으면", "body": "맡은 자료는 그대로인데 확인할 것이 계속 늡니다. 어시스턴트 한 명만 더 지원해 주시면 좋겠습니다."},
                         {"title": "자료 받는 창구를 하나로 모아 주세요", "body": "같은 숫자를 세 군데서 따로 받습니다. 한 곳에서 받게 해 주시면 하루 한 시간은 줄어듭니다."},
                         {"title": "마감이 겹치는 날은 조정해 주세요", "body": "아침 보고와 심층 점검이 같은 날 겹치면 둘 다 얕아집니다. 일정표를 나눠 주시면 좋겠어요."}])
    if cat == "칭찬":
        if not mates:
            return None
        j = mates[0]
        return {"title": f"{S[j]['title']}님께 고맙다는 말 전하고 싶어요",
                "body": r.choice(["오늘 막혔을 때 자료를 같이 찾아 주셨습니다. 덕분에 재보고에서 통과했어요.",
                                  "말없이 커피 한 잔 건네주셨는데 그게 큰 힘이 됐습니다.", "회의에서 제 의견을 끝까지 들어 주셔서 감사했습니다."]), "target": j}
    if cat == "제안":
        return r.choice([{"title": "연구소랑 본부 점심 섞어 앉기 어때요", "body": "같은 회사인데 별관 분들 얼굴을 잘 모릅니다. 한 달에 한 번 식탁을 섞으면 좋겠어요."},
                         {"title": "사내 교육 녹화본 올려 주세요", "body": "야간조라 수요일 교육을 못 들어요. 인트라넷에 녹화본이 있으면 좋겠습니다."},
                         {"title": "해외 지사 분들과 화상 커피챗 해요", "body": "지사 분들과 업무 말고도 이야기해 보고 싶어요. 시차 맞는 시간에 15분이면 충분합니다."}])
    if cat == "질문":
        return r.choice([{"title": "포상 기준이 궁금합니다", "body": "금은동상은 결재 통과만 보나요, 정보 공유도 보나요? 기준을 공지해 주시면 좋겠어요."},
                         {"title": "구내식당 저녁 예약은 어디서 하나요", "body": "다이닝룸 예약 방법을 못 찾겠어요."}])
    return r.choice([{"title": "13층 노을 보셨어요", "body": "스카이 라운지에서 본 노을이 오늘 제일 좋은 일이었습니다."},
                     {"title": "엘리베이터에서 회장님 뵀어요", "body": "근거가 뭐냐고 물으셨는데 인사였던 것 같아요."}])


RE = {"불만": ["맞아요. 말 꺼내기가 어려웠는데 써 주셔서 고마워요.", "지난달엔 더했어요.", "글쓴이입니다. 저만 그런 게 아니었네요."],
      "칭찬": ["글쓴이입니다. 본인은 이 글 보고 모른 척하시더라고요.", "저도 누군지 알 것 같아요."], "고충": ["글쓴이입니다. 읽다가 조금 울컥했어요. 고맙습니다.", "저도 같은 말 드리고 싶었어요.", "글쓴이입니다. 오늘은 진짜 일찍 가 보려고요."],
      "지원 요청": ["저희 팀장님도 이 글 보셨대요.", "글쓴이입니다. 이렇게 많이 공감해 주실 줄 몰랐어요."]}


def reply(r, cat):
    """댓글에 달리는 답글. 글쓴이 본인이 달기도 하고 다른 사람이 거들기도 한다."""
    return r.choice(RE.get(cat, ["그러게요.", "저도 그 생각 했어요.", "글쓴이입니다. 의견 고맙습니다."]))


def board_comment(r, cat):
    return r.choice({"불만": ["완전 공감합니다.", "저희 층도 같아요.", "HR에서 봐 주셨으면 해요."],
                     "칭찬": ["훈훈하네요.", "저도 그분께 도움받았어요.", "이런 글 좋아요."],
                     "고충": ["저도 그래요. 혼자가 아니에요.", "오늘은 일찍 들어가세요.", "글 쓰신 것만으로도 잘하신 거예요.", "점심 같이 해요. 누군지 몰라도요."],
                     "지원 요청": ["저희 팀도 같은 사정이에요.", "HR에서 꼭 봐 주셨으면 합니다.", "이건 정말 필요해요."]}.get(cat, ["좋은 의견이에요.", "저도 궁금했어요.", "ㅎㅎ 공감"]))
