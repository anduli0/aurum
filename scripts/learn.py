"""교육이 실제로 남기는 것. 배운 사람은 상사에게 가기 전에 스스로 점검해 더 나은 자료를 들고 가고(work.submit), 에이전트는 배운 내용을 brief 로 받아 글에 쓴다.

- 얼마나 남는지는 사람마다 다르다: 새로운 것을 반기고 성실하고 덜 지친 사람일수록 많이 남고, 전혀 와닿지 않는 사람도 있다. 쓰지 않으면 조금씩 잊는다.
- 교육을 마치면 온 사람 모두에게 설문을 받는다. 점수와 좋았던 것, 고칠 것을 적는다. 직원 에이전트가 직접 쓴 답이 먼저다(결정의 survey).
- 교육 담당은 다음 날 CPO와 설문을 읽고 가장 많이 나온 지적 하나를 골라 다음 교육을 준비한다. 고칠수록 교육의 질이 오른다.
- 달마다 HR 안에서 교육을 평가한다: 설문 점수와, 배운 사람의 보고 통과율이 배우지 않은 사람보다 나아졌는지. 결과는 담당자의 평판에 남는다."""
import datetime as dt

import remarks
from common import rng

# 주제: (이름, 핵심 두 줄). 제목에 든 말로 찾는다
TOPIC = [("구간", "확률 읽기", "목표가를 적을 때 그 ±10% 안에서 끝날 확률을 함께 적는다. 한 번 빗나간 것과 산식이 틀린 것을 나눈다."),
         ("출처", "근거 적기", "숫자마다 낸 곳과 기준일을 붙인다. 두 곳의 숫자가 다르면 원문을 본다."),
         ("결론", "짧게 쓰기", "결론, 근거 하나, 틀릴 조건의 차례로 쓴다. 지워도 뜻이 남는 문장은 지운다."),
         ("수정치", "지표 다루기", "발표치와 수정치를 나눠 적는다. 지난달 숫자가 바뀌었는지부터 본다."),
         ("공급망", "공급망 읽기", "설계, 제조, 포장 가운데 어디가 막혔는지 가른다. 재고가 느는 쪽이 먼저 약해진다."),
         ("임상", "임상 읽기", "단계마다 성공하는 비율이 다르다. 발표 전 기대가 값에 들어 있는지 본다."),
         ("반려", "스스로 점검하기", "내기 전에 숫자, 기준일, 틀릴 조건 세 가지를 소리 내어 확인한다."),
         ("온보딩", "일하는 법", "모르는 것은 모른다고 적는다. 지난 예측은 고치지 않고 이유를 붙인다.")]
FIX = {"꼼꼼": ("자료", "자료를 전날 미리 받아 보고 싶습니다."), "직설": ("길이", "절반으로 줄여도 될 내용이었습니다."), "유쾌": ("실습", "듣기만 하니 졸렸습니다. 직접 해 보는 시간이 있으면 좋겠어요."), "조용": ("속도", "조금 빨라서 따라 적기 어려웠습니다."), "따뜻": ("사례", "우리 팀에서 실제로 있었던 사례가 더 있으면 좋겠습니다.")}
CURE = {"자료": "교육 자료를 전날 오후에 미리 보내겠습니다", "길이": "설명을 줄이고 서른 분 안에 마치겠습니다", "실습": "설명을 줄이고 직접 해 보는 시간을 넣겠습니다", "속도": "단원마다 질문 시간을 두고 천천히 가겠습니다", "사례": "지난달 실제로 반려된 보고를 사례로 쓰겠습니다"}
GOOD = ["{p} 이 한 줄은 바로 써먹었습니다.", "내 보고서에 대 보니 고칠 곳이 두 군데 보였습니다.", "왜 그래야 하는지 알고 나니 외울 필요가 없었습니다.", "다른 팀이 어떻게 하는지 들은 것이 가장 좋았습니다."]


def topic(title):
    return next(((n, p) for w, n, p in TOPIC if w in title), None)


def book(D):
    """교육 장부: {"q": 강사·담당의 교육 솜씨, "ask": 아직 읽지 않은 설문, "fixed": 고친 것, "hist": 지난 설문 점수}"""
    return D.st.setdefault("edu", {"q": {}, "ask": [], "fixed": [], "hist": []})


def teach(D, title, lect, att, t):
    """교육 한 번. 사람마다 남는 만큼 익히고 설문에 답한다. lect: 사내 강사의 id 또는 외부 강사를 적은 글"""
    hit = topic(title)
    if not hit or not att:
        return
    (name, point), B, S = hit, book(D), D.S
    own = lect if lect in S else None
    host = "hr_2" if "hr_2" in S else own  # 외부 강사를 부른 교육도 HR 교육 담당이 꾸린다
    q = (B["q"].get(own, .5) if own else .7) * .5 + B["q"].get(host, .5) * .5
    score, good, fix = [], [], []
    for i in att:
        A, r, T = D.A[i], rng("edu", D.day.isoformat(), title, i), D.tr[i]
        have = A.setdefault("skill", {})
        cur = have.get(name, 0)
        gain = q * (.08 + .22 * T["O"] + .14 * T["C"]) * (1 - .6 * A["stress"]) * (1 - cur)
        if T["O"] < .4 and r.random() < .5 or A["stress"] > .7:  # 전혀 와닿지 않은 사람
            gain = 0
        if gain:
            have[name] = round(min(.95, cur + gain), 3)
        said = (D.ai.get(i) or {}).get("survey")
        k = remarks.temper(S[i])
        pt = said["score"] if said else max(1, min(5, round(2.1 + 1.9 * q + 5 * gain - (.5 if T["A"] < .4 else 0) + r.gauss(0, .5))))
        score.append(pt)
        if said and said.get("good") or pt >= 4 and r.random() < .4:
            good.append((i, said["good"] if said and said.get("good") else r.choice(GOOD).replace("{p}", f"'{point.split('. ')[0].rstrip('.')}'.")))
        if said and said.get("fix") or pt <= 3 or r.random() < .25:
            cat, x = FIX[k]
            if said and said.get("fix"):
                fix.append((next((c for c in CURE if c in said["fix"]), cat), said["fix"]))
            elif cat not in B["fixed"][-3:] or r.random() < .3:  # 고친 것은 덜 나온다
                fix.append((cat, x))
    B["ask"].append({"date": D.day.isoformat(), "t": t, "title": title, "name": name, "lect": own, "host": host, "n": len(att), "score": score, "good": [x for _, x in good[:3]], "fix": fix[:12], "none": sum(D.A[i].get("skill", {}).get(name, 0) == 0 for i in att)})


def ready(D, a):
    """0~0.6: 보고하러 가기 전에 스스로 점검할 줄 아는 정도."""
    v = D.A[a].get("skill") or {}
    use = [v.get(k, 0) for k in ("스스로 점검하기", "근거 적기", "짧게 쓰기", "확률 읽기", "일하는 법")]
    return min(.6, max(use, default=0) * .7 + sum(use) * .08)


def review(D):
    """다음 근무일 아침: 교육 담당이 설문을 읽고 고칠 것 하나를 정한다. 결과는 모두에게 공개한다."""
    S, B = D.S, book(D)
    for i in D.A:  # 쓰지 않으면 잊는다 (한 달에 2할쯤)
        for k in D.A[i].get("skill") or {}:
            D.A[i]["skill"][k] = round(D.A[i]["skill"][k] * .99, 3)
    old, late = [x for x in B["ask"] if x["date"] < D.day.isoformat()], []
    for x in old:  # 여러 반으로 나눠 연 같은 교육은 한데 모아 읽는다
        y = next((y for y in late if (y["date"], y["title"]) == (x["date"], x["title"])), None)
        if y:
            y["n"], y["none"], y["score"], y["good"], y["fix"] = y["n"] + x["n"], y["none"] + x["none"], y["score"] + x["score"], y["good"] + x["good"], y["fix"] + x["fix"]
            y["with"] = y.get("with", []) + [x["lect"]]
        else:
            late.append(dict(x))
    for n, x in enumerate(late):
        m, avg, host = 10 * 60 + 10 + n * 25, sum(x["score"]) / len(x["score"]), x["host"]
        cats = [c for c, _ in x["fix"]]
        top = max(dict.fromkeys(cats), key=cats.count) if cats else None
        for who in {x["lect"], host, *x.get("with", [])} - {None}:
            up = .02 + .03 * D.tr[who]["C"] if who in D.tr else .02
            B["q"][who] = round(min(.95, B["q"].get(who, .5) + (up if top else up * .4)), 3)
        if top:
            B["fixed"] = (B["fixed"] + [top])[-8:]
        B["hist"] = (B["hist"] + [{"date": x["date"], "title": x["title"], "avg": round(avg, 2), "n": x["n"], "host": host, "none": x["none"]}])[-60:]
        if host in S and "hr_0" in S:
            L = [(host, f"{int(x['date'][5:7])}월 {int(x['date'][8:])}일 '{x['title']}' 설문입니다. {x['n']}명이 답했고 5점 만점에 {avg:.1f}점입니다."), ("hr_0", "가장 많이 나온 말은 무엇입니까?")]
            L += [(host, f"'{next(t for c, t in x['fix'] if c == top)}'입니다. 다음에는 {CURE[top]}."), ("hr_0", "그것 하나만 확실히 고칩시다.")] if top else [(host, "고칠 점은 거의 없었습니다. 같은 방식으로 가겠습니다."), ("hr_0", "점수가 좋을 때 준비를 더 하십시오.")]
            D.dm(m, host, "hr_0", L)
            if D.free(host, 14 * 60 + n * 45, 14 * 60 + 40 + n * 45):
                D.add(14 * 60 + n * 45, "work_start", host, None, f"다음 교육을 준비합니다. {CURE[top]}." if top else "다음 교육의 예제를 고릅니다.", dur=40, tag="교육 준비")
        D.notices.append({"t": f"{D.day.isoformat()}T{(m + 30) // 60:02d}:{(m + 30) % 60:02d}+09:00", "cat": "교육", "title": f"[교육 설문] {x['title']}, 5점 만점에 {avg:.1f}점", "by": S[host]["title"] if host in S else "",
                          "body": f"{x['n']}명이 답했습니다." + (f" 이번 교육이 와닿지 않았다고 한 사람이 {x['none']}명 있습니다." if x["none"] else "") + (f" 다음 교육에서는 {CURE[top]}." if top else " 고칠 점은 거의 나오지 않았습니다."),
                          "table": {"head": ["항목", "답"], "rows": [["점수", " · ".join(f"{s}점 {x['score'].count(s)}명" for s in (5, 4, 3, 2, 1) if x["score"].count(s))]] + [["좋았던 것", g] for g in x["good"][:2]] + [["고칠 것", f"{next(t for c, t in x['fix'] if c == k)} ({cats.count(k)}명)"] for k in sorted(set(cats), key=lambda k: -cats.count(k))[:3]]}})
        D.say(m, "교육", f"HR이 '{x['title']}' 설문을 읽었다. 5점 만점에 {avg:.1f}점." + (f" 가장 많은 지적은 '{top}'이라 다음 교육부터 고친다." if top else ""), [i for i in (host, "hr_0") if i in S])
    B["ask"] = [x for x in B["ask"] if x not in old]


def effect(D):
    """(배운 사람의 통과율, 배우지 않은 사람의 통과율, 배운 사람 수). 보고가 세 건은 있는 사람만 센다."""
    f = lambda L: sum(D.A[i]["ok"] for i in L) / max(1, sum(D.A[i]["ok"] + D.A[i]["no"] for i in L)) * 100
    L = [i for i in D.A if i in D.S and D.A[i]["ok"] + D.A[i]["no"] >= 3]
    yes = [i for i in L if max((D.A[i].get("skill") or {}).values(), default=0) >= .15]
    no = [i for i in L if i not in yes]
    return (f(yes), f(no), len(yes)) if len(yes) >= 5 and len(no) >= 5 else None


def monthly(D, room_busy):
    """마지막 목요일: HR 안에서 교육을 평가한다. 담당자의 평판과 마음에 남는다."""
    S, B = D.S, book(D)
    last = D.wd == 3 and (D.day + dt.timedelta(days=7)).month != D.day.month
    H = [x for x in B["hist"] if x["date"][:7] == D.day.isoformat()[:7]]
    who = [i for i in ("hr_0", "hr_2", "hr_1", "hr_3", "hr_4", "hr_5") if i in S]
    if not last or not H or len(who) < 3:
        return
    m = next((m for m in (660, 690, 840, 870, 900) if D.free("hr_0", m, m + 30) and D.free(H[-1]["host"], m, m + 30) and not room_busy(D, "edu_room", m, 30)), None)
    if not m:
        return
    avg, E = sum(x["avg"] * x["n"] for x in H) / sum(x["n"] for x in H), effect(D)
    gap = E[0] - E[1] if E else 0
    g = "A" if avg >= 3.9 and gap >= 0 else "C" if avg < 3.1 or gap < -8 else "B"
    fact = f"이달 교육 {len(H)}번에 평균 {avg:.1f}점입니다." + (f" 배운 {E[2]}명의 보고 통과율은 {E[0]:.0f}%, 배우지 않은 사람은 {E[1]:.0f}%입니다." if E else " 통과율을 견줄 만큼 보고가 쌓이지 않았습니다.")
    host = H[-1]["host"]
    L = [["A", "이달 교육을 평가하겠습니다. 점수보다 일이 달라졌는지를 봅시다."], ["host", fact],
         ["1", "통과율에는 원래 잘하던 사람이 교육에 많이 온 몫도 섞여 있습니다. 그대로 효과라고 적지는 맙시다."] if E else ["1", "다음 달에는 교육 앞뒤로 같은 사람을 견줘 봅시다."],
         ["A", {"A": "설문에서 나온 지적을 다음 교육에서 바로 고친 점을 높게 봅니다.", "B": "무난합니다. 지적이 되풀이되지 않는지 다음 달에 다시 보겠습니다.", "C": "이대로는 안 됩니다. 다음 달은 횟수를 줄이고 한 번을 제대로 준비합시다."}[g]]]
    att = sorted((i for i in who[1:] if i == host or D.free(i, m, m + 30)), key=lambda i: i != host) or [host]  # 담당자가 먼저 말한다
    L = [["0" if w == "host" else w, x] for w, x in L]
    D.add(m, "meeting", "hr_0", "edu_room", L[0][1], dur=30, with_=att, title="HR 교육 평가 회의", kind="정기", dlg=[x for x in L if x[0] == "A" or int(x[0]) < len(att)])
    if host in D.A:
        D.A[host]["rep"] = max(0, min(99, D.A[host]["rep"] + {"A": 3, "B": .5, "C": -2}[g]))
        D.A[host]["mood"] = max(0, min(1, D.A[host]["mood"] + {"A": .08, "B": .01, "C": -.08}[g]))
        if g == "C":  # 꾸지람을 들은 만큼 준비를 더 한다
            B["q"][host] = round(min(.95, B["q"].get(host, .5) + .08), 3)
    D.notices.append({"t": f"{D.day.isoformat()}T{(m + 45) // 60:02d}:{(m + 45) % 60:02d}+09:00", "cat": "교육", "title": f"[HR] {D.day.month}월 교육 성과 평가 {g}", "body": fact + " 통과율에는 원래 잘하던 사람의 몫이 섞여 있어 교육의 효과로 단정하지 않습니다.",
                      "table": {"head": ["교육", "점수", "온 사람"], "rows": [[x["title"], f"{x['avg']:.1f}", f"{x['n']}명"] for x in H[-8:]]}})
    D.say(m, "교육", f"HR이 이달 교육을 스스로 평가했다. {g}등급. {fact}", who[:3])


def brief(D_st, i, A):
    """직원 에이전트에게 주는 것: 익힌 것과 그 핵심."""
    v = (A or {}).get("skill") or {}
    return [f"{k}({round(x * 100)}%): {next(p for _, n, p in TOPIC if n == k)}" for k, x in sorted(v.items(), key=lambda kv: -kv[1])[:3] if x >= .05]
