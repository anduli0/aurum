"""공사. 회사에는 장비도 인부도 없다. 건물관리본부가 외부 업체와 계약해 맡기고, 현장 확인부터 준공 검사까지 감독한다 (오너 지시 2027-01-02).

- 왜 하는가: HR의 팀 개편(가벽), 간부회의가 정한 새 팀의 방, 사람이 몰리는 탕비실(실제 기록에서 잰 것), 자리가 빽빽한 방, 직원 에이전트의 요청(결정의 works), 본부의 점검. 필요가 없으면 아무 공사도 하지 않는다.
- 누구에게 맡기나: 작은 공사는 수의계약, 보통 공사는 지명경쟁입찰, 층을 올리는 큰 공사는 간부회의 의결 뒤 공개경쟁입찰을 기본으로 한다. 급하거나 본부장의 성격이 다르면 방식도 달라지고, 그 까닭을 남긴다.
- 어떻게 고르나: 값, 공기, 지난 준공 점수. 무엇을 무겁게 볼지는 본부장의 성격이 정한다. 준공 점수는 쌓여 다음 선정에 쓰인다.
- 공사가 끝나면 정말 바뀐다: 방과 층은 company/rooms.json 에 적히고 company.build() 가 층을 다시 놓는다. 끝나기 전에는 바뀌지 않는다.
업체의 이름과 금액은 시뮬레이션이다(실제 회사가 아니다).
기록: data/works/ledger.json"""
import copy
import datetime as dt

from chatter import josa
from common import API, COMPANY, DATA, now_kst, read_json, rng, write_json

PATH, ROOMS = DATA / "works" / "ledger.json", COMPANY / "rooms.json"
T0, MAX_ON, W = 10 * 60, 3, 1300
# 공사: (업종, 어림값 만 원, 걸리는 근무일, 크기)
KIND = {"가벽 설치": ("실내", 900, 1, "작은 공사"), "가벽 철거": ("실내", 400, 1, "작은 공사"), "시설 보수": ("실내", 1200, 1, "작은 공사"), "방 확장": ("실내", 5200, 2, "보통 공사"), "방 신설": ("실내", 7800, 3, "보통 공사"),
        "층 증축": ("구조", 148000, 20, "큰 공사"), "옥상정원": ("조경", 32000, 3, "보통 공사")}
# 외부 업체 (업종, 이름, 바탕 실력 0~1. 실력은 회사가 모르고 준공 점수로만 알게 된다)
FIRMS = [("실내", "너울목 실내공사", .8), ("실내", "돌마루 칸막이", .62), ("실내", "새녘뜰 인테리어", .72), ("실내", "가람솔 마감공사", .5), ("구조", "온채벼리 건설", .78), ("구조", "한들마루 구조", .7), ("구조", "두레벌 종합공사", .55), ("구조", "해오름터 건설", .66),
         ("조경", "푸른결 조경", .82), ("조경", "솔숲뜰 조경", .7), ("조경", "물빛누리 정원공사", .6)]
CAREFUL, BOLD, WARM = {"원칙주의", "꼼꼼함", "완벽주의", "신중함", "모범생"}, {"대담함", "경쟁적", "승부욕 강함", "열정적", "자유분방"}, {"다정함", "사교적", "의리파", "낙천적"}
MORE = [("15F", "새 업무층", "자리가 모자라 올린 층"), ("14F", "새 업무층", "자리가 모자라 올린 층")]  # 본관에 올릴 수 있는 층 (뒤에서부터 쓴다)


def ledger():
    return read_json(PATH) or []


def rooms():
    return read_json(ROOMS) or {}


def team(S):
    return [i for i in S if S[i]["dept"] == "건물관리"]


def won(v):
    """만 원 → 5,200만 원, 14억 8,000만 원"""
    a, b = divmod(int(v), 10000)
    return (f"{a}억" + (f" {b:,}만" if b else "") if a else f"{b:,}만") + " 원"


def _flat(X=None):
    import company
    return {r[1]: (f[0], r) for f in company.plan_floors(rooms() if X is None else X) for r in f[3]}


def applied(X, op):
    """공사가 끝난 모습의 방 기록 (원본은 그대로 둔다)."""
    X = copy.deepcopy(X)
    if op["do"] == "wall":
        X["_walls"] = sorted({*X.get("_walls", []), op["room"]})
    elif op["do"] == "unwall":
        X["_walls"] = [r for r in X.get("_walls", []) if r != op["room"]]
    elif op["do"] == "widen":
        X.setdefault("_w", {})[op["room"]] = op["w"]
    elif op["do"] == "room":
        X.setdefault(op["floor"], []).append([op["row"], op["room"], op["name"], op["type"], op["w"]])
    elif op["do"] == "floor":
        X.setdefault("_floors", []).append([op["floor"], op["name"], op["desc"]])
        X[op["floor"]] = op["rooms"]
    return X


def coming(L=None):
    """진행 중인 공사까지 끝난 모습의 방 기록. 같은 벽을 두 번 쓰지 않게 새 공사는 이것을 보고 정한다."""
    X = rooms()
    for p in ledger() if L is None else L:
        if not p.get("done") and p["op"]["do"] != "none":
            X = applied(X, p["op"])
    return X


def fits(op, X=None):
    """도면에 정말 들어가는가. 가로와 세로 배치를 모두 미리 놓아 본다."""
    import company
    by = {s["id"]: copy.deepcopy(s) for s in read_json(COMPANY / "roster.json")["staff"]}
    X = coming() if X is None else X
    if op["do"] == "room" and op["room"] in _flat(X) or op["do"] == "floor" and any(f[0] == op["floor"] for f in company.plan_floors(X)):
        return False
    X = applied(X, op)
    try:
        return bool(company.layout(by, X)) and bool(company.layout_portrait(by, X))
    except (AssertionError, KeyError, ValueError, IndexError, ZeroDivisionError):
        return False


def spare(X=None):
    """{(층, 줄): 남은 폭}"""
    import company
    out = {}
    for fid, _, _, rs in company.plan_floors(coming() if X is None else X):
        for row in ("top", "bot"):
            out[(fid, row)] = W - 10 - company.X0 - sum(r[4] + 10 for r in rs if r[0] == row) - (168 if row == "bot" and fid != "RF" else 0)
    return out


def room_op(rid, name, typ, w, near=None):
    """새 방을 낼 자리. 가까운 층부터 찾고, 없으면 층을 올린다."""
    import company
    num = lambda f: int(f.rstrip("F")) if f.rstrip("F").isdigit() else 4
    free, base = spare(), num(near) if near else 8
    for (fid, row), v in sorted(free.items(), key=lambda kv: (abs(num(kv[0][0]) - base) if kv[0][0][0] not in "ALSPNFHTMD" or kv[0][0] == "F" else 99, kv[0])):
        if v >= w and fid not in ("RF", "PH", "13F", "11F", "1F", "B1") and not fid.startswith("A") and not any(b[0] == fid for b in company.BRANCHES):
            op = {"do": "room", "floor": fid, "row": row, "room": rid, "name": name, "type": typ, "w": w}
            if fits(op):
                return op
    have = {f[0] for f in company.plan_floors(coming())}
    nf = next((f for f in reversed(MORE) if f[0] not in have), None)
    return {"do": "floor", "floor": nf[0], "name": nf[1], "desc": nf[2], "rooms": [["top", rid, name, typ, w], ["bot", f"n{nf[0].lower()}_meeting", "회의실", "meeting", 320], ["bot", f"n{nf[0].lower()}_pantry", "탕비실", "pantry", 240]]} if nf else None


# ---------- 필요를 본다 ----------
def crowd(day, n=5):
    """{탕비실이나 카페: [(날짜, 한때 가장 많던 사람)]} 지난 근무일의 실제 사내 기록에서 잰다."""
    out, d = {}, day
    F = {r["id"]: r for f in (read_json(COMPANY / "floors.json") or {"floors": []})["floors"] for r in f["rooms"] if r["type"] in ("pantry", "cafe")}
    while n:
        d -= dt.timedelta(days=1)
        if (day - d).days > 12:
            break
        if d.weekday() >= 5:
            continue
        n -= 1
        use = {}
        for e in (read_json(DATA / "events" / f"{d.isoformat()}.json") or {}).get("demo", []):
            if e.get("target") in F:
                m = int(e["t"][11:13]) * 60 + int(e["t"][14:16])
                use.setdefault(e["target"], []).append((m, m + (e.get("dur") or 3), 1 + len(e.get("with_") or e.get("with") or [])))
        for r, L in use.items():
            out.setdefault(r, []).append((d.isoformat(), max(sum(k for a, b, k in L if a <= x < b) for x, _, _ in L)))
    return out


def needs(D, L):
    """지금 공사가 필요한 것들. 앞에 있는 것부터 한다. [{kind, room, op, name, why, who, via}]"""
    import people
    S, X, out = D.S, coming(L), []
    busy = {p["room"] for p in L if not p.get("done")}
    recent = {p["room"] for p in L if (D.day - dt.date.fromisoformat(p["decided"])).days < 60}
    lead, flat = team(S)[0], _flat(X)
    F = {r["id"]: r for f in read_json(COMPANY / "floors.json")["floors"] for r in f["rooms"]}
    asked = lambda rid: rid in busy or rid in recent
    split, _ = people.teams(D.day + dt.timedelta(days=14))
    for rid, T in split.items():
        if rid in flat and rid not in X.get("_walls", []) and rid not in busy and len(T) > 1:
            out.append({"kind": "가벽 설치", "room": rid, "op": {"do": "wall", "room": rid}, "name": f"{flat[rid][1][2]} 가벽 설치", "why": f"{' / '.join(t['name'] for t in T)}으로 나뉘어 서로의 회의와 통화가 섞이지 않게 칸막이가 필요하다", "who": "hr_3", "via": "HR의 팀 분리"})
    for rid in X.get("_walls", []):
        if rid not in split and rid not in busy and rid in flat:
            out.append({"kind": "가벽 철거", "room": rid, "op": {"do": "unwall", "room": rid}, "name": f"{flat[rid][1][2]} 가벽 철거", "why": "두 팀이 다시 한 팀이 되어 칸막이가 필요 없어졌다", "who": "hr_3", "via": "HR의 팀 통합"})
    for r in read_json(DATA / "society" / "reforms.json") or []:  # 간부회의가 의결한 새 팀의 방
        if r["kind"] == "팀 신설" and r.get("ok") and r["room"] not in flat and r["room"] not in busy:
            op = room_op(r["room"], r["name"], "team", 250, r.get("near"))
            if op:
                out.append({"kind": "층 증축" if op["do"] == "floor" else "방 신설", "room": r["room"], "op": op, "name": f"{r['name']} 방 신설" if op["do"] == "room" else f"{op['floor']} 증축과 {r['name']} 방", "why": r["why"], "who": r["by"], "via": "간부회의 의결"})
    for i, d in sorted(D.ai.items()):  # 에이전트가 필요를 보고 낸 공사
        w = d.get("works")
        if not w or i not in S or asked(w["room"]) or w["room"] not in flat:
            continue
        fid, r = flat[w["room"]]
        op = {"do": "widen", "room": w["room"], "w": r[4] + 120} if w["kind"] == "방 확장" else {"do": "none", "room": w["room"]}
        if op["do"] == "none" or fits(op):
            out.append({"kind": w["kind"], "room": w["room"], "op": op, "name": f"{fid} {r[2]} {w['kind'].replace('방 ', '').replace('시설 ', '')}", "why": w["why"], "who": i, "via": "직원의 요청"})
    C = crowd(D.day)
    for rid, v in sorted(C.items(), key=lambda kv: -max(n for _, n in kv[1])):
        cap = len(F.get(rid, {}).get("spots", {}).get("stand", []))
        over = [(d, n) for d, n in v if n > cap]
        if F.get(rid, {}).get("type") != "pantry" or len(over) < 2 or asked(rid) or asked(f"{rid}_2") or rid not in flat:
            continue
        fid, r = flat[rid]
        who = next((i for i in sorted(S, key=lambda i: -D.A[i]["stress"] if i in D.A else 0) if flat.get(S[i]["room"], ("",))[0] == fid and i in D.A and not i.startswith("head_")), None)
        say = f"지난 닷새 가운데 {len(over)}일은 {cap}명이 설 자리에 한때 {max(n for _, n in over)}명까지 몰렸다"
        for grow in (160, 120, 90):
            op = {"do": "widen", "room": rid, "w": r[4] + grow}
            if spare(X)[(fid, r[0])] >= grow and fits(op):
                out.append({"kind": "방 확장", "room": rid, "op": op, "name": f"{fid} 탕비실 확장", "why": say, "who": who or lead, "via": "직원 요구와 HR 협의"})
                break
        else:
            row = next((q for q in ("top", "bot") if spare(X)[(fid, q)] >= 150), None)
            op = row and {"do": "room", "floor": fid, "row": row, "room": f"{rid}_2", "name": "탕비실 2", "type": "pantry", "w": 150}
            if op and f"{rid}_2" not in flat and fits(op):
                out.append({"kind": "방 신설", "room": f"{rid}_2", "op": op, "name": f"{fid} 탕비실 한 곳 더", "why": say + ". 지금 방은 넓힐 벽이 없다", "who": who or lead, "via": "직원 요구와 HR 협의"})
    n = {}
    for s in S.values():
        n[s["room"]] = n.get(s["room"], 0) + 1
    for rid, k in sorted(n.items(), key=lambda kv: -kv[1]):  # 한 사람의 자리가 가장 좁은 방
        if rid in F and F[rid]["type"] == "team" and k >= 8 and F[rid]["rect"][2] * F[rid]["rect"][3] / k < 8000 and not asked(rid):
            fid, r = flat[rid]
            op = {"do": "widen", "room": rid, "w": r[4] + min(200, spare(X)[(fid, r[0])] // 10 * 10)}
            if op["w"] - r[4] >= 80 and fits(op):
                out.append({"kind": "방 확장", "room": rid, "op": op, "name": f"{fid} {r[2]} 확장", "why": f"{k}명이 앉아 한 사람의 자리가 회사에서 가장 좁다", "who": lead, "via": "건물관리본부의 점검"})
    last = max((p["decided"] for p in L), default="")
    if C and (not last or (D.day - dt.date.fromisoformat(last)).days >= 30):  # 한 달 넘게 공사가 없었으면 가장 많이 쓴 곳을 손본다
        rid = max((r for r in C if r in flat), key=lambda r: sum(n for _, n in C[r]), default=None)
        if rid and not asked(rid):
            out.append({"kind": "시설 보수", "room": rid, "op": {"do": "none", "room": rid}, "name": f"{flat[rid][0]} {flat[rid][1][2]} 바닥과 조명 보수", "why": "회사에서 가장 많이 쓰는 방이라 먼저 닳는다", "who": lead, "via": "건물관리본부의 점검"})
    return list({p["room"]: p for p in reversed(out)}.values())[::-1]


def closed(day):
    """그날 공사로 문을 닫는 방. 그 방에 자리가 있는 사람은 다른 방을 빌려 일한다(away)"""
    return {p["room"] for p in ledger() if p["from"] <= day.isoformat() <= p["to"] and p["kind"] in SHUT}


# ---------- 계약 ----------
SHUT = ("방 확장", "시설 보수", "가벽 설치", "가벽 철거")  # 그 방 안에서 하는 공사
BLOCKS = ((9 * 60 + 20, 11 * 60 + 25), (13 * 60 + 10, 15 * 60 + 15), (15 * 60 + 20, 17 * 60 + 25))
LAPTOP = ["노트북으로 하던 일을 잇는다.", "빌린 자리에서 자료를 마저 본다.", "화면이 작아 표를 나눠 본다.", "충전기 하나를 셋이 돌려 쓴다.", "목소리를 낮춰 통화한다.", "책상이 낮아 허리를 편다."]
NOISE = [("공사 소리에 통화가 안 됩니다", "오전 내내 드릴 소리가 났어요. 필요한 공사인 건 알지만 통화할 때마다 계단으로 나갔습니다."),
         ("회의실 살이 이틀째", "노트북 화면으로 표를 보려니 눈이 빠질 것 같아요. 제 모니터가 이렇게 소중한 줄 몰랐습니다."),
         ("콘센트 자리 구합니다", "빌려 쓰는 방에 콘센트가 네 개뿐입니다. 충전기 들고 눈치 게임 중이에요."),
         ("먼지 좀 어떻게 안 될까요", "복도까지 하얗습니다. 물티슈로 책상을 세 번 닦았어요."),
         ("그래도 넓어진다니 참습니다", "시끄럽긴 한데 도면 보니까 기대는 됩니다. 며칠만 버텨 봅시다.")]


def moved(S, p):
    """이 공사 때문에 자리를 비워야 하는 사람들"""
    return [i for i, s in S.items() if s.get("room") == p["room"] and not s.get("branch")] if p["kind"] in SHUT else []


def beside(S, p, who):
    """공사하는 벽 바로 옆이라 남을 수 없는 사람들. 바닥을 뜯는 보수는 방 전체, 방을 넓히는 공사는 그 벽 쪽 4분의 1, 칸막이는 가운데 4분의 1"""
    if p["kind"] == "시설 보수":
        return set(who)
    rm = next((r for f in (read_json(COMPANY / "floors.json") or {"floors": []})["floors"] for r in f["rooms"] if r["id"] == p["room"]), None)
    X = {i: rm["seats"][S[i]["seat"][1]]["x"] for i in who if rm and S[i].get("seat") and S[i]["seat"][1] < len(rm["seats"])}
    at = (rm["rect"][0] + rm["rect"][2]) if rm and p["kind"] == "방 확장" else rm["rect"][0] + rm["rect"][2] / 2 if rm else 0
    return set(sorted(X, key=lambda i: abs(X[i] - at))[:max(1, len(X) // 4)])


def choose(D, p, who, pm=False):
    """옮길 사람. 벽 옆은 옮겨야 하고, 나머지는 저마다 정한다: 에이전트가 정했으면 그대로, 아니면 소리를 얼마나 못 견디는지와 성향으로 (오너 지시: 일률적으로 하지 않는다)"""
    must, out = beside(D.S, p, who), []
    for i in who:
        say, t = (D.ai.get(i) or {}).get("place"), D.tr[i]
        mind = .55 * t["N"] + .25 * (1 - t["E"]) + .2 * (1 - t["A"]) + rng("place", p["id"], i).uniform(-.18, .18) + (.06 if pm else 0)  # 오후에는 참다가 옮기는 사람이 더 나온다
        if i in must or say == "move" or say != "stay" and mind > .52:
            out.append(i)
    return out


def borrow(near):
    """빌려 쓸 수 있는 회의실 [(방, 의자 수)]. 가까운 층부터. 임원 회의실과 접견실은 빌리지 않는다"""
    F = [f for f in (read_json(COMPANY / "floors.json") or {"floors": []})["floors"] if not f.get("branch") and not f["id"].startswith("A")]
    k = next((n for n, f in enumerate(F) if any(r["id"] == near for r in f["rooms"])), 0)
    return [(r["id"], f["id"], r["name"], len(r["spots"]["chairs"])) for _, f in sorted(enumerate(F), key=lambda x: abs(x[0] - k)) for r in f["rooms"] if r["type"] == "meeting" and r["id"] not in ("exec_meeting", "reception_room", near) and (r.get("spots") or {}).get("chairs")]


def away(D):
    """공사하는 날: 그 방 사람들은 노트북을 들고 빌린 방에서 일하고, 시끄러운 층에서는 불평이 나온다 (2027-01-02 오너 지시). 그날의 일정이 모두 잡힌 뒤에 부른다."""
    from needs import workday
    from society import evmod_min, room_busy
    S, iso, T = D.S, D.day.isoformat(), team(D.S)
    if not T or D.wd >= 5:
        return
    on = [p for p in ledger() if p["from"] <= iso <= p["to"] and p["kind"] != "옥상정원"]
    shut, taken = closed(D.day), {}
    for p in ledger():  # 시작하기 전날: 방을 빌리고 알린다
        who = moved(S, p)
        if who and workday(D.day, 1).isoformat() == p["from"] and any(s["k"] == "계약" and s["d"] <= iso for s in p["steps"]):
            head, R, go = max(who, key=lambda i: S[i]["power"]), borrow(p["room"]), choose(D, p, who)
            names = ", ".join(f"{f} {n}" for _, f, n, _ in R[:max(1, -(-len(go) // 10))])
            D.memo(16 * 60 + 20, head, "hr_3" if "hr_3" in S else T[0], "회의실 예약 신청", f"내일부터 {p['name']} 공사입니다. 벽 옆자리와 소리가 힘든 사람까지 {len(go)}명쯤 옮기려 합니다. 앉을 방을 빌려 주세요. 나머지는 자리에 남겠다고 합니다.")
            D.memo(16 * 60 + 34, "hr_3" if "hr_3" in S else T[0], head, "Re: 회의실 예약 신청", f"{names}를 잡아 두었습니다. 회의가 있는 시간에는 비워 주셔야 합니다. 노트북과 충전기는 오늘 챙겨 가세요.")
            D.say(16 * 60 + 34, "공사", f"[공간] {p['name']} 공사 동안 {len(go)}명쯤이 {names}에서 일한다. HR이 방을 예약했다. 벽 옆자리가 아니면 남을지 옮길지는 저마다 정한다.", [head])
    for e in D.E + D.work:  # 공사하는 회의실에서 열려던 회의는 빈 회의실로 옮긴다
        if e["type"] == "meeting" and e.get("target") in shut:
            m, d = evmod_min(e), e.get("dur", 20)
            to = next((rid for rid, _, _, cap in borrow(e["target"]) if rid not in shut and not room_busy(D, rid, m, d)), None)
            if to:
                for r in D.meetings:
                    if r.get("room") == e["target"] and r["t"] == e["t"]:
                        r["room"] = to
                e["target"] = to
    for p in on:
        who, R = [i for i in moved(S, p) if "seat" in S[i]], borrow(p["room"])
        am, pm = choose(D, p, who), choose(D, p, who, True)
        for s, e in BLOCKS:
            left = list(am if s < 720 else pm)
            for rid, _, _, cap in R:
                if not left:
                    break
                if rid in shut or room_busy(D, rid, s, e - s):
                    continue
                k0 = taken.get((rid, s), 0)
                sit, left = left[:cap - k0], left[cap - k0:]
                taken[(rid, s)] = k0 + len(sit)
                for k, i in enumerate(sit):
                    B = sorted((a, b) for a, b in D.busy.get(i, []) if b > s and a < e)
                    t = s
                    for a, b in [*B, (e, e)]:  # 회의나 보고에 다녀오는 사이를 채운다
                        if a - 2 - t >= 15 and D.free(i, t + 2, a - 2):
                            D.add(t + 2, "work_start", i, rid, LAPTOP[(k + s) % len(LAPTOP)], dur=a - 4 - t, tag="빌린 방에서 근무", lap=k0 + k)
                        t = max(t, b)
        if who:
            D.say(9 * 60 + 20, "공사", f"[공간] {p['name']}: {len(am)}명이 노트북을 들고 빌린 회의실로 옮겼고 {len(who) - len(am)}명은 자리에 남았다." + (f" 점심 뒤에 {len(pm) - len(am)}명이 소리를 못 견디고 더 옮겼다." if len(pm) > len(am) else ""), [max(who, key=lambda i: S[i]["power"])])
            for i in [i for i in who if i not in pm][:3]:  # 남은 사람들의 한마디
                if D.free(i, 10 * 60 + 40, 10 * 60 + 52):
                    D.add(10 * 60 + 40, "work_start", i, None, rng("stay", iso, i).choice(["귀마개를 끼니 일할 만하다.", "옮기는 게 더 번거롭다.", "모니터 두 대는 포기 못 한다.", "드릴이 멈춘 사이에 통화를 끝낸다."]), dur=10, tag="자리에 남아 근무")
        floor = {r["id"]: f["id"] for f in (read_json(COMPANY / "floors.json") or {"floors": []})["floors"] for r in f["rooms"]}
        near = [i for i, s in S.items() if floor.get(s.get("room")) == floor.get(p["room"]) and i not in T and not s.get("branch")]
        r = rng("noise", p["id"], iso)
        for i in near:  # 시끄러우면 조금 지친다
            D.A[i]["stress"] = min(1, D.A[i]["stress"] + .02 * (1 + D.tr[i]["N"]))
        if not near:
            continue
        first = iso == p["from"]
        t, b = NOISE[r.randrange(4) if who else r.choice((0, 3))] if first or r.random() < .6 else NOISE[4]
        D.board.append({"t": f"{iso}T{11 + r.randint(0, 4):02d}:{r.randint(5, 55):02d}+09:00", "cat": "공간", "title": t, "body": b, "likes": r.randint(8, 40), "comments": ["건물관리본부입니다. 소리가 큰 작업은 점심시간과 오후 네 시 뒤로 모으겠습니다."] if t != NOISE[4][0] else ["건물관리본부입니다. 고맙습니다. 약속한 날에 끝내겠습니다."]})
        ask = max(near, key=lambda i: D.tr[i]["N"] - D.tr[i]["A"] + r.random() * .3)  # 참지 못하고 말하는 사람
        if first:
            D.dm(10 * 60 + 25, ask, T[0], [(ask, "두 시에 바깥 분과 통화가 있는데 옆에서 벽을 뜯는 소리가 그대로 들려요."), (T[0], "죄송합니다. 두 시부터 세 시까지는 소리 나는 작업을 멈추겠습니다."), (ask, "그렇게만 해 주셔도 살 것 같습니다.")])


def agenda(day, now, L=None):
    """사내 달력에 올리는 그날의 공사 일정 [(분, 제목, 길이, 방, 사람 수)]. 아직 알리지 않은 앞날은 적지 않는다: 개찰은 공고한 뒤, 공사 기간은 계약한 뒤에 나온다."""
    from needs import workday
    iso, at, out = day.isoformat(), now.strftime("%Y-%m-%d %H:%M"), []
    for p in ledger() if L is None else L:
        p = {**p, "to": told(p, at), "steps": [{**x, "d": told(p, at)} if x["k"] == "준공" else x for x in p["steps"]]}
        when = {s["k"]: f"{s['d']} {s['m'] // 60:02d}:{s['m'] % 60:02d}" for s in p["steps"]}
        known = lambda k: p["kind"] == "옥상정원" or when.get(k, "9") <= at  # 옥상정원은 여는 날을 미리 정해 알렸다
        for s in p["steps"]:
            if s["d"] == iso and s["k"] in ("공고", "개찰", "계약", "준공") and (when[s["k"]] <= at or known("공고" if s["k"] == "개찰" else "계약")):
                out.append((s["m"], f"{p['name']} {({'공고': '견적 요청', '개찰': '견적 개봉', '계약': '업체 계약', '준공': '준공 검사'})[s['k']]}", 15, None, 0))
        if p["from"] <= iso <= p["to"] and day.weekday() < 5 and known("계약"):
            if p["kind"] in SHUT and any(s.get("room") == p["room"] for s in (read_json(COMPANY / "roster.json") or {"staff": []})["staff"]):
                out.append((9 * 60 + 20, "일부는 빌린 회의실에서 근무", 485, None, 0))
            out.append((9 * 60 + 30, f"공사: {p['name']}", 420, p["room"] if p["op"]["do"] in ("wall", "unwall", "widen", "none") else None, p["crew"]))
        if p["kind"] != "옥상정원" and known("계약") and workday(dt.date.fromisoformat(p["to"]), 1) == day:
            out.append((9 * 60, f"{p['name']}: 오늘부터 씁니다", 0, None, 0))
    return out


def record(firm, L):
    """이 업체의 지난 준공 점수. 처음 맡기는 곳이면 None"""
    v = [p["score"] for p in L if p.get("firm") == firm and p.get("score")]
    return round(sum(v) / len(v)) if v else None


def bidding(kind, pid, P, L, n):
    """견적과 선정. 돌려주는 것: (견적 [{firm, price, days, past, point}], 고른 까닭)"""
    trade, base, days, _ = KIND[kind]
    F, r = [f for f in FIRMS if f[0] == trade], rng("bid", pid)
    r.shuffle(F)
    w = (.25, .15, .6) if P & CAREFUL else (.25, .5, .25) if P & BOLD else (.5, .15, .35)
    why = "지난 준공 점수" if P & CAREFUL else "짧은 공기" if P & BOLD else "값"
    B = []
    for _, name, q in F[:n]:
        past = record(name, L)
        B.append({"firm": name, "price": round(base * r.uniform(.86, 1.16) * (.94 + .12 * q) / 10) * 10, "days": max(1, round(days * r.uniform(.8, 1.35))), "past": past})
    lo, fast = min(b["price"] for b in B), min(b["days"] for b in B)
    for b in B:
        b["point"] = round(100 * (w[0] * lo / b["price"] + w[1] * fast / b["days"] + w[2] * (b["past"] or 70) / 100))
    B.sort(key=lambda b: (-b["point"], b["price"]))
    return B, why


def open_(x, day, m, S, L):
    """공사 하나의 처음부터 끝까지를 정해 적는다."""
    from needs import workday
    P, (trade, base, days, size) = set(S[team(S)[0]]["personality"]), KIND[x["kind"]]
    pid = f"{day.isoformat()}-{x['room']}"
    urgent = x["via"] in ("HR의 팀 분리", "간부회의 의결")
    if size == "큰 공사":
        how, n, why = "공개경쟁입찰", 4, "층을 올리는 일은 값이 크고 오래 남는다. 누구나 들어올 수 있게 연다"
    elif size == "작은 공사":
        how, n, why = ("소액 비교 견적", 3, "작은 공사라도 세 곳은 견주어 보고 맡긴다") if P & CAREFUL and base >= 800 else ("수의계약", 1, "금액이 작고 하루면 끝나 믿을 만한 곳에 바로 맡긴다")
    else:
        how, n, why = ("긴급 수의계약", 1, "새 팀이 들어올 날이 정해져 있어 입찰할 시간이 없다") if urgent and P & BOLD else ("지명경쟁입찰", 3, "비슷한 공사를 해 본 세 곳을 불러 견준다")
    B, by = bidding(x["kind"], pid, P, L, n)
    if n == 1:  # 바로 맡길 때는 지난 성적이 가장 좋은 곳에
        past = [f for f in FIRMS if f[0] == trade and record(f[1], L)]
        if past:
            B[0]["firm"] = max(past, key=lambda f: record(f[1], L))[1]
            B[0]["past"] = record(B[0]["firm"], L)
    win, q = B[0], next(f[2] for f in FIRMS if f[1] == B[0]["firm"])
    step, t = [], lambda d, mm, k: step.append({"d": d.isoformat(), "m": mm, "k": k})
    t(day, m, "요청")
    t(day, m + 25, "현장")
    if size == "큰 공사":
        mon = workday(day, 1)
        while mon.weekday() != 0:
            mon += dt.timedelta(days=1)
        t(mon, 11 * 60 + 30, "의결"), t(mon, 14 * 60, "공고"), t(workday(mon, 5), 14 * 60, "개찰"), t(workday(mon, 6), 11 * 60, "계약")
        go = workday(mon, 8)
    elif size == "보통 공사" and n > 1:
        t(day, m + 70, "공고"), t(workday(day, 1), 11 * 60, "개찰"), t(workday(day, 1), 15 * 60, "계약")
        go = workday(day, 2)
    else:
        late = m + 110 > 17 * 60
        t(workday(day, 1) if late else day, 10 * 60 if late else m + 110, "계약")
        go = workday(day, 2 if late else 1)
    end = workday(go, win["days"] - 1)
    r = rng("built", pid)
    due, slip = end, r.choices((0, 1, 2), (70 + 25 * q, 20 - 10 * q, 8 - 6 * q))[0] if size != "작은 공사" else 0  # 계획은 지키려고 하지만 솜씨가 모자란 업체일수록 늦어질 때가 있다 (오너: 반드시 지켜지지는 않는 것이 현실)
    end = workday(due, slip) if slip else due
    t(go, 9 * 60 + 30, "착공"), t(end, 16 * 60 + 40, "준공")
    return {"id": pid, "kind": x["kind"], "size": size, "room": x["room"], "name": x["name"], "why": x["why"].rstrip("."), "who": x["who"], "via": x["via"], "op": x["op"], "decided": day.isoformat(), "method": how, "method_why": why, "bids": B, "pick": by, "firm": win["firm"], "price": win["price"], "days": win["days"],
            "from": go.isoformat(), "to": end.isoformat(), "due": due.isoformat(), **({"late": r.choice(LATE)} if slip else {}), "crew": {"작은 공사": 3, "보통 공사": 5, "큰 공사": 8}[size], "steps": step, "score": max(55, min(98, round(100 * q + r.uniform(-9, 12)))), "done": None}


LATE = ("철거해 보니 도면에 없던 배관이 나왔다", "주문한 자재가 늦게 들어왔다", "벽 안의 전선을 옮기는 데 시간이 더 걸렸다", "마감이 고르지 않아 다시 하기로 했다")


def told(p, at):
    """지금(at: "YYYY-MM-DD HH:MM") 알려진 준공일. 늦어진다는 것은 예정일 오후 세 시에 알린다"""
    due = p.get("due", p["to"])
    return p["to"] if at >= f"{due} 15:00" else due


# ---------- 하루 ----------
SIGN = {"작은 공사": [], "보통 공사": ["hr_0", "vc"], "큰 공사": ["hr_0", "vc", "chairman"]}


def step(D):
    """오늘 열 공사를 정하고, 진행 중인 공사의 오늘 장면을 만든다."""
    S = D.S
    T = team(S)
    if not T or D.wd >= 5 or S[T[0]].get("joined", "") > D.day.isoformat():
        return
    L, iso = ledger(), D.day.isoformat()
    at = max(T0, D.cut if D.cut is not None else T0)
    if not any(p["decided"] == iso and p["kind"] != "옥상정원" for p in L) and at <= 15 * 60 and (D.cut is None or D.cut >= T0) and sum(not p.get("done") and p["kind"] != "옥상정원" for p in L) < MAX_ON:
        if D.cut is not None or not L:  # 하루에 하나씩만 연다
            x = next(iter(needs(D, L)), None)
            if x:
                L.append(open_(x, D.day, at + 8, S, L))
                write_json(PATH, L)
    for p in L:
        for s in p["steps"]:
            if s["d"] == iso:
                scene(D, p, s, T)
        if p["from"] <= iso <= p["to"] and p["kind"] != "옥상정원":
            watch(D, p, T, iso)
        if p.get("late") and iso == p["due"]:
            d = lambda v: f"{int(v[5:7])}월 {int(v[8:])}일"
            D.say(15 * 60, "공사", f"[공사] {p['name']}: 오늘 끝내려던 공사가 {d(p['to'])}로 늦어졌다. {p['late']}.", T[:1])
            D.notices.append({"t": f"{iso}T15:00+09:00", "cat": "공간", "title": f"[건물관리] {p['name']} 준공이 늦어집니다", "body": f"{p['late']}. 오늘로 잡았던 준공 검사를 {d(p['to'])}로 미룹니다. 불편을 드려 죄송합니다.", "ref": "#/company?tab=build"})


def scene(D, p, s, T):
    S, m, k, lead = D.S, s["m"], s["k"], T[0]
    who, firm = p["who"] if p["who"] in S else lead, p["firm"]
    say = lambda text, ids=(): D.say(m, "공사", f"[공사] {p['name']}: {text}", [lead, *ids])
    post = lambda title, body: D.notices.append({"t": f"{D.day.isoformat()}T{m // 60:02d}:{m % 60:02d}+09:00", "cat": "공간", "title": f"[건물관리] {title}", "body": body, "ref": "#/company?tab=build"})
    if k == "요청":
        if who != lead:
            D.memo(m, who, lead, f"공사 요청: {p['name']}"[:24], f"까닭은 이렇습니다. {p['why']}. 현장을 한번 살펴봐 주시겠습니까?")
        if p["via"] == "직원 요구와 HR 협의" and "hr_3" in S and D.free(lead, m + 8, m + 18) and D.free("hr_3", m + 8, m + 18):
            D.add(m + 8, "consult", lead, "hr_3", "탕비실이 붐빈다는 말이 나와서요.", dur=9, tag="공간 협의",
                  dlg=[["A", "탕비실이 좁다는 요청을 받았습니다."], ["B", "저희 쪽에도 같은 말이 쌓여 있어요."], ["A", "기록을 재 보니 설 자리보다 사람이 많습니다."], ["B", "쉬는 시간을 나누는 것만으로는 안 되겠네요."], ["A", "그럼 공사로 가겠습니다. 업체는 제가 부를게요."], ["B", "공사하는 동안 쓸 다른 층 탕비실은 제가 안내하겠습니다."]])
        say(f"{p['why']}. {p['via']}에 따라 건물관리본부가 맡는다.", [who])
    elif k == "현장":
        room = p["room"] if p["op"]["do"] != "floor" and p["op"]["do"] != "room" else None
        for j, i in enumerate(T):
            if D.free(i, m, m + 20):
                D.add(m, "work_start", i, room, ["도면과 실제 치수를 맞춰 봅니다.", "전선과 배관이 지나는 자리를 표시합니다.", "공사하는 동안 쓸 길을 정합니다."][j % 3], dur=20, tag="현장 확인")
        say(f"현장을 확인했다. 계약은 {josa(p['method'], '으로', '로')} 한다. {p['method_why']}.")
    elif k == "의결":
        att = [i for i in ("vc", "hr_0", "cio", "ce", "audit_head", lead) if i in S and D.free(i, m, m + 25)]
        if "chairman" in S and len(att) > 2:
            D.add(m, "meeting", "chairman", "exec_meeting", f"{p['name']} 안건을 봅시다.", dur=25, with_=att, title=f"공사 심의: {p['name']}"[:30], kind="심의",
                  dlg=[["A", f"{p['name']} 안건을 봅시다. 왜 필요합니까?"], [str(len(att) - 1), p["why"][:60]], ["0", "지금 있는 층을 나눠 쓰는 것으로는 안 됩니까?"], [str(len(att) - 1), "남은 벽이 없어 도면으로 확인했습니다."], ["A", "좋습니다. 공개입찰로 하고, 값만 보지 말고 지난 공사도 보세요."]])
        say("간부회의에서 의결했다. 공개경쟁입찰로 업체를 정한다.", att)
    elif k == "공고":
        post(f"{p['name']} {p['method']} 공고", f"{p['why']}. 현장 설명을 마쳤고 {len(p['bids'])}곳에서 견적을 받는다. 어림값은 {won(KIND[p['kind']][1])}이다. 공사하는 동안의 불편은 건물관리본부로 알려 주세요.")
    elif k == "개찰":
        mates = [i for i in [*T[1:], "comp_2", "hr_3"] if i in S and D.free(i, m, m + 25)]
        a, b = p["bids"][0], p["bids"][1]
        if len(mates) >= 2 and D.free(lead, m, m + 25):
            D.add(m, "meeting", lead, S[lead]["room"], "봉투를 열겠습니다.", dur=25, with_=mates, title=f"개찰: {p['name']}"[:30], kind="심의",
                  dlg=[["A", "봉투를 열겠습니다. 컴플라이언스가 입회합니다."], ["0", f"{a['firm']} {won(a['price'])}, {a['days']}일."], ["0", f"{b['firm']} {won(b['price'])}, {b['days']}일."], ["A", f"저는 {p['pick']}을 가장 무겁게 봅니다." if p["pick"] != "짧은 공기" else "저는 공기를 가장 무겁게 봅니다."], ["A", f"{josa(a['firm'], '으로', '로')} 정하겠습니다. 이의 있으십니까?"], ["1", "없습니다. 기록에 남기겠습니다."]])
        say(f"{len(p['bids'])}곳의 견적을 열어 {josa(firm, '을', '를')} 골랐다. {won(p['price'])}, 공기 {p['days']}일, 평가 {a['point']}점. 가장 무겁게 본 것은 {josa(p['pick'], '이다', '다')}.", mates)
    elif k == "계약":
        L_ = [i for i in SIGN[p["size"]] if i in S]
        D.memo(m, lead, L_[0] if L_ else ("hr_0" if "hr_0" in S else T[-1]), f"[결재] 공사 계약", f"{p['name']}. {firm}, {won(p['price'])}, 공기 {p['days']}일, {p['method']}. {p['method_why']}.", cc=L_[1:])
        if L_:
            D.memo(m + 14, L_[-1], lead, "Re: [결재] 공사 계약", "승인합니다. 안전부터 챙기시고, 준공 검사는 직접 하세요.")
        if p["size"] != "큰 공사" and len(p["bids"]) == 1 and p["size"] == "보통 공사" and "comp_2" in S:
            D.memo(m + 20, "comp_2", lead, "수의계약 사유 확인", f"입찰을 거치지 않은 까닭을 확인했습니다. {p['method_why']}. 기록에 붙여 두겠습니다.")
        from needs import workday
        d = lambda v: f"{int(v[5:7])}월 {int(v[8:])}일"
        post(f"{p['name']} 공사 안내", f"{josa(firm, '이', '가')} 맡아 {d(p['from'])}" + ("부터 " + d(p.get("due", p["to"])) + "까지" if p.get("due", p["to"]) != p["from"] else " 하루 동안") + f" 공사한다. {d(p.get('due', p['to']))} 오후에 준공 검사를 하고 {d(workday(dt.date.fromisoformat(p.get('due', p['to'])), 1).isoformat())}부터 쓸 계획이다. 시간은 09:30부터 16:30까지다. 건물관리본부가 현장을 지킨다. 계약 방식은 {p['method']}, 금액은 {won(p['price'])}이다.")
        if "hr_3" in S:  # 날짜가 정해지면 HR이 사내 달력에 올린다 (2027-01-02 오너 지시)
            D.dm(m + 24, lead, "hr_3", [(lead, f"{p['name']} 공사 날짜가 정해졌습니다. {d(p['from'])}에 시작합니다."), ("hr_3", "사내 달력에 올리고, 그동안 자리를 옮길 분이 있는지 제가 챙길게요.")])
        say(f"{josa(firm, '과', '와')} 계약했다. {won(p['price'])}, {p['method']}." + (f" {S[L_[-1]]['title']} 결재." if L_ else " 본부장 전결."), L_)
    elif k == "착공" and p["kind"] != "옥상정원":
        say(f"{firm} 인부 {p['crew']}명이 들어와 공사를 시작했다. 건물관리본부가 감독한다.", T[1:])
    elif k == "준공":
        if D.free(lead, m, m + 15):
            D.add(m, "work_start", lead, p["room"] if p["op"]["do"] in ("wall", "unwall", "widen", "none") else None, "도면대로 됐는지 하나씩 두드려 봅니다.", dur=15, tag="준공 검사")
        good = "흠잡을 데가 없다" if p["score"] >= 85 else "작은 마감 두 곳을 다시 손보게 했다" if p["score"] >= 70 else "마감이 거칠어 하자 보수를 받아 두었다"
        post(f"{p['name']} 마쳤습니다", f"{josa(firm, '이', '가')} 공사를 끝냈고 건물관리본부가 준공 검사를 마쳤다. {good}. 검사 점수는 {p['score']}점이고, 다음 업체를 고를 때 쓴다.")
        say(f"준공 검사를 마쳤다. {good}. {firm} {p['score']}점.", T[1:])


def watch(D, p, T, iso):
    """공사하는 날: 외부 인부가 일하고 본부 사람이 돌아가며 현장을 지킨다."""
    lead, k = T[0], (dt.date.fromisoformat(iso) - dt.date.fromisoformat(p["from"])).days
    here = p["room"] if p["op"]["do"] in ("wall", "unwall", "widen", "none") else None
    for j, m in enumerate((9 * 60 + 35, 11 * 60 + 10, 13 * 60 + 40, 15 * 60 + 20)):
        i = T[(k + j) % len(T)]
        if D.free(i, m, m + 35):
            D.add(m, "work_start", i, here, ["인부들 안전모와 작업 순서부터 확인합니다.", "도면과 다른 곳이 없는지 봅니다.", "먼지가 옆방으로 새지 않게 막습니다.", "오늘 한 데까지 사진으로 남깁니다."][j], dur=35, tag="공사 감독")
    if D.free(lead, 16 * 60, 16 * 60 + 5) and iso != p["to"]:
        D.say(16 * 60, "공사", f"[공사] {p['name']}: {k + 1}일째. {p['firm']} 인부 {p['crew']}명이 일했고 사고는 없었다.", [lead])


def garden(now):
    """옥상정원도 외부 조경 업체가 짓는다. 여는 날이 이미 정해져 있어 첫날 안에 견적을 견주어 계약한다."""
    import garden as g
    L, plan = ledger(), g.plan()
    S = {s["id"]: s for s in (read_json(COMPANY / "roster.json") or {"staff": []})["staff"]}
    if not plan or any(p["kind"] == "옥상정원" for p in L) or now.date() > plan[1][0]:
        return
    P = set(S[team(S)[0]]["personality"]) if team(S) else set()
    day, pid = plan[0][0], f"{plan[0][0].isoformat()}-roof_garden"
    B, by = bidding("옥상정원", pid, P, L, 3)
    for b in B:
        b["days"] = 3
    a, r = B[0], rng("built", pid)
    L.append({"id": pid, "kind": "옥상정원", "size": "보통 공사", "room": "roof_garden", "name": "옥상정원 조성", "why": "직원들이 쉴 정원을 만든다", "who": "hr_0", "via": "오너의 지시", "op": {"do": "none", "room": "roof_garden"}, "decided": day.isoformat(), "method": "지명경쟁입찰",
              "method_why": "여는 날이 금요일로 정해져 있어 첫날 세 곳을 불러 바로 견준다", "bids": B, "pick": by if by != "짧은 공기" else "값", "firm": a["firm"], "price": a["price"], "days": 3, "from": plan[1][0].isoformat(), "to": plan[3][0].isoformat(), "crew": 6,
              "steps": [{"d": day.isoformat(), "m": 13 * 60 + 30, "k": "공고"}, {"d": day.isoformat(), "m": 15 * 60 + 30, "k": "개찰"}, {"d": day.isoformat(), "m": 16 * 60 + 30, "k": "계약"}, {"d": plan[3][0].isoformat(), "m": 17 * 60 + 20, "k": "준공"}],
              "score": max(55, min(98, round(100 * next(f[2] for f in FIRMS if f[1] == a["firm"]) + r.uniform(-9, 12)))), "done": None})
    write_json(PATH, L)


def finish(now=None):
    """준공한 공사를 건물에 반영한다. 돌려주는 것: 이번에 바뀐 수"""
    now = now or now_kst()
    garden(now)
    L, n, X = ledger(), 0, rooms()
    for p in L:
        end = p["steps"][-1]
        if not p["done"] and now.strftime("%Y-%m-%d %H:%M") >= f"{end['d']} {end['m'] // 60:02d}:{end['m'] % 60:02d}":
            p["done"] = now.isoformat(timespec="minutes")
            if p["op"]["do"] != "none":
                if fits(p["op"], X):
                    X, n = applied(X, p["op"]), n + 1
                else:  # 그사이 도면이 바뀌어 들어가지 않으면 건물은 그대로 두고 그렇다고 적는다
                    p["void"] = "그사이 층의 배치가 바뀌어 도면대로 낼 수 없었다"
            write_json(PATH, L)
    if n:
        write_json(ROOMS, X)
        import company
        company.build()
    return n


def export():
    import company
    now, flat = now_kst(), _flat()
    out = []
    for p in reversed(ledger()):
        at = now.strftime("%Y-%m-%d %H:%M")
        slow = p.get("late") if told(p, at) != p.get("due", p["to"]) else None
        p = {**p, "to": told(p, at), "steps": [{**x, "d": told(p, at)} if x["k"] == "준공" else x for x in p["steps"]]}
        seen = [s for s in p["steps"] if f"{s['d']} {s['m'] // 60:02d}:{s['m'] % 60:02d}" <= now.strftime("%Y-%m-%d %H:%M")]
        if not seen:
            continue
        K = {s["k"] for s in seen}
        open_bid = "개찰" in K or "계약" in K  # 아직 열지 않은 견적은 보이지 않는다
        fid = p["op"].get("floor") or (flat.get(p["room"]) or ("",))[0]
        near = next((r[1] for f in company.plan_floors(rooms()) if f[0] == fid for r in reversed(f[3]) if r[0] == p["op"].get("row")), None)
        out.append({**{k: p[k] for k in ("id", "kind", "size", "name", "why", "via", "who", "decided", "method", "method_why", "crew")}, "floor": fid, "room": p["room"], "near": near, "do": p["op"]["do"], "steps": p["steps"], "now": seen[-1]["k"], "from": p["from"] if "계약" in K else None, "to": p["to"] if "계약" in K else None, "due": p.get("due", p["to"]) if "계약" in K else None, "open": None if p["kind"] == "옥상정원" or "계약" not in K else __import__("needs").workday(dt.date.fromisoformat(p["to"]), 1).isoformat(), "late": slow,
                    **({"bids": p["bids"], "pick": p["pick"]} if open_bid else {}), **({"firm": p["firm"], "price": p["price"], "days": p["days"]} if "계약" in K else {}), **({"score": p["score"]} if "준공" in K else {})})
    write_json(API / "org" / "works.json", out)
    return len(out)
