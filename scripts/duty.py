"""주말 당직. 사람이 있는 층마다, 해외 지사마다 한 사람씩 HR이 정해 토요일과 일요일 낮을 지킨다 (취업규칙 제6조, 오너 지시 2027-01-02).

- 고르는 법: 당직을 적게 선 사람, 덜 지친 사람부터. 임원과 야간조는 빼고, 들어온 지 2주가 안 된 사람은 뒤로 미루며, 한 사람이 이틀을 서지 않는다.
- 하는 일: 층을 돌아보고, 그 층 사람들이 맡은 일에 실제로 벌어진 것(issues.py) 가운데 큰 것을 확인해 담당자에게 알린다. 없으면 없다고 일지에 적는다.
해외 지사는 현지 시각으로 선다."""
import datetime as dt

import issues
from common import COMPANY, read_json, rng

MARK = "주말 당직"
TOP = ("회장", "부회장", "C-Level", "연구소장", "부소장", "감사본부장", "과장", "지사장")
ONLY = {"9F": ("comp_",), "2F": ("hr_",), "B1": ("admin_", "records_"), "1F": ("client_",)}  # 그 층에서 당직을 설 수 있는 자리
BIG = 10  # 이보다 무거운 이슈는 쉬는 담당자에게 알린다
IN, OUT = 9 * 60 + 10, 18 * 60


def is_duty(why):
    return str(why or "").startswith(MARK)


def places(S):
    """{층이나 지사: 그곳 사람들}"""
    floor = {r["id"]: f["id"] for f in read_json(COMPANY / "floors.json")["floors"] for r in f["rooms"]}
    out = {}
    for i, s in S.items():
        out.setdefault(s.get("branch") or floor.get(s["room"]), []).append(i)
    out.pop(None, None)
    return out


def pick(D, day, taken, kept=()):
    """그날의 당직 {id: 까닭}. kept: 이미 지키는 사람이 있는 곳."""
    out, fresh = {}, (dt.date.fromisoformat(day) - dt.timedelta(days=14)).isoformat()
    for p, ids in sorted((p, ids) for p, ids in places(D.S).items() if p not in kept):
        can = [i for i in ids if i not in taken and D.S[i]["rank"] not in TOP and not any(D.S[i].get(k) for k in ("nights", "away")) and i.startswith(ONLY.get(p, ("",)))]
        if can:
            i = min(can, key=lambda i: (D.S[i].get("joined", "") > fresh, D.A[i].get("duty", 0), round(D.A[i]["stress"], 1), rng("duty", day, i).random()))
            D.A[i]["duty"] = D.A[i].get("duty", 0) + 1
            taken.add(i)
            out[i] = f"{MARK} ({D.S[i]['title'].split(' ')[0]} 지사)" if D.S[i].get("branch") else f"{MARK} ({p})"
    return out


def fill(D):
    """층마다 당직을 두기 전에 정해진 주말이면, 토요일에 HR이 일요일 당직을 더 정한다."""
    W = D.st.get("weekend") or {}
    sund = (D.day + dt.timedelta(days=1)).isoformat()
    if D.wd != 5 or W.get("floors") or sund not in W.get("days", {}):
        return
    hr = next((i for i in W["days"].get(D.day.isoformat(), []) if i.startswith("hr_")), "hr_3")
    P, old = places(D.S), {}
    for i in W["days"][sund]:  # 먼저 정해 둔 당직은 그 층을 지킨다
        if i in D.S and is_duty(W["why"].get(i)):
            p = next(k for k, ids in P.items() if i in ids)
            old[i] = f"{MARK} ({p})"
    new = pick(D, sund, set(W["why"]), {w[len(MARK) + 2:-1] for w in old.values()})
    W["why"].update(old)
    W["why"].update(new)
    W["days"][sund] = sorted({*W["days"][sund], *new})
    W["floors"] = True
    m, iso = 15 * 60, D.day.isoformat()
    here = [i for i in new if not D.S[i].get("branch")]
    D.say(m, "인사", f"[당직 보강] 주말에 비는 층이 없게 일요일 당직 {len(new)}명을 더 정했다. 본사와 연구소 {len(here)}명, 해외 지사 {len(new) - len(here)}명.", [hr])
    D.notices.append({"t": f"{iso}T15:00+09:00", "cat": "인사", "title": f"[인사] 일요일 당직 {len(new)}명", "table": {"head": ["곳", "당직"], "rows": [[w[len(MARK) + 2:-1], D.S[i]["title"]] for i, w in new.items()]},
                      "body": "주말에도 일이 생기면 처리할 사람이 층마다, 지사마다 한 명은 있어야 한다. 이번 일요일부터 그렇게 한다. 시간은 09:10부터 18:00까지이고 해외 지사는 현지 시각을 따른다. 다음 주부터는 금요일에 함께 알린다."})
    for k, i in enumerate(new):
        D.memo(m + 2 + k // 3, hr, i, "일요일 당직 안내", f"내일 {'현지 시각 ' if D.S[i].get('branch') else ''}09:10부터 18:00까지 당직을 부탁드립니다. 갑자기 알려 드려 죄송합니다. 어려우시면 바로 답해 주세요. 바꿀 사람을 찾겠습니다.")


def _top(D, ids):
    """그 층 사람들이 맡은 일 가운데 가장 큰 것 (무게, 담당자, 문장)."""
    L = [(w, i, x) for i in ids if not i.endswith("_ra") for w, _, x in issues.of(D.S[i], D.soc.stocks)[:1]]
    return max(L, key=lambda x: (x[0], x[1]), default=None)


def work(D):
    """당직의 하루. 현지의 주말이면 어느 날이든 돈다 (샌프란시스코의 일요일 낮은 서울의 월요일 새벽이다)."""
    W = D.st.get("weekend") or {}
    P = places(D.S)
    kept, seen = [], set()
    for back in (0, 1):
        ld = D.day - dt.timedelta(days=back)
        for i in W.get("days", {}).get(ld.isoformat(), []):
            s = D.S.get(i)
            if not s or not is_duty(W["why"].get(i)) or (back and not s.get("branch")):
                continue
            off = (s.get("tz_off") or 0) * 60 + back * 1440
            jit = rng("duty", ld.isoformat(), i).randint(0, 6)
            at = lambda m: m + jit - off

            def add(m, text, dur, tag="당직"):
                a, b = max(0, int(at(m))), min(1439, int(at(m)) + dur)  # 서울의 자정을 넘기는 일은 이틀에 나눠 적는다
                if b - a > 3:
                    D.add(a, "work_start", i, None, text, dur=b - a, tag=tag)
            if s.get("branch"):
                add(IN, "현지 주말 소식과 본사에서 넘어온 것을 봅니다.", 306)  # 지사 사람은 일이 잡힌 동안만 화면에 있으니 하루를 빈틈없이 잇는다
                add(14 * 60 + 20, "현지 신문과 당국 발표를 한 번 더 훑습니다.", 171)
                add(17 * 60 + 15, "당직 일지를 적습니다. 월요일 아침 회의에 넘깁니다.", 45)
                continue
            p = next(k for k, ids in P.items() if i in ids)
            add(IN, f"{p} 전체를 한 바퀴 돌고 밤사이 들어온 것을 봅니다.", 45)
            x = _top(D, [j for j in P[p] if j != i])
            if x and x[0] >= BIG and x[2] not in seen:
                seen.add(x[2])
                add(10 * 60 + 20, x[2].split(". ")[0].rstrip(".") + ".", 40, "당직 확인")
                D.memo(at(11 * 60 + 5), i, x[1], "당직 확인", f"{x[2].rstrip('.')}. 주말 사이에 더 커지면 바로 연락드리고, 그대로면 월요일 첫 일로 보시면 됩니다.")
                kept.append((i, p, x[1]))
            add(14 * 60 + 20, "오후 점검입니다. 새로 들어온 소식이 있는지 봅니다.", 40)
            add(17 * 60 + 15, "당직 일지를 적고 문단속을 합니다.", 35)
    on = {i for i in W.get("days", {}).get(D.day.isoformat(), []) if i in D.S and is_duty(W["why"].get(i)) and not D.S[i].get("branch")}
    n = sum(bool(on & set(ids)) for ids in P.values())
    if n and D.wd >= 5:
        D.say(OUT - 4, "근무", f"[당직 일지] 본사와 연구소 {n}개 층을 지켰다. " + (f"담당자에게 알린 것 {len(kept)}건: " + ", ".join(f"{p} → {D.S[o]['title']}" for _, p, o in kept[:6]) + ". 나머지 층은 특이사항 없음." if kept else "특이사항 없음."), [i for i, *_ in kept[:5]])
