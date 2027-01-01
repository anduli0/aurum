"""사람과 자리. 직원 번호(id)는 자리이고, 그 자리에 앉은 사람은 pid 로 구분한다.

- 자리: 직책, 부서, 방, 담당 종목, 보고선, 야간 당번. 회사의 모든 일정과 결재는 자리로 움직인다.
- 사람: 이름, 얼굴, 성격, 학력과 경력, 기분·평판·관계, 에이전트의 기억. 자리를 옮기면 모두 사람을 따라간다.
- 인사 기록은 data/society/moves.json (추가 전용. 클라우드 실행이 이어받는 자료 폴더에 둔다). 한 줄이 한 사람의 이동이다: {pid, kind, from, to, date(시행일), decided, why}
  from 이 없으면 새로 온 사람(person 에 신원이 통째로 있다), to 가 없으면 떠난 사람이다.
처음 앉은 사람의 pid 는 자리 번호와 같다."""
import copy
import datetime as dt

from common import COMPANY, DATA, read_json

PATH = DATA / "society" / "moves.json"
FIELDS = ("name", "new", "edu", "career_list", "career", "awards", "joined", "personality", "work_style", "hobby", "strength", "weakness",
          "quirk", "pride", "tendency", "look", "age", "speech", "in_team")


def ledger():
    return read_json(PATH) or []


def due(day, M=None):
    """day 까지 시행된 기록. 시행일 순서, 같은 날이면 적힌 순서."""
    return sorted((m for m in (ledger() if M is None else M) if m["date"] <= day.isoformat()), key=lambda m: m["date"])


def seated(day, M=None):
    """{자리: 사람}. 처음 그대로인 자리는 담지 않는다."""
    out = {}
    for m in due(day, M):
        if m.get("to") and m.get("pid"):
            out[m["to"]] = m["pid"]
    return {s: p for s, p in out.items() if s != p}


def seat_of(pid, day, M=None):
    """그날 그 사람의 자리. 떠났으면 None."""
    for m in reversed(due(day, M)):
        if m.get("pid") == pid and (m.get("to") or m["kind"] == "계약 종료"):
            return m.get("to")
    return pid


def grades(day, M=None):
    """선임으로 올라간 사람들."""
    out = set()
    for m in due(day, M):
        if m["kind"] == "선임 승진":
            out.add(m["pid"])
        elif m["kind"] == "선임 해제":
            out.discard(m["pid"])
    return out


def teams(day, M=None):
    """HR이 나눈 팀 {방: [{name, members, lead}]} 과 합친 방 {없앤 방: 옮겨 간 방}"""
    split, into = {}, {}
    for m in due(day, M):
        if m["kind"] == "팀 분리":
            split[m["room"]] = m["teams"]
        elif m["kind"] == "팀 통합":
            split.pop(m["room"], None)
            if m.get("into"):
                into[m["room"]] = m["into"]
    return split, into


def closed(day, M=None):
    """HR이 없앤 자리들."""
    return {m["seat"] for m in due(day, M) if m["kind"] == "자리 폐지"}


def sound(M, seats):
    """한 사람은 한 자리에만, 한 자리에는 한 사람만. 시행일마다 모두 맞아야 기록에 올린다."""
    for d in sorted({m["date"] for m in M}):
        day = dt.date.fromisoformat(d)
        now = seated(day, M)
        who = [now.get(s, s) for s in seats]
        gone = {m["pid"] for m in due(day, M) if m["kind"] == "계약 종료"}
        if len(set(who)) != len(who) or gone & set(who):
            return False
    return True


def bundle(x):
    return {k: copy.deepcopy(x[k]) for k in FIELDS if k in x}


def title_of(x, senior, team):
    """직책 이름. 앞부분은 늘 자리의 이름 그대로다(다른 코드가 앞부분으로 분야를 알아본다)."""
    t = x["seat_title"]
    if senior:
        for w in ("리서치 어시스턴트", "애널리스트", "퀀트", "매니저"):
            if t.endswith(w):
                t = t[:-len(w)] + "선임 " + w
                break
        else:
            t += " 선임"
    return t + (f" 겸 {team['name']}장" if team and team["lead"] else "")


def put(staff, P, day, M=None):
    """명부의 자리마다 그날의 사람을 앉힌다. P: {pid: 신원}"""
    M = ledger() if M is None else M
    now, sen, (split, _) = seated(day, M), grades(day, M), teams(day, M)
    part = {i: {"id": f"{room}_t{k}", "name": t["name"], "lead": i == t["lead"]} for room, T in split.items() for k, t in enumerate(T) for i in t["members"]}
    track = {}
    for m in due(day, M):
        if m.get("pid"):
            track.setdefault(m["pid"], []).append({k: m[k] for k in ("date", "kind", "from_title", "to_title", "why") if m.get(k)})
    for x in staff:
        x.setdefault("seat_title", x["title"])
        x.setdefault("seat_base", x.get("power_base", x["power"]))
        pid = now.get(x["id"], x["id"])
        if x.get("pid") != pid:
            for k in FIELDS:
                x.pop(k, None)
            x.update(copy.deepcopy(P[pid]))
            x["pid"] = pid
        for k in ("grade", "team", "track"):
            x.pop(k, None)
        if pid in sen:
            x["grade"] = "선임"
        if x["id"] in part:
            x["team"] = part[x["id"]]
        if pid in track:
            x["track"] = track[pid]
        x["title"] = title_of(x, pid in sen, x.get("team"))
        x["power_base"] = min(99, x["seat_base"] + (4 if pid in sen else 0) + (8 if x.get("team", {}).get("lead") else 0))
    return staff


def past(P, day, M=None):
    """자리마다 예전에 앉았던 사람 [{id, until, person}]. 지난 날짜의 화면은 그때의 얼굴과 이름으로 보인다."""
    now, out = {}, []
    for m in due(day, M):
        if not (m.get("to") and m.get("pid")):
            continue
        s, old = m["to"], now.get(m["to"], m["to"])
        if old != m["pid"] and old in P:
            out.append({"id": s, "until": m["date"], "person": {"pid": old, **{k: P[old][k] for k in ("name", "look", "personality", "age") if k in P[old]}}})
        now[s] = m["pid"]
    return out


def roster_at(roster, day):
    """그날의 명부. 자정을 넘겨 어제를 마감할 때, 오늘 옮겨 온 사람이 어제 일을 하지 않게 한다."""
    M = ledger()
    now = seated(day, M)
    if all(now.get(x["id"], x["id"]) == x.get("pid", x["id"]) for x in roster["staff"]):
        return roster
    import habits
    import voice
    r = copy.deepcopy(roster)
    put(r["staff"], read_json(COMPANY / "people.json"), day, M)
    for x in r["staff"]:
        x["hours"] = habits.hours(x)
    voice.assign(r["staff"])
    return r


PER_PERSON = ("agents", "bonus", "warn", "counsel", "grades", "chance", "wished")


def reseat(st, day):
    """사내 상태(기분·평판·관계·경고·상담 차례)를 그날의 자리로 옮겨 적는다. 떠난 사람의 것은 지우고, 새로 온 사람은 처음 상태로 시작한다."""
    M = ledger()
    want, have = seated(day, M), st.get("seats", {})
    if want == have:
        return st
    S = set(want) | set(have)
    at = {have.get(s, s): s for s in S}  # 사람 → 지난 자리
    to = {at[want.get(s, s)]: s for s in S if want.get(s, s) in at}  # 지난 자리 → 새 자리
    mv = lambda s: to.get(s) if s in S else s
    for k in PER_PERSON:
        if k in st:
            st[k] = {mv(i): v for i, v in st[k].items() if mv(i)}
    rel = {}
    for k, v in st.get("rel", {}).items():
        a, b = (mv(i) for i in k.split("|"))
        if a and b:
            rel["|".join(sorted((a, b)))] = v
    st["rel"] = rel
    st["wishes"] = [{**w, "by": mv(w["by"])} for w in st.get("wishes", []) if mv(w["by"])]
    for a in st.get("awards", []):
        for w in a["winners"]:
            i = w.get("id")
            if i and mv(i) != i:
                if not mv(i):
                    w["left"] = (read_json(COMPANY / "people.json") or {}).get(have.get(i, i), {}).get("name", "떠난 직원")
                w["id"] = mv(i)
    st["seats"] = want
    return st
