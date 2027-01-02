"""임시 조직(TF). 부서가 달라도 함께 풀 일이 있으면 HR과 협의해 꾸린다 (취업규칙 제22조).

- 제안은 직원 에이전트가 낸다(그날 결정의 tf). 필요가 없으면 아무도 내지 않고, 그러면 TF도 없다.
- HR(CPO)이 실제 상태를 보고 정한다: 두 부서 이상이 걸린 일인가, 그 사람들이 이미 다른 TF에 있지 않은가, 지금 도는 TF가 너무 많지 않은가.
- 꾸려지면 기한 동안 날마다 TF 회의를 하고, 기한이 차면 해산해 저마다 원래 자리로 돌아간다. 자리와 소속은 바뀌지 않는다.
기록: data/society/tf.json (추가 전용)"""
import datetime as dt

from common import DATA, read_json, write_json

PATH = DATA / "society" / "tf.json"
ROOMS = ("f3_meeting", "f4_meeting", "f5_meeting", "edu_room")
MAX = 2  # 한꺼번에 도는 TF


def _workday(d, n=0):
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    for _ in range(n):
        d += dt.timedelta(days=1)
        while d.weekday() >= 5:
            d += dt.timedelta(days=1)
    return d


def active(day, L=None):
    iso = day.isoformat()
    return [t for t in (read_json(PATH) or [] if L is None else L) if t["start"] <= iso <= t["end"]]


def of(i, day):
    """이 사람이 지금 들어가 있는 TF (직원 brief 에 들어간다)"""
    return next(({"name": t["name"], "task": t["task"], "lead": t["lead"], "until": t["end"]} for t in active(day) if i in (t["lead"], *t["members"])), None)


def decide(lead, p, S, running):
    """HR의 판단. 돌려주는 것: (꾸릴지, 이유)"""
    team = [lead, *p["members"]]
    if len({S[i]["dept"] for i in team}) < 2:
        return False, "한 부서 안의 일입니다. 팀 안에서 푸는 편이 빠릅니다."
    busy = [S[i]["title"] for i in team if any(i in (t["lead"], *t["members"]) for t in running)]
    if busy:
        return False, f"{busy[0]}이(가) 이미 다른 TF에 있습니다. 그 일이 끝난 뒤에 다시 보겠습니다."
    if len(running) >= MAX:
        return False, f"지금 도는 TF가 {len(running)}곳입니다. 하나가 끝나면 꾸리겠습니다."
    return True, f"{len({S[i]['dept'] for i in team})}개 부서가 함께 풀 일이 맞습니다. 본업은 각 팀장과 조정해 두겠습니다."


def step(D, room_busy):
    S, iso, L = D.S, D.day.isoformat(), read_json(PATH) or []
    if D.wd < 5 and "hr_0" in S:
        for k, (i, d) in enumerate(sorted(D.ai.items())):
            p = d.get("tf")
            if not p or i not in S or any(t["id"] == f"{iso}-{i}" for t in L):
                continue
            p = {**p, "members": [x for x in p["members"] if x in S and x != i]}
            if len(p["members"]) < 2:
                continue
            ok, why = decide(i, p, S, active(D.day, L) + [t for t in L if t["start"] > iso])
            m, names = 11 * 60 + k % 5 * 12, ", ".join(S[x]["title"] for x in p["members"])
            D.memo(m, i, "hr_0", f"TF 제안: {p['name']}", f"{p['task']} {p['why']} 기간은 근무일 {p['days']}일, 함께할 사람은 {names}입니다.", cc=p["members"])
            D.add(m + 18, "consult", "hr_0", i, "TF 제안 건으로 왔습니다.", dur=8, tag="TF 협의", dlg=[["A", f"{p['name']} TF 제안 읽었습니다. 맡을 일과 기한부터 확인하죠."], ["B", p["task"]], ["A", why]])
            D.memo(m + 30, "hr_0", i, f"Re: TF 제안: {p['name']}", why, cc=p["members"])
            if ok:
                start = _workday(D.day, 1)
                t = {"id": f"{iso}-{i}", "name": p["name"], "task": p["task"], "why": p["why"], "lead": i, "members": p["members"], "decided": iso, "start": start.isoformat(), "end": _workday(start, p["days"] - 1).isoformat()}
                L.append(t)
                write_json(PATH, L)
                D.notices.append({"t": f"{iso}T{(m + 35) // 60:02d}:{(m + 35) % 60:02d}+09:00", "cat": "인사", "title": f"[HR] {p['name']} TF 구성",
                                  "body": f"{S[i]['title']}의 제안으로 {t['start']}부터 {t['end']}까지 임시 조직을 둔다. 맡을 일: {p['task']} 구성: {S[i]['title']}(리더), {names}. 소속과 자리는 그대로이고, 기한이 차면 해산한다."})
                D.say(m + 35, "인사", f"[HR] {p['name']} TF를 꾸렸다. 리더 {S[i]['title']}, {len(p['members']) + 1}명.", ["hr_0", i, *p["members"]])
    for t in active(D.day, L):
        team = [x for x in t["members"] if x in S]
        if t["lead"] not in S or len(team) < 2 or D.wd >= 5:
            continue
        room = next((x for x in ROOMS if not room_busy(D, x, 13 * 60 + 30, 25)), ROOMS[0])
        D.add(13 * 60 + 30, "meeting", t["lead"], room, f"{t['name']} TF, 오늘 한 것과 막힌 것부터 보겠습니다.", dur=25, with_=team, title=f"{t['name']} TF 회의", kind="TF")
        if t["end"] == iso:
            D.notices.append({"t": f"{iso}T17:00+09:00", "cat": "인사", "title": f"[HR] {t['name']} TF 해산", "body": f"{t['start']}부터 맡은 일을 마쳤다. 구성원은 내일부터 원래 업무로 돌아간다. 맡았던 일: {t['task']}"})
            D.say(17 * 60, "인사", f"[HR] {t['name']} TF가 기한을 채워 해산했다.", ["hr_0", t["lead"], *team])
