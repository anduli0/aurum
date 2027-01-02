"""면접 녹화. 2차 면접과 3차 임원 면접에서 오간 말을 지원자의 실제 이력과 성격, 면접위원의 성격으로 쓴다.

합격자는 입사일에 그 자리에 실제로 앉을 사람이다(같은 얼굴, 같은 경력). 떨어진 사람은 그 자리에 지원했을 법한 사람으로 만든다.
녹화는 data/society/interviews/<id>.json 에 두고, 사내 공지에서 이용자만 재생한다(직원의 메신저나 일지에는 나오지 않는다)."""
import people
from common import DATA, read_json, rng, write_json

ROOT = DATA / "society" / "interviews"
V = 3  # 녹화의 판. 대본 쓰는 법을 고치면 올린다: 옛 판의 녹화는 같은 사람, 같은 결과로 다시 쓴다

# (직무를 가리는 말, 직무 질문, 잘한 답들, 아쉬운 답)
JOB = [
    (("차트", "추세", "매물대", "기술적"), "차트가 기업 실적과 반대로 말하면 어느 쪽을 믿습니까?", ["둘 다 적고, 어느 쪽이 먼저 꺾이면 제 생각을 바꿀지 가격으로 정해 둡니다.", "차트는 이유가 아니라 자리라고 봅니다. 이유는 재무 담당에게 묻겠습니다."], "차트는 거짓말을 하지 않는다고 생각합니다. 실적은 잘 안 봅니다."),
    (("산업 동향",), "숫자로 안 잡히는 산업의 변화를 어떻게 알아챕니까?", ["고객사 채용 공고와 납기 공지를 봅니다. 실적보다 한두 분기 먼저 움직입니다.", "같은 단어가 서로 다른 회사의 발표에 나오기 시작하면 표시해 둡니다."], "업계 기사를 꾸준히 읽으면 감이 옵니다."),
    (("섹터",), "한 종목이 올랐을 때 그게 종목의 힘인지 섹터의 힘인지 어떻게 가릅니까?", ["섹터 평균을 빼고 남는 것만 종목의 몫으로 적습니다.", "같은 섹터 다섯 곳을 나란히 놓고, 혼자 움직인 날을 먼저 봅니다."], "보통 좋은 종목이면 둘 다라고 봅니다."),
    (("금·", "비트코인", "알트코인", "온체인", "가상자산"), "이 자산은 현금흐름이 없습니다. 무엇으로 값을 매깁니까?", ["값을 매기지 않습니다. 금리와 달러가 움직일 때 얼마나 따라가는지를 잽니다.", "보유자가 얼마나 오래 들고 있는지와 거래소로 들어오는 양을 봅니다."], "결국은 믿음이라고 생각합니다. 장기로는 오릅니다."),
    (("야간",), "새벽 세 시에 큰 뉴스가 터졌습니다. 혼자입니다. 무엇부터 합니까?", ["원문을 찾고, 못 찾으면 '확인 못 함'이라고 적어 아침 팀에 넘깁니다.", "가격이 얼마나 움직였는지부터 재고, 평소 폭의 두 배가 넘으면 과장님을 깨우겠습니다."], "일단 빠르게 요약해서 올리겠습니다. 확인은 아침에 하고요."),
    (("신종목", "발굴"), "좋아 보이는 회사를 떨어뜨려 본 적이 있습니까?", ["매출은 두 배가 됐는데 받을 돈은 세 배가 된 곳이었습니다. 아쉬웠지만 뺐습니다.", "공시 원문을 읽다 보니 가장 큰 고객이 대표의 친척 회사였습니다."], "웬만하면 가능성을 보고 올리는 편입니다."),
    (("알고리즘", "인공지능", "머신러닝", "계량", "퀀트"), "과거 시험 성적이 아주 좋은 모형이 있습니다. 무엇을 의심합니까?", ["미래의 정보가 새어 들어갔는지부터 봅니다. 성적이 너무 좋으면 대개 그것입니다.", "거래비용을 넣고 기간을 반으로 갈라 다시 돌립니다. 반쪽에서만 좋으면 버립니다."], "성적이 좋으면 일단 적게 넣어서 써 보겠습니다."),
    (("바리스타", "카페"), "점심 직후 스무 명이 한꺼번에 줄을 서면 어떻게 합니까?", ["단골 메뉴를 미리 뽑아 두고, 기다리는 분께는 몇 분 걸리는지 먼저 말씀드립니다.", "줄이 길어도 첫 잔과 스무 번째 잔의 맛은 같아야 한다고 배웠습니다."], "최대한 빨리 만들겠습니다."),
    (("주방", "조리"), "삼백 명이 먹습니다. 식단을 짤 때 무엇을 먼저 정합니까?", ["못 드시는 재료부터 뺍니다. 그다음이 맛이고, 그다음이 값입니다.", "월요일은 속이 편한 국으로 시작합니다. 사람들이 지쳐 있거든요."], "인기 있는 메뉴를 자주 내겠습니다."),
    (("건물", "공간", "시설"), "팀이 갑자기 네 명 늘었는데 자리가 없습니다. 어떻게 합니까?", ["회의실 예약표를 보고 가장 덜 쓰는 방을 반으로 나눕니다.", "소음부터 잽니다. 조용해야 하는 팀 옆에는 놓지 않습니다."], "우선 휴게실에 책상을 놓겠습니다."),
    (("안내",), "약속 없이 찾아와 꼭 담당자를 만나야겠다는 분이 있습니다.", ["앉으실 자리를 먼저 드리고, 무슨 일로 오셨는지 한 줄로 적어 담당자에게 전합니다.", "안 된다는 말보다 언제 되는지를 먼저 알려 드립니다."], "규정상 안 된다고 말씀드리겠습니다."),
    (("어시스턴트",), "맡긴 자료에서 선배의 숫자가 틀린 것을 발견했습니다. 어떻게 말합니까?", ["제가 잘못 본 것일 수 있으니 원문 쪽수를 들고 가서 같이 봐 달라고 합니다.", "고친 표를 옆에 놓고 어디서 달라졌는지만 보여 드립니다."], "나중에 기회를 봐서 말씀드리겠습니다."),
    (("",), "이 자리에서 석 달 안에 무엇을 바꿔 놓겠습니까?", ["먼저 지금 하는 방식을 한 달 그대로 해 보겠습니다. 바꿀 것은 그다음에 말씀드리겠습니다.", "매주 되풀이되는 일 가운데 하나를 없애겠습니다."], "전부 새로 짜 보고 싶습니다."),
]
WHY = ["예측을 맞혔다는 회사는 많은데, 틀린 것까지 적어 두는 곳은 여기가 처음이었습니다.", "제 이름으로 쓴 글이 채점된다는 점이 무섭고, 그래서 오고 싶었습니다.", "전 직장에서는 결론이 먼저 있었습니다. 여기는 근거가 먼저라고 들었습니다.", "지원서를 쓰면서 리포트를 열 편 읽었습니다. 세 편은 동의하지 않았습니다. 그 얘기를 하고 싶었습니다."]
WRONG = ["틀린 날에는 그날 바로 적습니다. 일주일 지나면 이유가 예뻐지거든요.", "먼저 제가 무엇을 안 봤는지 찾습니다. 운이 나빴다는 말은 마지막에 합니다.", "팀에 먼저 말합니다. 숨기면 두 번 틀리게 됩니다.", "화가 납니다. 산책하고 와서 처음부터 다시 봅니다."]
ASK = [("제가 한 일이 돌아오면 이유를 들을 수 있습니까?", "문장 단위로 적어 드립니다. 그게 이 회사의 규칙입니다."), ("팀에서 가장 자주 부딪치는 일이 무엇입니까?", "늘 시간입니다. 빨리 내자는 사람과 한 번 더 보자는 사람이 섞여 있거든요."),
       ("잘하는 사람과 정직한 사람 가운데 누구를 더 높게 보십니까?", "틀린 것을 먼저 말하는 사람이요. 잘하는 건 그다음에 따라옵니다.")]
# 리서치가 아닌 자리(카페, 주방, 건물, 안내)의 임원 면접은 예측이 아니라 사람을 대하는 일을 묻는다
SUPPORT = ("바리스타", "주방", "건물", "안내")
WHY_S = ["일하다 가장 지칠 때 들르는 곳이잖아요. 그 십 분을 맡고 싶었습니다.", "전 직장은 손님이 날마다 바뀌었습니다. 같은 분들을 매일 뵙는 일을 해 보고 싶었습니다.", "지원하기 전에 로비에 한 시간 앉아 있어 봤습니다. 다들 바쁜데 인사는 하고 지나가시더군요."]
WRONG_S = ["먼저 다시 해 드립니다. 이유는 그다음에 여쭙니다.", "그날 적어 둡니다. 같은 말이 두 번 나오면 제 방식이 틀린 겁니다.", "변명은 하지 않습니다. 무엇이 달랐는지 같이 일한 사람에게 묻습니다."]
ASK_S = ("하루 중 가장 붐비는 때가 언제입니까?", "아침 보고 직전과 점심 직후입니다. 다들 제일 예민할 때이기도 하고요.")
SELF_S = ["손은 빠른데 말은 느리다고들 합니다.", "단골 이름을 제일 먼저 외우는 사람이라고 하더군요.", "마감 청소를 제일 꼼꼼히 한다는 말을 들었습니다.", "바쁠수록 목소리가 낮아진다고들 합니다.", "실수하면 숨기지 않고 먼저 말하는 편이라고요."]
EXEC_END_S = ["사람 대하는 태도를 봤습니다. 이대로 결재 올리세요.", "함께 일해 봅시다. 첫 달은 얼굴과 이름부터 익히세요."]
EXEC_END = ["숫자보다 태도를 봤습니다. 이대로 결재 올리세요.", "몇 가지는 와서 배우면 됩니다. 함께 일해 봅시다.", "좋습니다. 다만 첫 달은 답을 내기보다 많이 물어보세요."]


def _q(title):
    return next(x for x in JOB if any(w in title for w in x[0]))


def _a(w, a, b):
    c = ord(w[-1]) - 0xAC00 if w else -1
    return w + (a if 0 <= c < 11172 and c % 28 else b)


def _intro(p, k=0):
    """자기소개도 사람마다 다르다: 이력을 차례로 말하는 사람, 현장 얘기를 하는 사람, 자기를 한 줄로 말하는 사람"""
    c, e = p["career_list"], p["edu"][0]
    if c and k % 3 == 1:
        return f"안녕하세요, {p['name']}입니다. 직전에는 {c[-1]['org']}에 있었습니다. 전공은 {e['major']}인데, 일은 현장에서 더 배웠습니다."
    if c and k % 3 == 2:
        return f"{p['name']}입니다. {c[-1]['org']} 출신이고, 주변에서는 {p['strength']}는 말을 듣습니다."
    past = f"첫 일은 {c[0]['org']}, 직전은 {c[-1]['org']}입니다." if len(c) > 1 else f"직전 경력은 {c[0]['org']}입니다." if c else "이번이 첫 직장입니다."
    return f"{p['name']}입니다. {_a(e['major'], '을', '를')} 전공했고, {past}"


def make(rid, t, room, title, where, panel, line, won, lost, S, n_pool, n_short, dur=25):
    """won: 합격자 [(자리 이름, 신원)], lost: 떨어진 사람 신원들. 돌려주는 것: 녹화 두 편"""
    r = rng("interview", rid)
    show, job = won[:3], _q(won[0][0])  # 한 조는 네 명까지다: 합격자 셋과 떨어진 사람 하나
    sup, k0 = job[0][0] in SUPPORT, r.randrange(3)
    cand = [(f"c{k}", p, True) for k, (_, p) in enumerate(show)] + [(f"x{k}", p, False) for k, p in enumerate(lost[:1])]
    r.shuffle(cand)
    import staffing
    used = set()  # 지원자는 서로 다른 사람이다: 강점, 약점, 일하는 버릇이 겹치면 떨어진 쪽을 다시 뽑는다 (합격자는 입사 뒤의 그 사람이라 그대로 둔다)
    for n, (i, p, ok) in enumerate(sorted(cand, key=lambda c: not c[2])):
        for key, pool in (("strength", staffing.STRENGTH), ("weakness", staffing.WEAKNESS), ("work_style", staffing.WORK_STYLE)):
            if p[key] in used:
                p = {**p, key: r.choice([x for x in pool if x not in used])}
            used.add(p[key])
        cand[cand.index(next(c for c in cand if c[0] == i))] = (i, p, ok)
    selfs = r.sample(SELF_S, len(cand))
    cast = [{"id": i, "title": "지원자 " + p["name"].split(" ")[0], "name": p["name"], "look": p["look"], "personality": p["personality"], "pid": i} for i, p, _ in cand]
    wid = panel[1:] + [i for i, *_ in cand]
    at = {i: str(k) for k, i in enumerate(wid)}
    boss, mate = at[panel[1]], at[panel[-1]]
    import voice
    step = sum(voice.ease(S.get(panel[0]) or {}, t) >= x for x in (.25, .6))  # 면접을 여는 말도 경력이 쌓이면 달라진다
    hi = ["혹시... 물 한 잔 먼저 드릴까요?", "편하게 앉으세요. 물 한 잔 드릴까요?", "물은 앞에 두었습니다. 숨 한번 고르시고 시작하겠습니다."][step]
    ask = ["혹시... 저희에게 궁금한 점 있으세요?", "저희에게 궁금한 점 있으세요?", "이제 저희가 답할 차례입니다. 무엇이든 물어보세요."][step]
    L = [["A", f"안녕하세요, 채용 담당 Miru입니다. {hi}"], ["A", f"{title} 면접을 시작하겠습니다. 한 분씩 소개 부탁드립니다."]]
    L += [[at[i], _intro(p, (k0 + n) % 3 % (2 if sup else 3))] for n, (i, p, _) in enumerate(cand)]  # 리서치가 아닌 자리는 리서치식 강점을 말하지 않는다
    good = r.sample(job[2], len(job[2]))
    L.append([boss, job[1]])
    k = 0
    for i, p, ok in cand:
        L.append([at[i], good[k % len(good)] if ok else job[3]])
        k += ok
        if not ok:
            L.append([boss, r.choice(["그렇게 했다가 틀린 적은 없었습니까?", "조금 더 구체적으로 말씀해 주시겠어요?"])])
            L.append([at[i], r.choice(["음… 그건 더 생각해 보겠습니다.", "지금 바로 떠오르는 일은 없습니다."])])
    back = ASK_S if sup else r.choice(ASK)
    L.append([mate, "같이 일한 분들은 본인을 어떤 사람이라고 하던가요?"])
    for n, (i, p, _) in enumerate(cand):  # 같은 질문에도 말하는 꼴이 겹치지 않는다
        L.append([at[i], selfs[n] if sup else [f"{p['work_style']}고들 합니다.", f"강점은 {p['strength']}는 점, 약점은 {p['weakness']}는 점이라고요.", f"{p['weakness']}는 핀잔을 자주 들었습니다. 그래도 {p['strength']}는 건 인정해 주셨고요."][(k0 + n) % 3]])
    L += [["A", ask], [at[cand[0][0]], back[0]], [boss, back[1]], ["A", "오늘 긴 시간 고맙습니다. 결과는 제가 직접 연락드리겠습니다."]]
    pts = lambda ok: (r.randint(82, 95), r.randint(78, 95)) if ok else (r.randint(52, 68), r.randint(60, 78))
    note = [f"지원 {n_pool}건 가운데 서류로 {n_short}명을 불렀다." + (f" 녹화에는 {len(cand)}명만 담았다." if n_short > len(cand) else "")]
    for i, p, ok in cand:
        a, b = pts(ok)
        note.append(f"{p['name']}: 직무 {a}점, 팀과의 호흡 {b}점. " + ("임원 면접으로 올린다." if ok else "경력은 좋으나 이 자리의 질문에 답이 얕았다."))
    two = {"t": t, "title": f"{title} 2차 면접", "target": room, "dur": dur, "actor": panel[0], "with": wid, "dlg": L, "minutes": note}
    fin = [c for c in cand if c[2]]
    wid3 = [panel[0]] + [i for i, *_ in fin]
    at3 = {i: str(k) for k, i in enumerate(wid3)}
    why, wrong = (r.sample(WHY_S, len(WHY_S)), r.sample(WRONG_S, len(WRONG_S))) if sup else (r.sample(WHY, len(WHY)), r.sample(WRONG, len(WRONG)))
    L3 = [["0", f"{title} 최종 후보입니다. 2차 기록은 앞에 두었습니다."], ["A", "읽었습니다. 저는 두 가지만 묻겠습니다. 왜 여기입니까?"]] + [[at3[i], why[k]] for k, (i, *_) in enumerate(fin)]
    L3 += [["A", "손님이 크게 언짢아하신 날, 무엇을 합니까?" if sup else "예측이 크게 틀린 날, 무엇을 합니까?"]] + [[at3[i], wrong[k]] for k, (i, *_) in enumerate(fin)] + [["A", r.choice(EXEC_END_S if sup else EXEC_END)], ["0", "넵! 바로 품의 올리겠습니다."]]
    h, m = int(t[11:13]), int(t[14:16]) + dur + 3
    t3 = f"{t[:11]}{h + m // 60:02d}:{m % 60:02d}{t[16:]}"
    three = {"t": t3, "title": f"{title} 3차 임원 면접", "target": S[line]["room"], "dur": 10, "actor": line, "with": wid3, "dlg": L3,
             "minutes": [f"{S[line]['title']} 의견: 합격. {', '.join(p['name'] for _, p, _ in fin)}" + (f" 외 {len(won) - len(fin)}명" if len(won) > len(fin) else "") + "."]}
    x = {"id": rid, "v": V, "where": where, "cast": cast, "rounds": [two, three]}
    write_json(ROOT / f"{rid}.json", x)
    return x


def winners(ids, day):
    """입사일의 명부에서 그 자리에 앉을 사람들. [(자리 이름, 신원)]"""
    import company
    ro, _ = company.build(day, dry=True)
    S = {s["id"]: s for s in ro["staff"]}
    return [(S[i]["seat_title"], people.bundle(S[i]), S[i]) for i in ids if i in S]


def record(rid, t, room, title, where, panel, line, hs, S, n_pool, n_short, dur=25):
    """채용 한 건의 녹화를 남긴다. 이미 있으면 그대로 둔다."""
    import datetime as dt
    import company
    if (read_json(ROOT / f"{rid}.json") or {}).get("v") == V:
        return rid
    M = {m["pid"]: m for m in people.ledger() if m.get("person")}
    if hs[0]["id"] in M:  # 후임 채용: 신원이 인사 기록에 있다
        W = [(M[h["id"]]["to_title"], M[h["id"]]["person"], S[M[h["id"]]["to"]]) for h in hs]
    else:
        W = winners([h["id"] for h in hs], dt.date.fromisoformat(hs[0]["start"]))
    if not W:
        return None
    taken = {s["name"] for s in S.values()} | {p["name"] for _, p, _ in W}
    lost = [company.newcomer(W[0][2], f"{rid}-miss", hs[0].get("start") or t[:10], taken)]
    make(rid, t, room, title, where, panel, line, [(a, b) for a, b, _ in W], lost, S, n_pool, n_short, dur)
    return rid
