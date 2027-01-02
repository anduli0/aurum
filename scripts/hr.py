"""HR의 인사. 내규(취업규칙 제14·16·18조)의 틀 안에서 필요할 때 스스로 정한다. 오너의 지시를 기다리지 않는다.

날마다: 직원의 속마음을 듣는다(공식 면담 요청, 커피챗, 익명 게시판). 시행일이 된 인사를 맞는다.
금요일 14:20: 이번 주에 들은 것과 성과, 관계, 팀 크기를 보고 이동·승진·계약 종료·팀 분리와 통합을 정한다. 필요가 없으면 아무것도 하지 않는다.
분기 첫 금요일: 전 직원 평가(S·A·B·C)와 선임 승진.

정한 것은 data/society/moves.json 에 쌓고(추가 전용), 사람이 실제로 옮기는 것은 시행일에 people.py 가 한다."""
import datetime as dt

import house
import people
from common import COMPANY, DATA, read_json, rng, write_json
from needs import workday

T0 = 14 * 60  # 금요일 인사 검토가 시작되는 시각. 이때 한 번 정하면 그날은 바꾸지 않는다
KEEP = {"chairman", "vc", "hr_0", "hr_5"}  # 오너가 직접 정한 사람: HR이 옮기거나 내보내지 않는다
EXEC = ("C-Level", "연구소장", "부소장", "감사본부장")  # 임원의 거취는 회장이 정한다
SUPPORT = ("HR", "행정/서무", "정보공유", "기록연구", "클라이언트", "컴플라이언스", "건물관리")
SOLO = {"valid_desk"}  # 모델 검증팀은 예측 쪽과 섞지 않는다
TEAM_MAX, TEAM_MIN, SETTLE = 9, 3, 30
TOP_LEAVE, TOP_SWAP, MONTH = 5, 6, .03  # 한 주에 정할 수 있는 가장 큰 폭과, 한 달에 떠나는 사람의 한도(전 직원의 몫). 그 안에서 얼마나 할지는 HR이 주마다 정한다 (오너 지시 2027-01-02)
# 팀을 나눌 때의 이름과 가르는 말. 없는 방은 1팀·2팀으로 나눈다
SPLIT = {"quant_room": [("채점·집계팀", ("집계", "채점", "구간")), ("매매모형팀", ("알고리즘", "인공지능", "머신러닝", "계량", "매매"))],
         "ta_desk": [("차트팀", ("차트", "수석", "기술적분석")), ("수급·지표팀", ("매물대", "거래량", "추세", "지표", "모멘텀"))],
         "scout_desk": [("국내외 조사팀", ("산업", "해외")), ("심사팀", ("재무", "심사", "팀장"))]}


def josa(w, a, b):
    c = ord(w[-1]) - 0xAC00 if w else -1
    return w + (a if 0 <= c < 11172 and c % 28 else b)


def family(s):
    """직군. 이동은 같은 직군 안에서만 한다."""
    if s.get("branch") or s.get("away") or s["rank"] in ("비서", "회장", "부회장", "지사장") or s["room"] in ("kitchen", "lobby_cafe", "lab_cafe", "cafe_2", "lab_lobby", "info_desk"):
        return None
    return "연구소" if s["dept"] == "연구소" else "지원" if s["dept"] in SUPPORT else "리서치"


EVAL = DATA / "society" / "eval.json"  # 평가의 셈: HR이 연구해 바꾼다 (오너 지시 2027-01-02)


def weights():
    """{"rep": 평판, "ok": 통과 한 건, "no": 반려 한 건}"""
    return ((read_json(EVAL) or [{}])[-1]).get("w") or {"rep": 1, "ok": 2, "no": 3}


def score(a, w=None):
    w = w or weights()
    return w["rep"] * a["rep"] + w["ok"] * a["ok"] - w["no"] * a["no"]


def retune(D):
    """성과 평가의 셈을 HR의 에이전트가 고친다(결정의 eval). 고친 날과 까닭을 공지하고, 지난 등급은 소급하지 않는다."""
    i = next((i for i in ("hr_1", "hr_0") if (D.ai.get(i) or {}).get("eval")), None)
    L, iso, m = read_json(EVAL) or [], D.day.isoformat(), 11 * 60 + 15
    if i and not any(x["date"] == iso for x in L) and (D.cut is None or m - 60 <= D.cut <= m) and not any((D.day - dt.date.fromisoformat(x["date"])).days < 28 for x in L):
        L.append({"date": iso, "by": i, "w": D.ai[i]["eval"]["w"], "why": D.ai[i]["eval"]["why"]})
        write_json(EVAL, L)
    x = next((x for x in L if x["date"] == iso), None)
    if not x or x["by"] not in D.S:
        return
    w = x["w"]
    D.memo(m, x["by"], "vc" if "vc" in D.S else "hr_0", "[결재] 성과 평가의 셈", f"{x['why']} 평판 {w['rep']}배, 결재 통과 한 건에 {w['ok']}점, 반려 한 건에 -{w['no']}점으로 바꾸겠습니다. 지난 등급은 그대로 둡니다.")
    D.notices.append({"t": f"{iso}T11:40+09:00", "cat": "인사", "title": "[HR] 성과 평가의 셈을 바꿉니다", "pin": (D.day + dt.timedelta(days=5)).isoformat(), "body": f"{x['why']} 다음 분기 평가부터 평판 {w['rep']}배, 결재 통과 한 건에 {w['ok']}점, 반려 한 건에 {w['no']}점을 뺀다. 이미 받은 등급은 바뀌지 않는다."})
    D.say(m + 25, "인사", f"[HR] 성과 평가의 셈을 바꿨다: 평판 {w['rep']}배, 통과 {w['ok']}점, 반려 -{w['no']}점.", [x["by"]])


REVIEW = DATA / "society" / "review.json"  # 중간 점검의 주기: [{date, by, days, why}]. 두 주로 시작하고, 나아지는 것을 보며 HR이 늘린다 (오너 제안 2027-01-02)
LADDER = (14, 28, 56)


def cycle(day):
    """지금 쓰는 주기 {date: 시작한 날, days}"""
    return next((x for x in reversed(read_json(REVIEW) or []) if x["date"] < day.isoformat()), {"date": "2027-01-04", "days": LADDER[0]})


def review_due(day):
    n = (day - dt.date.fromisoformat(cycle(day)["date"])).days
    return n > 0 and n % cycle(day)["days"] == 0


def reviewed(stocks, day):
    """이번 주기에 새로 들어온 중간 점검 결과."""
    n = cycle(day)["days"]
    return [x for x in house.interim(stocks, n, day - dt.timedelta(days=1)) if x["on"] >= (day - dt.timedelta(days=n)).isoformat()]


def tally(rows):
    return {"n": len(rows), "closer": round(sum(x["closer"] for x in rows) / len(rows) * 100), "side": round(sum(x["side"] for x in rows) / len(rows) * 100)} if rows else {"n": 0}


def review(D):
    """중간 점검 날: 결과를 알리고 다음 주기를 정한다. HR의 에이전트가 정한 것(결정의 review)이 먼저고, 없으면 잘되면 한 칸 늘리고 나쁘면 두 주로 돌아간다."""
    m, iso, c = 11 * 60 + 45, D.day.isoformat(), cycle(D.day)
    if not review_due(D.day) or "hr_0" not in D.S or (D.cut is not None and D.cut < m):
        return
    rows, L = reviewed(D.soc.stocks, D.day), read_json(REVIEW) or []
    if not rows:
        return
    T, x = tally(rows), next((x for x in L if x["date"] == iso), None)
    if not x:
        i = next((i for i in ("hr_0", "hr_1") if (D.ai.get(i) or {}).get("review")), None)
        k = LADDER.index(c["days"]) if c["days"] in LADDER else 0
        x = {"by": i, **D.ai[i]["review"]} if i else \
            {"by": "hr_0", "days": LADDER[min(k + 1, 2)], "why": "산식보다 가까웠던 목표가가 절반을 넘어 점검 사이를 넓힙니다."} if T["n"] >= 30 and T["closer"] >= 55 else \
            {"by": "hr_0", "days": LADDER[0], "why": "산식보다 나은 목표가가 절반에 못 미쳐 두 주마다 다시 봅니다."} if T["n"] >= 30 and T["closer"] < 45 else \
            {"by": "hr_0", "days": c["days"], "why": "아직 어느 쪽이라고 말하기 어려워 지금 주기를 지킵니다."}
        x = {"date": iso, **x}
        write_json(REVIEW, L + [x])
    name = {"1m": "1개월", "3m": "3개월", "12m": "12개월"}
    by = [(h, tally([r for r in rows if r["hz"] == h])) for h in name]
    D.notices.append({"t": f"{iso}T11:45+09:00", "cat": "HR", "title": f"[중간 점검] 목표가 {T['n']}건, 산식보다 가까웠던 것 {T['closer']}%", "pin": (D.day + dt.timedelta(days=3)).isoformat(),
                      "table": {"head": ["기간", "건수", "산식보다 가까움", "방향 맞음"], "rows": [[name[h], f"{t['n']}건", f"{t['closer']}%", f"{t['side']}%"] for h, t in by if t["n"]]},
                      "body": f"목표가를 낸 지 {c['days']}일이 지난 것을 봤습니다. 만기 전의 모습이라 평판과 반영 비중에는 넣지 않습니다. {x['why']} 다음 점검은 {(z := D.day + dt.timedelta(days=x['days'])).month}월 {z.day}일입니다."})
    D.say(m, "인사", f"[중간 점검] 목표가 {T['n']}건 가운데 {T['closer']}%가 산식보다 가까웠다. 다음 점검은 {x['days']}일 뒤.", [x["by"]])


def nm(s):
    return s["title"]


# ---------- 직원의 목소리 ----------
VOICE = {
    "이동": {"공식": ["다른 팀에서 일해 보고 싶습니다. 지금 자리에서 배울 것은 거의 배웠다고 생각합니다.", "업무가 저와 맞지 않는다고 느낍니다. 자리를 옮길 수 있는지 면담을 부탁드립니다."],
             "커피챗": [("요즘 일은 좀 어떠세요?", "솔직히… 다른 팀 일이 자꾸 눈에 들어와요. 말씀드려도 되는 건지 모르겠네요."), ("얼굴이 좀 피곤해 보이세요.", "매일 같은 표만 보니까요. 옆 팀은 어떤가 싶고요. 아직 저희 수석님껜 말 못 했어요.")],
             "게시판": [("팀을 옮기고 싶다는 말, 다들 어떻게 꺼내세요?", "말하는 순간 마음 떠난 사람이 될까 봐 못 하고 있습니다. 조용히 신청할 길이 있으면 좋겠어요.")]},
    "평가": {"공식": ["이번 평가에서 반려 건수만 보신 것 같습니다. 고쳐서 통과한 것도 함께 봐 주셨으면 합니다."],
             "커피챗": [("평가 얘기는 들으셨어요?", "네… 제가 부족한 건 아는데, 어디서 깎였는지는 모르겠더라고요."), ("요즘 보고는 잘 풀리세요?", "통과는 되는데 티가 안 나요. 누가 보긴 하나 싶을 때가 있어요.")],
             "게시판": [("평가 기준을 숫자로 보여 주시면 좋겠습니다", "등급만 통보받으면 무엇을 고쳐야 하는지 알 수가 없어요. 항목별로라도 알려 주세요.")]},
    "승진": {"공식": ["맡은 일의 범위가 직책보다 넓어졌습니다. 다음 인사에서 승진을 검토해 주십시오."],
             "커피챗": [("요즘 성과 좋으시던데요?", "에이, 아니에요. 그런데… 선임은 보통 언제쯤 보시나요? 그냥 궁금해서요."), ("다음 목표 같은 거 있으세요?", "언젠가 팀을 맡아 보고 싶긴 해요. 아직 이르죠?")],
             "게시판": [("승진 시기는 어떻게 정해지나요", "잘하면 알아서 올려 주신다는데, 그 '알아서'가 언제인지 아는 사람이 없네요.")]},
    "주말": {"공식": ["이번 달 주말 근무가 이어졌습니다. 순번을 조정해 주시면 감사하겠습니다."],
             "커피챗": [("주말엔 좀 쉬셨어요?", "아, 나왔어요. 괜찮아요. 괜찮은데… 다음엔 미리 알면 좋겠다 싶긴 했어요.")],
             "게시판": [("주말 근무, 늘 나오는 사람만 나오는 것 같아요", "종목이 크게 움직이면 그 팀이 또 나옵니다. 하루쯤은 나눠 맡으면 안 될까요.")]}}
BACK = {"이동": "알려 주셔서 고맙습니다. 금요일 인사 검토에서 맞는 자리가 있는지 찾아보겠습니다. 팀에는 먼저 말하지 않겠습니다.", "평가": "항목별 점수를 정리해 드리고, 금요일 검토에서 다시 보겠습니다.",
        "승진": "기준과 지금 위치를 정리해 드리겠습니다. 금요일 검토에 올려 두겠습니다.", "주말": "이번 주 편성부터 순번을 다시 보겠습니다."}


def nerve(t, s):
    """윗선에 대놓고 말할 배짱 (0~1). 눈치를 많이 볼수록 낮다."""
    return max(0, min(1, .45 + (t["E"] - .5) * .5 - (t["A"] - .5) * .5 - (t["N"] - .5) * .5 + (.25 if {"직설적", "솔직함", "고집 셈", "대담함"} & set(s["personality"]) else 0) - (.1 if s["rank"] == "리서치 어시스턴트" else 0)))


def want_of(D, i):
    """지금 이 사람이 마음에 두고 있을 일과 그 세기. 없으면 None"""
    s, a, st = D.S[i], D.A[i], D.st
    c = []
    if i in ((st.get("weekend") or {}).get("why") or {}) and not st["weekend"]["why"][i].startswith("주말 당직"):
        c.append((.35 + a["stress"] * .5, "주말"))
    if a["stress"] > .45 or a["mood"] < .45:
        c.append((a["stress"] * .7 + (1 - a["mood"]) * .5, "이동"))
    if a["no"] >= 5 and a["ok"] > a["no"] and a["mood"] < .6:
        c.append((.5, "평가"))
    if a["ok"] >= 8 and a["ok"] >= 2 * a["no"] and a["rep"] >= 50:
        c.append((.3 + a["rep"] / 200, "승진"))
    if not c:
        return None
    r = rng("hr_want", D.day.isoformat(), i)
    return r.choices(c, weights=[x[0] for x in c])[0]


def listen(D):
    """직원이 HR에 속마음을 전한다. 대놓고 요청하는 사람은 적고, 커피 한 잔에 흘리거나 익명으로 쓰는 사람이 많다."""
    S, st, r = D.S, D.st, rng("hr_listen", D.day.isoformat())
    if D.wd > 4 or "hr_3" not in S:
        return
    W, seen, B = st.setdefault("wishes", []), st.setdefault("wished", {}), st.setdefault("board_hr", [])
    st["wishes"] = W = [w for w in W if (D.day - dt.date.fromisoformat(w["date"])).days <= 28]
    st["board_hr"] = B = [b for b in B if (D.day - dt.date.fromisoformat(b["date"])).days <= 14]
    iso, todo = D.day.isoformat(), []
    for i in sorted(D.ai):  # 에이전트가 스스로 꺼낸 것
        q = D.ai[i].get("request") or {}
        if q.get("kind") == "인사" and i in S:
            todo.append((i, next((k for k, ws in (("이동", ("옮기", "이동", "다른 팀")), ("주말", ("주말",)), ("승진", ("승진", "선임")), ("평가", ("평가", "반려", "등급"))) if any(w in q["text"] for w in ws)), "이동"), q.get("via") or "공식", q["text"]))
    mine = {x[0] for x in todo}
    fresh = lambda i: i not in seen or (D.day - dt.date.fromisoformat(seen[i])).days > 21
    pool = sorted(((w[0] + r.random() * .25, i, w[1]) for i in D.A if i in S and i not in mine and family(S[i]) and fresh(i) and S[i]["dept"] != "HR" for w in [want_of(D, i)] if w), reverse=True)
    for _, i, kind in pool[:3]:
        n = nerve(D.tr[i], S[i]) + r.uniform(-.15, .15)
        todo.append((i, kind, "공식" if n >= .82 else "커피챗" if n >= .4 else "게시판", None))
    for k, (i, kind, via, text) in enumerate(todo[:8]):
        seen[i] = iso
        m = 10 * 60 + 20 + k * 47 + r.randint(0, 20)
        if via == "공식":
            W.append({"by": i, "kind": kind, "via": via, "date": iso, "text": text or ""})
            D.memo(m, i, "hr_3", "면담 요청", text or r.choice(VOICE[kind]["공식"]))
            D.memo(m + 25, "hr_3", i, "Re: 면담 요청", BACK[kind])
        elif via == "커피챗":
            h = next((h for h in r.sample(["hr_3", "hr_4", "hr_5"], 3) if h in S and D.free(h, m, m + 15)), None)
            if not h or not D.free(i, m, m + 15):
                continue
            W.append({"by": i, "kind": kind, "via": via, "date": iso, "text": text or ""})
            ask, say = r.choice(VOICE[kind]["커피챗"])
            D.add(m, "coffee", h, "lobby_cafe", ask, dur=14, with_=[i], topic="요즘 일", tag="HR 커피챗",
                  dlg=[["0", ask], ["1", (text or say)[:60]], ["0", "편하게 말씀해 주셔서 좋아요. 여기서 들은 건 저만 알고 있을게요."], ["1", "네, 공식으로 올린 건 아니에요."]])
            D.soc.bump(D.st, i, h, aff=2.5, why="HR 커피챗", day=D.day)
            D.A[i]["stress"] = max(0, D.A[i]["stress"] - .03)
            if h != "hr_3":
                D.memo(m + 40, h, "hr_3", "커피 마시며 들은 이야기", f"{josa(nm(S[i]), '이', '가')} {'자리를 옮기고 싶은' if kind == '이동' else '평가가 마음에 걸리는' if kind == '평가' else '승진을 궁금해하는' if kind == '승진' else '주말 근무가 힘든'} 눈치입니다. 공식 요청은 아니니 티 내지 말고 봐 주세요.")
        else:  # 익명 게시판: 누가 썼는지는 HR도 모른다. 주제만 남는다
            B.append({"kind": kind, "date": iso})
            t, b = r.choice(VOICE[kind]["게시판"])
            if t not in {p["title"] for p in D.st.get("board_tail", [])[-60:]} | {p["title"] for p in D.board}:
                D.board.append({"t": f"{iso}T{19 + k % 4}:{10 + r.randint(0, 45)}+09:00", "cat": "지원 요청", "title": t, "body": text or b, "likes": r.randint(6, 34), "comments": ["저도 궁금했어요.", "HR이 이 글은 꼭 봤으면 좋겠네요."][:r.randint(1, 2)]})


# ---------- 이번 주의 폭 ----------
def policy(D, n_bad=0, left=0):
    """이번 주에 얼마나 움직일지. CPO의 에이전트가 정한 것(결정의 staffing)이 먼저고, 없으면 회사의 상태와 CPO의 성향으로 정한다. 아무도 내보내지 않는 주가 더 많다."""
    A, S, a = D.A, D.S, (D.ai.get("hr_0") or {}).get("staffing")
    if a:
        return {"leave": min(TOP_LEAVE, a["leave"]), "swap": min(TOP_SWAP, a["swap"]), "why": a["why"], "by": "agent", "cut": [i for i in a.get("cut") or [] if i in S]}
    mood = sum(x["mood"] for x in A.values()) / max(1, len(A))
    risk = S["hr_0"]["tendency"].get("risk", .5) if "hr_0" in S else .5
    v, why = 1, "맞지 않는 사람이 적어 평소대로 한다"
    if n_bad >= 3:
        v, why = min(TOP_LEAVE, 1 + n_bad // 2 + (risk > .6)), f"기회를 주고도 나아지지 않은 사람이 {n_bad}명 쌓였다. 미루면 남은 사람이 그 몫을 진다"
    if mood < .45 and v > 1:
        v, why = v - 1, why + ". 다만 회사 분위기가 가라앉아 한 명을 줄였다"
    if left >= 4 and v > 1:
        v, why = v - 1, why + ". 지난 한 달에 떠난 사람이 많아 속도를 늦춘다"
    return {"leave": v, "swap": 2 + (len(D.st.get("wishes", [])) >= 6) + (risk > .6), "why": why, "by": "rule", "cut": []}


def consult(P, i, why):
    """떠날 사람의 팀장에게 묻는다. 팀장은 그 사람과 일한 결과와 사이, 팀의 일손으로 답한다. {who, ok, say}"""
    S, A, st = P.S, P.A, P.st
    boss = next((j for j in (S[i]["rel"].get("mentor"), f"head_{S[i].get('desk')}", {"연구소": "lab_head"}.get(S[i]["dept"]), "hr_0") if j in S and j != i), None)
    if not boss:
        return None
    mates = [j for j in A if j in S and S[j]["room"] == S[i]["room"]]
    tired = sum(A[j]["stress"] for j in mates) / max(1, len(mates))
    rel = st["rel"].get("|".join(sorted((i, boss)))) or {}
    gap = A[i]["no"] - A[i]["ok"]
    if gap <= 2 and rel.get("aff", 50) >= 68:
        return {"who": boss, "ok": False, "say": "저는 아직 이 사람과 더 해 보고 싶습니다. 석 달만 제가 맡겠습니다."}
    if tired > .55 and gap <= 4:
        return {"who": boss, "ok": False, "say": "팀이 지금도 벅찹니다. 후임이 온 뒤에 이야기하시죠."}
    return {"who": boss, "ok": True, "say": "저도 여러 번 이야기했습니다. 서로에게 그 편이 낫겠습니다." if gap > 4 else "아쉽지만 이견은 없습니다. 인수인계만 챙겨 주세요."}


def idle(P):
    """일이 거의 없는 자리: 두 달 넘게 낸 것이 팀 평균에 크게 못 미치고, 팀이 한가한 곳의 사람."""
    S, A, out = P.S, P.A, []
    for room in {s["room"] for s in S.values()}:
        T = [i for i in A if i in S and S[i]["room"] == room and family(S[i])]
        if len(T) < 5 or sum(A[i]["stress"] for i in T) / len(T) >= .25:
            continue
        did = lambda i: A[i]["ok"] + A[i]["no"]
        avg = sum(map(did, T)) / len(T)
        out += [i for i in T if avg >= 8 and did(i) <= avg * .25 and A[i]["rep"] < 45 and P.ok(i) and S[i]["joined"] <= (P.day - dt.timedelta(days=60)).isoformat()]
    return out


# ---------- 금요일의 결정 ----------
class Plan:
    """한 주의 인사안. 기록에 올리기 전에 한 자리에 한 사람인지 늘 확인한다."""

    def __init__(self, D):
        self.D, self.S, self.A, self.st, self.day = D, D.S, D.A, D.st, D.day
        self.M, self.new, self.iso = people.ledger(), [], D.day.isoformat()
        self.pid = {i: s.get("pid", i) for i, s in D.S.items()}
        self.home = {p: i for i, p in self.pid.items()}
        cool = (D.day - dt.timedelta(days=SETTLE)).isoformat()
        moving = {m.get("pid") for m in self.M if m["date"] > cool and m["kind"] not in ("선임 승진", "선임 해제")}
        self.lock = {i for i, p in self.pid.items() if p in moving} | {m.get("to") for m in self.M if m["date"] > self.iso} | {x for t in self.st.get("rotations", []) if t["to"] >= self.iso for x in (t["who"], t["with"])}
        self.next = workday(D.day, 1).isoformat()                                # 이동: 다음 월요일
        self.later = (workday(D.day, 1) + dt.timedelta(days=7)).isoformat()      # 떠나는 사람: 인수인계 한 주를 두고

    def ok(self, i):
        return i in self.S and i in self.A and i not in self.lock and self.pid[i] not in KEEP and family(self.S[i]) is not None and self.S[i]["rank"] not in EXEC

    def put(self, kind, i, to, date, why, **kw):
        """i 자리의 사람을 to 자리로."""
        e = {"pid": self.pid[i], "kind": kind, "from": i, "date": date, "decided": self.iso, "why": why, "from_title": self.S[i]["seat_title"], **kw}
        if to:
            e |= {"to": to, "to_title": self.S[to]["seat_title"]}
        self.new.append(e)
        self.lock |= {i, to}

    def hire(self, seat, date, why):
        """빈자리에 새 사람. 면접은 다음 수요일에 Miru가 본다."""
        import company
        s = self.S[seat]
        pid = f"{seat}-{date.replace('-', '')}"
        taken = {x["name"] for x in self.S.values()} | {m["person"]["name"] for m in self.M + self.new if m.get("person")}
        self.new.append({"pid": pid, "kind": "채용", "to": seat, "to_title": s["seat_title"], "date": date, "decided": self.iso, "why": why,
                         "interview": (self.day + dt.timedelta(days=5)).isoformat(), "person": company.newcomer(s, pid, date, taken)})
        self.lock.add(seat)

    def heir(self, seat):
        """이 자리를 이을 내부 사람. 같은 팀 바로 아래에서 가장 잘하는 사람. 마땅한 사람이 없으면 None(밖에서 뽑는다)."""
        s, S = self.S[seat], self.S
        if s["rank"] == "과장":
            c = [i for i in S if S[i]["rank"] == "수석 애널리스트" and S[i].get("desk") == s.get("desk")]
        elif seat.endswith("_sr"):
            c = [i for i in S if i.startswith(seat[:-2]) and S[i]["rank"] == "애널리스트"]
        elif f"{seat}_ra" in S:
            c = [f"{seat}_ra"]
        else:
            c = [i for i in s["rel"]["mentees"] if i in S and S[i]["room"] == s["room"]]
        top = s["rank"] in ("과장", "수석 애널리스트", "팀장")  # 사람을 이끄는 자리는 낸 결과가 있어야 오른다
        c = [i for i in c if self.ok(i) and i != seat and self.A[i]["rep"] >= (45 if top else 38) and self.A[i]["ok"] >= max(5 if top else 0, self.A[i]["no"])]
        return max(c, key=lambda i: score(self.A[i]) + (15 if S[i].get("grade") else 0), default=None)

    def fill(self, seat, date, why):
        """빈자리를 아래에서부터 올려 채우고, 마지막에 남는 자리는 새로 뽑는다."""
        for _ in range(4):
            h = self.heir(seat)
            if not h:
                break
            self.put("승진", h, seat, date, f"{why}. " + (f"결재 통과 {self.A[h]['ok']}건, " if self.A[h]["ok"] else "") + f"평판 {self.A[h]['rep']:.0f}점으로 이을 사람 가운데 가장 낫다")
            seat = h
        hires = read_json(COMPANY / "hires.json") or []
        room = self.S[seat]["room"]
        mates = [i for i in self.S if self.S[i]["room"] == room and i in self.A]
        calm = sum(self.A[i]["stress"] for i in mates) / max(1, len(mates)) < .25
        if calm and len(mates) > 4 and any(h["id"] == seat for h in hires):  # 일이 한가한 팀의 증원 자리는 채우지 않고 없앤다 (효율화)
            self.new.append({"kind": "자리 폐지", "room": room, "seat": seat, "title": self.S[seat]["seat_title"], "date": date, "decided": self.iso, "why": "팀의 일이 한가해 사람을 더 뽑지 않는다"})
        else:
            self.hire(seat, date, why)

    def fit(self, i, seat, wish=""):
        """이 사람이 그 자리에 얼마나 맞는가. 직무만이 아니라 그 팀 사람들과의 사이도 본다."""
        s, t = self.S[i], self.S[seat]
        team = [j for j in self.S if self.S[j]["room"] == t["room"] and j not in (i, seat)]
        ties = [self.st["rel"].get("|".join(sorted((i, j)))) for j in team]
        ties = [v for v in ties if v]
        edu = " ".join(e["major"] for e in s["edu"]) + s["career"]
        return ((30 if s["dept"] == t["dept"] else 0) + (10 if s.get("desk") and s.get("desk") == t.get("desk") else 0)
                + (25 if wish and any(w in wish for w in (t["dept"], t["seat_title"].split(" ")[0])) else 0)
                + sum(4 for k in t["keywords"] if k[:2] in edu) + (sum(v["aff"] - v["riv"] for v in ties) / len(ties) * .4 if ties else 0))

    def swap(self, i, why, wish="", avoid=()):
        """같은 직급, 같은 직군, 다른 방의 사람과 자리를 맞바꾼다."""
        S = self.S
        keen = {w["by"] for w in self.st.get("wishes", []) if w["kind"] == "이동"}
        c = [j for j in S if j != i and self.ok(j) and S[j]["rank"] == S[i]["rank"] and family(S[j]) == family(S[i]) and S[j]["room"] not in (S[i]["room"], *avoid) and (S[j]["dept"] == S[i]["dept"] or S[i]["rank"] not in ("수석 애널리스트", "팀장", "과장", "연구실장")) and not {S[i]["room"], S[j]["room"]} & SOLO
             and (j in keen or score(self.A[j]) < 75)]
        if not c:
            return None
        j = max(c, key=lambda j: self.fit(i, j, wish) + self.fit(j, i) + (30 if j in keen else 0))
        self.put("이동", i, j, self.next, why)
        self.new[-1]["with"] = j
        self.put("이동", j, i, self.next, "옮기고 싶어 하던 차에 맞는 자리가 났다" if j in keen else f"{josa(nm(S[i]), '과', '와')} 자리를 맞바꾼다")
        self.new[-1]["with"] = i
        return j


def quarter(P):
    """분기 평가와 선임 승진·해제, 직책 교체."""
    S, A, st = P.S, P.A, P.st
    rated = sorted((i for i in A if i in S and S[i]["joined"] <= (P.day - dt.timedelta(days=14)).isoformat() and S[i]["rank"] not in ("회장", "부회장")), key=lambda i: score(A[i]), reverse=True)
    n = len(rated)
    G = {i: "S" if k < n * .1 else "A" if k < n * .4 else "B" if k < n * .9 else "C" for k, i in enumerate(rated)}
    warn = st.setdefault("warn", {})
    for i in rated:
        warn[i] = warn.get(i, 0) + 1 if G[i] == "C" and A[i]["no"] > A[i]["ok"] else 0
    st["grades"] = G
    old = lambda i: S[i]["joined"] <= (P.day - dt.timedelta(days=90)).isoformat()
    up = [i for i in rated if P.ok(i) and old(i) and not S[i].get("grade") and S[i]["rank"] in ("애널리스트", "리서치 어시스턴트", "매니저", "연구원") and A[i]["ok"] >= 5 and A[i]["ok"] >= 3 * max(1, A[i]["no"]) and A[i]["rep"] >= 60][:5]
    down = [i for i in rated if S[i].get("grade") and A[i]["no"] > A[i]["ok"] and A[i]["rep"] < 45]
    for i, kind in [(i, "선임 승진") for i in up] + [(i, "선임 해제") for i in down]:
        P.new.append({"pid": P.pid[i], "kind": kind, "seat": i, "date": P.next, "decided": P.iso, "from_title": S[i]["seat_title"], "why": f"결재 통과 {A[i]['ok']}건에 반려 {A[i]['no']}건, 평판 {A[i]['rep']:.0f}점"})
    for i in [i for i in rated if G[i] == "C" and A[i]["rep"] < 35 and S[i]["rank"] in ("수석 애널리스트", "팀장", "과장") and P.ok(i)][:1]:  # 직책 교체: 아래에서 잘하는 사람과 자리를 바꾼다
        h = P.heir(i)
        if h and old(h) and A[h]["rep"] - A[i]["rep"] >= 20 and G.get(h) in ("S", "A"):
            P.put("승진", h, i, P.next, f"평가 {G[h]}등급, 평판 {A[h]['rep']:.0f}점으로 윗자리를 맡을 때가 됐다")
            P.put("강등", i, h, P.next, f"평가 C등급, 평판 {A[i]['rep']:.0f}점이라 한 단계 내려 다시 시작한다")
    c = {g: sum(v == g for v in G.values()) for g in "SABC"}
    return f"평가 대상 {n}명: S {c['S']}명, A {c['A']}명, B {c['B']}명, C {c['C']}명. 선임 승진 {len(up)}명, 해제 {len(down)}명."


def reshape(P):
    """조직 진단: 팀장 한 사람이 볼 수 있는 크기를 넘은 팀은 나누고, 너무 작아진 팀은 합친다."""
    S, A, out = P.S, P.A, []
    split, into = people.teams(P.day + dt.timedelta(days=14), P.M)
    rooms = {}
    for i, s in S.items():
        if family(s) and not i.endswith(("_sr", "_fin", "_biz", "_chart")) and s["room"] not in ("macro_desk", "labs", "labs_b", "situation_room") and s["rank"] not in EXEC + ("과장",) and not s.get("desk"):
            rooms.setdefault(s["room"], []).append(i)
    coming = {h["room"] for h in read_json(COMPANY / "hires.json") or [] if h["start"] > P.iso}  # 사람을 뽑는 중인 팀은 작아 보여도 합치지 않는다
    lead = lambda T: max((i for i in T if not i.endswith("_ra")), key=lambda i: (S[i]["rank"] in ("팀장", "수석 애널리스트"), score(A[i]) if i in A else 0, i))
    for room, T in sorted(rooms.items()):
        T = sorted(T)
        name = lambda i: S[i]["seat_title"]
        if room in split:
            now = [[i for i in t["members"] if i in T] for t in split[room]]
            if min(map(len, now)) < TEAM_MIN:  # 나눈 팀이 쪼그라들면 다시 합친다
                P.new.append({"kind": "팀 통합", "room": room, "date": P.next, "decided": P.iso, "why": f"{min(map(len, now))}명만 남은 팀이 있어 다시 한 팀으로 묶는다"})
                out.append(f"{', '.join(t['name'] for t in split[room])}을 다시 한 팀으로 합친다")
            continue
        if len(T) > TEAM_MAX or room in __import__("reform").asked(P.day, "팀 분리") and len(T) >= 4:
            heads = [i for i in T if not i.endswith("_ra")]
            g = [[], []]
            for i in heads:
                k = next((k for k, (_, ws) in enumerate(SPLIT.get(room, [])) if any(w in name(i) for w in ws)), None)
                g[k if k is not None else (0 if len(g[0]) <= len(g[1]) else 1)].append(i)
            while min(map(len, g)) < 2 and max(map(len, g)) > 2:  # 한쪽으로 쏠리면 고르게
                big = g[0] if len(g[0]) > len(g[1]) else g[1]
                (g[1] if big is g[0] else g[0]).append(big.pop())
            base = S[T[0]]["dept"]
            label = [n for n, _ in SPLIT.get(room, [])] or [f"{base} 1팀", f"{base} 2팀"]
            teams = [{"name": label[k], "members": x + [f"{i}_ra" for i in x if f"{i}_ra" in T], "lead": lead(x)} for k, x in enumerate(g)]
            P.new.append({"kind": "팀 분리", "room": room, "teams": teams, "date": P.next, "decided": P.iso, "why": f"{len(T)}명으로 늘어 한 사람이 챙기기 어렵다" if len(T) > TEAM_MAX else "간부회의가 나누기로 의결했다"})
            out.append(f"{base} {len(T)}명을 {' / '.join(t['name'] + ' ' + str(len(t['members'])) + '명' for t in teams)}으로 나눈다. 팀장은 {', '.join(nm(S[t['lead']]) for t in teams)}")
    ask_ = __import__("reform").asked(P.day, "팀 통합")
    small = [(r_, T) for r_, T in rooms.items() if (0 < len(T) < TEAM_MIN or r_ in ask_) and r_ not in split and r_ not in SOLO and r_ not in coming and family(S[T[0]]) == "리서치"]
    for r_, T in small[:1]:  # 혼자 서기 어려워진 팀은 사이가 가장 좋은 이웃 팀으로 들어간다
        near = [(sum(P.fit(i, j) for i in T for j in U[:3]), q) for q, U in rooms.items() if q != r_ and q not in SOLO and family(S[U[0]]) == "리서치" and len(U) + len(T) <= TEAM_MAX]
        if near:
            q = max(near)[1]
            P.new.append({"kind": "팀 통합", "room": r_, "into": q, "date": P.next, "decided": P.iso, "why": f"{len(T)}명만 남아 혼자 일을 나누기 어렵다"})
            out.append(f"{S[T[0]]['dept']} {len(T)}명이 {S[rooms[q][0]]['dept']} 팀으로 들어간다")
    return out


def decide(D):
    """이번 주 인사안을 만든다. 돌려주는 것: {"moves", "quarter", "org", ...}"""
    P = Plan(D)
    S, A, st = P.S, P.A, P.st
    q = quarter(P) if D.day.day <= 7 and D.day.month in (1, 4, 7, 10) else None
    org = reshape(P)
    # 떠나는 사람: 자리를 바꿔 기회를 줬는데도 나아지지 않았거나, 가장 낮은 등급이 두 분기 이어진 사람
    ch = st.setdefault("chance", {})
    left = sum(m["kind"] == "계약 종료" and (D.day - dt.date.fromisoformat(m["decided"])).days < 30 for m in P.M)
    bad = [i for i, c in ch.items() if P.ok(i) and (D.day - dt.date.fromisoformat(c["date"])).days >= SETTLE and A[i]["no"] - c["no"] >= 4 and A[i]["no"] - c["no"] > A[i]["ok"] - c["ok"]]
    bad += [i for i, n in st.get("warn", {}).items() if n >= 2 and P.ok(i) and i not in bad]
    lazy = [i for i in idle(P) if i not in bad]
    pol = policy(D, len(bad) + len(lazy), left)
    pick = [i for i in pol["cut"] if P.ok(i) and A[i]["no"] >= A[i]["ok"] and i not in bad and i not in lazy]  # CPO가 꼽은 사람도 낸 결과가 나쁠 때만 안건이 된다
    room_, asks = max(0, min(pol["leave"], int(len(A) * MONTH) - left)), []
    for i in sorted(bad, key=lambda i: score(A[i])) + sorted(pick, key=lambda i: score(A[i])) + sorted(lazy, key=lambda i: score(A[i])):
        if room_ <= 0:
            break
        why = f"자리를 옮겨 다시 시작했지만 반려가 통과보다 많았다 (통과 {A[i]['ok']}건, 반려 {A[i]['no']}건)" if i in ch else "맡은 일이 거의 없는 자리라 회사가 더 두기 어렵다" if i in lazy else f"통과 {A[i]['ok']}건에 반려 {A[i]['no']}건. 팀의 일이 이 사람에게서 자주 멈춘다" if i in pick else "가장 낮은 평가가 두 분기 이어졌다"
        q = consult(P, i, why)
        keep = bool(q and not q["ok"] and A[i]["no"] - A[i]["ok"] < 6)  # 팀장이 반대하면 결과가 아주 나쁘지 않은 한 이번에는 두고 본다
        asks.append({"id": i, "title": nm(S[i]), "why": why, "ask": q, "go": not keep})
        if keep:
            continue
        room_ -= 1
        P.put("계약 종료", i, None, P.later, why)
        P.fill(i, P.later, f"{nm(S[i])} 자리가 비었다")
    # 옮기는 사람: 깊어진 갈등, 맞지 않는 일, 본인의 바람
    todo = []
    war = [k.split("|") for k, v in sorted(st["rel"].items(), key=lambda kv: -kv[1]["riv"]) if v["riv"] >= 80 and v["aff"] <= 32 and all(x in S for x in k.split("|")) and len({S[x]["room"] for x in k.split("|")}) == 1]
    for a, b in war:  # 한 주에 하나만 푼다. 여러 갈등에 얽힌 사람을 먼저 떼어 놓고, 그 사람을 옮길 수 없으면 상대를 옮긴다
        i = next((x for x in sorted((a, b), key=lambda x: (-sum(x in w for w in war), S[x]["power"])) if P.ok(x)), None)
        if i:
            todo.append((i, f"{josa(nm(S[b if i == a else a]), '과', '와')}의 갈등이 깊어 떨어져 일하게 한다", "", False))
            break
    for i in sorted((i for i in A if i in S and A[i]["ok"] + A[i]["no"] >= 8 and A[i]["no"] >= A[i]["ok"] and A[i]["rep"] < 38 and i not in ch), key=lambda i: score(A[i])):
        todo.append((i, f"통과 {A[i]['ok']}건에 반려 {A[i]['no']}건. 사람보다 자리가 맞지 않는다고 보고 다른 일을 맡겨 본다", "", True))
    for w in sorted((w for w in st.get("wishes", []) if w["kind"] == "이동"), key=lambda w: (w["via"] != "공식", w["date"])):
        if w["by"] in A and A[w["by"]]["rep"] >= 38:
            todo.append((w["by"], "본인이 면담에서 이동을 바랐다" if w["via"] == "공식" else "본인 적성과 경력을 보고 HR이 먼저 권했다", w.get("text", ""), False))  # 커피챗에서 들은 것은 밖에 드러내지 않는다
    n = 0
    for i, why, wish, chance in todo:
        if n >= pol["swap"]:
            break
        if P.ok(i) and P.swap(i, why, wish):
            n += 1
            if chance:
                ch[i] = {"date": P.next, "ok": A[i]["ok"], "no": A[i]["no"]}
    if not people.sound(P.M + P.new, list(S)):  # 한 사람이 두 자리에 앉는 안은 시행하지 않는다
        P.new, org = [m for m in P.new if not m.get("pid") or m["kind"].startswith("선임")], org
    return {"moves": P.new, "policy": pol, "asks": asks, "quarter": q, "org": org, "chance": ch, "warn": st.get("warn", {}), "grades": st.get("grades", {})}


def friday(D):
    """금요일 인사 검토. 14:00에 한 번 정해 기록하고, 그 뒤의 실행은 기록을 그대로 읽는다."""
    S, st = D.S, D.st
    if D.wd != 4 or "hr_0" not in S or "hr_3" not in S:
        return
    p = DATA / "society" / "hr" / f"{D.day.isoformat()}.json"
    X = read_json(p)
    if not X:
        X = decide(D)
        if D.cut is None or D.cut >= T0:
            write_json(p, X)
            if X["moves"]:
                write_json(people.PATH, people.ledger() + X["moves"])
    st["chance"], st["warn"], st["grades"] = X["chance"], X["warn"], X["grades"]
    W = [w for w in st.get("wishes", []) if (D.day - dt.date.fromisoformat(w["date"])).days < 7]
    B = [b for b in st.get("board_hr", []) if (D.day - dt.date.fromisoformat(b["date"])).days < 7]
    c = lambda L, k: sum(x["kind"] == k for x in L)
    part = lambda L: ", ".join(f"{k} {c(L, k)}건" for k in ("이동", "평가", "승진", "주말") if c(L, k)) or "없음"
    D.memo(T0 + 20, "hr_3", "hr_0", "이번 주 직원의 목소리", f"공식 면담 요청 {sum(w['via'] == '공식' for w in W)}건, 커피챗에서 들은 것 {sum(w['via'] == '커피챗' for w in W)}건({part(W)}). 익명 게시판의 인사 이야기는 {len(B)}건({part(B)})입니다. 커피챗에서 들은 것은 이름을 밝히지 않고 배치에만 참고하겠습니다.")
    if X["quarter"]:
        D.memo(T0 + 28, "hr_1", "hr_0", "분기 성과 평가", X["quarter"] + f" 기준은 평판에 결재 통과 {weights()['ok']}점, 반려 -{weights()['no']}점입니다.", cc=["vc"])
        D.notices.append({"t": f"{D.day.isoformat()}T15:50+09:00", "cat": "인사", "title": "[인사] 분기 성과 평가", "body": X["quarter"] + " 등급과 항목별 점수는 본인에게만 알린다."})
    for k, t in enumerate(X["org"]):
        D.memo(T0 + 32 + k * 3, "hr_3", "hr_0", "조직 개편안", t + ".")
        D.say(T0 + 50 + k, "인사", f"[CPO 결정] 조직 개편: {t}.", ["hr_0", "hr_3"])
    M, asks, pol = X["moves"], X.get("asks") or [], X.get("policy")
    if asks:  # 혼자 정하지 않는다: 팀장의 의견을 듣고, 결재를 거친다
        D.memo(T0 + 4, "hr_3", "hr_0", "이번 주 인력 검토", f"이번 주에는 {pol['leave']}명까지 정할 수 있게 잡았습니다. 까닭은 이렇습니다. {pol['why']}. 안건은 {len(asks)}명이고 팀장들에게 먼저 묻겠습니다.")
        for k, q in enumerate(asks):
            a = q["ask"]
            if a and a["who"] in S:
                D.memo(T0 + 6 + k, "hr_3", a["who"], "의견 조회 (대외비)", f"{q['title']} 건입니다. {q['why']}. 같이 일해 온 분의 의견을 듣고 정하겠습니다.")
                D.memo(T0 + 14 + k, a["who"], "hr_3", "Re: 의견 조회 (대외비)", a["say"])
        go = [q for q in asks if q["go"]]
        sign = "chairman" if len(go) >= 3 and "chairman" in S else "vc"
        if go and sign in S:
            D.memo(T0 + 24, "hr_0", sign, "[결재] 계약 종료", f"{len(go)}명입니다. 팀장 의견을 모두 들었고, 반대가 있었던 {len(asks) - len(go)}명은 뺐습니다. 후임과 인수인계 계획을 붙였습니다.", cc=["audit_head"] if "audit_head" in S else ())
            D.memo(T0 + 31, sign, "hr_0", "Re: [결재] 계약 종료", "결재합니다. 본인에게는 직접 만나서 이야기하세요." if len(go) < 3 else "사유를 하나씩 읽었습니다. 결재합니다. 남는 사람들에게도 까닭을 설명해 주세요.")
        D.say(T0 + 33, "인사", f"[CPO 결정] 인력 검토: 안건 {len(asks)}명, 팀장 의견을 들어 {len(go)}명을 결재에 올리고 {len(asks) - len(go)}명은 두고 보기로 했다.", ["hr_0", "hr_3"])
    who = [m for m in M if m.get("pid") and m["kind"] != "채용"]
    for k, m in enumerate(who):
        i, t = m.get("from") or m["seat"], T0 + 36 + k * 4
        if i not in S:
            continue
        d = f"{int(m['date'][5:7])}월 {int(m['date'][8:])}일"
        if S[i]["rank"] == "과장" and m["kind"] in ("계약 종료", "강등"):
            D.add(t, "approve", "chairman", "hr_0", "과장 인사는 제가 봐야지요. 사유가 분명하니 그렇게 합시다.", dur=1)
        if m["kind"] == "이동":
            D.memo(t, "hr_0", i, "자리 이동", f"{d}부터 {m['to_title']} 자리를 맡아 주세요. {m['why']}. 하던 일은 이번 주 안에 인수인계해 주세요.")
        elif m["kind"] == "계약 종료":
            D.add(t, "consult", i, "hr_0", "면담", dur=15, tag="인사 면담", dlg=[["B", "어려운 이야기를 드려야 합니다."], ["A", "짐작은 하고 있었습니다."], ["B", "마지막 날까지 HR이 돕겠습니다."]])
            D.memo(t + 16, "hr_0", i, "면담 결과", f"{m['why']}. {d}에 계약을 마칩니다. 인수인계와 퇴직 절차는 HR이 돕겠습니다.")
        else:
            D.memo(t, "hr_0", i, f"{m['kind']} 통보", f"{m['why']}. {d}부터 " + {"승진": f"{m.get('to_title', '')} 자리를 맡습니다. 축하합니다.", "강등": f"{m.get('to_title', '')} 자리에서 다시 시작합니다.", "선임 승진": "선임입니다. 축하합니다.", "선임 해제": "선임을 뗍니다. 다음 분기에 다시 보겠습니다."}[m["kind"]])
        if i in D.A:
            D.A[i]["mood"] = max(0, min(1, D.A[i]["mood"] + {"승진": .18, "선임 승진": .15, "이동": .03, "강등": -.2, "선임 해제": -.15, "계약 종료": -.3}[m["kind"]]))
    line = lambda m: (f"{m['from_title']} → {m['to_title']} ({m['kind']})" if m.get("to") and m.get("from") else f"{m['to_title']} 후임 채용" if m["kind"] == "채용" else f"{m.get('from_title', '')} {m['kind']}")
    L = [line(m) for m in M if m.get("pid")] + [f"{m['title']} 자리 폐지" for m in M if m["kind"] == "자리 폐지"]
    if L:
        D.say(T0 + 75, "인사", f"[CPO 결정] 인사 {len(L)}건: {', '.join(L)}.", ["hr_0"] + [m["from"] for m in who if m.get("from") in S][:4])
        D.notices.append({"t": f"{D.day.isoformat()}T15:20+09:00", "cat": "인사", "title": f"[인사] 이번 주 인사 {len(L)}건", "body": " / ".join(L) + ". 시행일은 개별로 알린다."})
    elif not X["org"]:
        D.say(T0 + 75, "인사", "[CPO 결정] 이번 주 인사 검토: 자리를 옮기거나 팀을 바꿀 만한 사유가 없어 지금 배치를 유지한다.", ["hr_0", "hr_3"])


HELLO = {"E": ["안녕하세요! {n}입니다. 점심 같이 드실 분, 언제든 불러 주세요!", "반갑습니다! {n}입니다. 이름부터 얼른 외우겠습니다!"], "C": ["{n}입니다. 배울 것을 적어 왔습니다. 잘 부탁드립니다.", "{n}입니다. 폐 끼치지 않게 준비하겠습니다."],
         "N": ["{n}입니다. 조금 떨리네요. 잘 부탁드립니다.", "안녕하세요… {n}입니다. 천천히 적응하겠습니다."], "O": ["{n}입니다. 여기서는 어떤 질문까지 해도 되는지 궁금합니다.", "{n}입니다. 저만의 방식이 하나쯤 생기면 좋겠습니다."]}


def hello(D, i, k=0):
    t = D.tr[i]
    return HELLO[max("ECNO", key=lambda x: (t[x], x))][k % 2].format(n=D.S[i]["name"].split(" ")[0])


def onboard(D, new):
    """온보딩. 첫날 오후에 회사를 배우고, 둘째 날 실제 원장으로 연습하고, 첫 주가 끝나는 날 HR이 안부를 묻는다."""
    import needs
    import society
    S, iso = D.S, D.day.isoformat()
    H = [(h["start"], h["id"]) for h in read_json(COMPANY / "hires.json") or []] + [(m["date"], m["to"]) for m in people.ledger() if m["kind"] == "채용" and m.get("to")]
    ago = lambda n: [i for s, i in H if i in S and not S[i].get("branch") and s < iso and needs.workday(dt.date.fromisoformat(s), n) == D.day]
    for T, m0, title, L in (([i for i in new if not S[i].get("branch")], 13 * 60 + 40, "온보딩 첫날: 회사가 일하는 법",
                             [["A", "환영합니다. 오늘은 외울 것이 없습니다. 이 회사가 하지 않는 일 세 가지만 기억하시면 됩니다."], ["A", "없는 기록을 만들지 않고, 지난 예측을 고치지 않고, 모르는 것을 안다고 하지 않습니다."], ["0", "틀렸을 때는 어떻게 하나요?"],
                              ["A", "틀렸다고 적고 이유를 붙입니다. 여기서는 그게 제일 잘한 일입니다."], ["1", "처음 한 달은 누구에게 물어보면 됩니까?"], ["A", "사수에게 먼저 묻고, 사수에게 묻기 어려운 건 HR로 오세요. 그럴 때가 꼭 있습니다."]]),
                            (ago(1), 11 * 60, "온보딩 둘째 날: 예측 원장 읽기",
                             [["A", "오늘은 실제 원장을 펴 놓고 읽어 보겠습니다. 숫자보다 날짜부터 보세요."], ["0", "목표가에서 멀리 빗나간 날도 그대로 남아 있네요."], ["A", "그 줄이 제일 좋은 교재입니다. 왜 빗나갔을지 한 문장씩 적어 볼까요?"], ["1", "원인을 적으려니 추측이 섞입니다."], ["A", "그럼 추측이라고 적으시면 됩니다. 구분하는 것이 오늘의 숙제입니다."]])):
        rooms, hosts = ["edu_room", "f3_meeting", "f4_meeting", "f5_meeting"], [h for h in ("hr_2", "hr_3", "hr_1", "hr_4", "hr_5") if h in S]
        groups, done = [T[k:k + 18] for k in range(0, len(T), 18)], 0
        for k, G in enumerate(groups):
            spot = next(((m, rm, h) for m in (m0, m0 + 45, m0 + 90, m0 + 135) for rm in rooms if not society.room_busy(D, rm, m, 40) for h in hosts if D.free(h, m, m + 40)), None)
            if not spot:
                continue
            m, rm, h = spot
            G = [i for i in G if D.free(i, m, m + 40)]
            if len(G) < 2:
                continue
            D.add(m, "meeting", h, rm, L[0][1], dur=40, with_=G, title=title, kind="교육", dlg=L)
            D.trainings.append({"t": f"{iso}T{m // 60:02d}:{m % 60:02d}+09:00", "title": title, "kind": "온보딩", "target": f"새 동료 {len(G)}명", "lecturer": S[h]["title"], "n": len(G), "room": "2F 교육실" if rm == "edu_room" else "회의실"})
            done += len(G)
            came = getattr(D, "_class", {})
            came.setdefault((title, h), []).extend(G)
            D._class = came
            for i in G:
                D.A[i]["stress"] = max(0, D.A[i]["stress"] - .03)
        if done:
            D.say(m0, "교육", f"HR이 새 동료 {done}명과 '{title}'을 했다.", [h for h in hosts[:2]] + T[:3])
    for (title, h), G in getattr(D, "_class", {}).items():
        import learn
        learn.teach(D, title, h, G, f"{iso}T14:30+09:00")
    week = ago(4)
    for k, i in enumerate(week[:8]):  # 첫 주의 안부: 사람마다 답이 다르다
        ask = next((h for h in ("hr_5", "hr_4") if h in S), None)
        t = D.tr[i]
        re_ = "정신없이 지나갔는데 생각보다 재밌었어요!" if t["E"] > .6 else "아직 용어가 낯섭니다. 모르는 말을 표로 모으고 있습니다." if t["C"] > .6 else "괜찮습니다. 점심은 아직 조금 어색합니다." if t["E"] < .4 else "옆자리 분이 많이 도와주셨어요."
        if ask:
            D.dm(15 * 60 + k * 4, ask, i, [(ask, "첫 주 어떠셨어요? 불편한 것 하나만 꼽아 주세요."), (i, re_), (ask, "말씀해 주셔서 고마워요. 다음 주에 한 번 더 여쭤볼게요.")])
    if week:
        D.say(15 * 60, "인사", f"HR이 입사 첫 주를 마친 {len(week)}명에게 안부를 물었다.", week[:4])


def welcome(D, new):
    """입사 첫날. HR이 팀별로 데리고 다니며 인사를 시키고, 오후에 환영식을 연다."""
    S, r = D.S, rng("welcome", D.day.isoformat())
    teams = {}
    for i in new:
        teams.setdefault(S[i]["room"], []).append(i)
    guides = [g for g in ("hr_5", "hr_4", "hr_3", "hr_2", "hr_1") if g in S]
    clock = {g: 9 * 60 + 40 for g in guides}
    for room, T in sorted(teams.items(), key=lambda kv: -len(kv[1])):
        g = min(guides, key=clock.get)
        first = T[0]
        kin = sorted({x for i in T for x in S[i]["rel"]["collab"] + [S[i]["rel"]["mentor"]] if x in S and x not in T})
        stops = [x for x in dict.fromkeys([S[first]["rel"]["mentor"], *kin, "cio" if family(S[first]) == "리서치" else "vc", "comp_1", "records_0", "admin_0"]) if x in S and x not in T and x != g and not S[x].get("branch")][:4]
        seen = []
        for x in stops:  # 부서마다 몇 분씩 들러 인사한다
            m = clock[g]
            while m < 12 * 60 and not (D.free(x, m, m + 5) and D.free(g, m, m + 5)):
                m += 5
            if m >= 12 * 60:
                break
            who = T[len(seen) % min(5, len(T))]
            hi = r.choice(["어서 오세요. 기다리고 있었습니다.", "반갑습니다. 첫 주는 질문만 하셔도 됩니다.", "드디어 오셨네요. 자리는 마음에 드세요?", "잘 오셨습니다. 막히면 저한테 먼저 물어보세요."])
            say = {"comp_1": "원고는 마지막에 제가 봅니다. 출처만 꼭 달아 주세요.", "records_0": "지난 리포트와 회의록은 여기 다 있습니다. 편하게 오세요.", "admin_0": "장비나 비품은 저에게 말씀하시면 됩니다."}.get(x, hi)
            D.add(m, "tour", g, x, f"새로 온 {S[who]['title']} 인사시켜 드립니다.", dur=5, with_=T[:5], tag="입사 인사",
                  dlg=[["A", ("넵, " if g == "hr_5" else "") + f"오늘 입사한 {S[first]['title']}{' 외 ' + str(len(T) - 1) + '명' if len(T) > 1 else ''}입니다."], ["B", say], [str(T.index(who)), hello(D, who, len(seen))]])
            for i in T[:5]:
                D.soc.bump(D.st, i, x, aff=2, why="입사 인사", day=D.day)
            clock[g] = m + 8
            seen.append(x)
        if seen:
            D.say(clock[g] - 8, "인사", f"[입사 첫날] {josa(nm(S[g]), '이', '가')} {S[first]['dept']} 새 직원 {len(T)}명을 데리고 {', '.join(nm(S[x]) for x in seen)}에게 인사를 다녔다.", [g] + T[:3])
    m = 16 * 60 + 30  # 환영식: 많으면 홀에서, 적으면 1층 카페에서 다과로
    if len(new) >= 6:
        host, top = "hr_0", next((x for x in ("chairman", "vc") if x in S and D.free(x, m, m + 20)), None)
        stage = sorted((i for i in new if D.free(i, m, m + 20)), key=lambda i: -S[i]["power"])[:4 - bool(top)]
        up = ([top] if top else []) + stage
        crowd = [i for i in new if i not in up and D.free(i, m, m + 20)] + [i for i in sorted(S, key=lambda i: -S[i]["power"]) if i not in new and i not in (host, top) and not S[i].get("branch") and D.free(i, m, m + 20)][:24]
        if stage and D.free(host, m, m + 20):
            L = [["A", f"오늘 새 동료 {len(new)}명이 함께하게 됐습니다. 큰 박수로 맞아 주십시오."], ["*", "환영합니다!"]] + ([["0", "여러분을 뽑은 이유는 하나입니다. 모르는 것을 모른다고 말한 사람들이기 때문입니다."]] if top else [])
            L += [[str(k), hello(D, i, k)] for k, i in enumerate(up) if i != top] + [["A", "다과를 준비했습니다. 오늘은 일 얘기 말고 이름 외우기입니다."], ["*", "반갑습니다!"]]
            D.add(m, "ceremony", host, "event_hall", L[0][1], dur=20, with_=up + crowd, title="새 동료 환영식", dlg=L, winners=len(up))
            D.say(m, "행사", f"11F AURUM 홀에서 새 동료 {len(new)}명의 환영식이 열렸다. {len(crowd)}명이 자리를 채웠다.", [host] + up)
            D.notices.append({"t": f"{D.day.isoformat()}T09:30+09:00", "cat": "행사", "title": f"[행사] 새 동료 {len(new)}명 환영식", "body": "오늘 16:30 11F AURUM 홀. 다과가 있습니다. 바쁘지 않은 분은 얼굴을 보러 와 주세요."})
            for i in new:
                D.A[i]["mood"] = min(1, D.A[i]["mood"] + .06)
    else:
        for room, T in teams.items():
            mates = [x for x in S if S[x]["room"] == room and x not in T and D.free(x, m, m + 15)][:4]
            g = next((g for g in ("hr_5", "hr_4") if g in S and D.free(g, m, m + 15)), None)
            if mates and g and D.free(T[0], m, m + 15):
                D.add(m, "coffee", g, "lobby_cafe", "케이크는 제가 준비했어요.", dur=15, with_=T[:2] + mates, topic="환영", tag="환영 다과",
                      dlg=[["0", "혹시... 케이크 괜찮으세요? 환영의 뜻이에요."], ["1", hello(D, T[0])], [str(min(len(T), 2) + 1), "잘 오셨어요. 이제 커피 내기에 한 명 늘었네요."]])
                D.say(m, "행사", f"{josa(nm(S[T[0]]), '을', '를')} 맞아 팀 동료 {len(mates)}명이 1층 카페에서 환영 다과를 했다.", [g, T[0]] + mates[:2])
                m += 20


def arrivals(D):
    """시행일: 새 자리에 온 사람을 맞는다. 면접일: 후임을 뽑는다."""
    S, iso, M = D.S, D.day.isoformat(), people.ledger()
    came = [m for m in M if m["date"] == iso and m.get("to") in S]
    new = [h["id"] for h in read_json(COMPANY / "hires.json") or [] if h["start"] == iso and h["id"] in S] + [m["to"] for m in came if m["kind"] == "채용"]
    if new and D.wd < 5:
        welcome(D, new)
    if D.wd < 5:
        onboard(D, new)
    for k, m in enumerate(came[:10]):
        i, t = m["to"], 9 * 60 + 5 + k * 6
        boss = S[i]["rel"]["mentor"]
        if m["kind"] == "채용":
            hi, re = "오늘부터 함께 일하게 됐습니다. 잘 부탁드립니다.", "반갑습니다. 오전에는 자료 위치부터 알려 드릴게요."
        elif m["kind"] == "승진":
            hi, re = "맡겨 주신 자리, 잘 해내 보겠습니다.", "하던 대로만 하시면 됩니다. 막히면 바로 말씀하세요."
        else:
            hi, re = f"{m['from_title']} 일을 하다 왔습니다. 이 팀 일은 처음부터 배우겠습니다.", "그 팀에서 본 눈이 여기서 도움이 될 겁니다."
        if boss in S and D.free(i, t, t + 6) and D.free(boss, t, t + 6):
            D.add(t, "consult", i, boss, "첫인사", dur=6, tag="첫 출근" if m["kind"] == "채용" else "자리 이동", dlg=[["A", hi], ["B", re]])
            D.soc.bump(D.st, i, boss, aff=3, why="첫인사", day=D.day)
        D.say(t, "인사", f"[인사 시행] {S[i]['name']}, {m['to_title']} 자리에서 일을 시작했다 ({m['kind']}).", [i])
    for m in M:
        if m.get("interview") == iso and m["to"] in S:
            import society
            s = S[m["to"]]
            society.recruit(D, 10 * 60, s["rel"]["mentor"] if s["rel"]["mentor"] in S else "hr_3", [{"id": m["pid"], "where": m["to_title"] + " 후임", "dept": s["dept"], "start": m["date"]}], rid=f"{iso}-{m['to']}")
            D.notices.append({"t": f"{iso}T11:20+09:00", "cat": "인사", "title": f"[인사] {m['to_title']} 후임 결정", "body": f"서류 심사와 두 차례 면접을 거쳐 CPO가 결재했다. 입사는 {m['date']}.", **({"rec": [f"{iso}-{m['to']}"]} if f"{iso}-{m['to']}" in getattr(D, "recs", ()) else {})})
