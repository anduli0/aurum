"""주말 당직. 사람이 있는 층마다, 해외 지사마다 한 사람씩 HR이 정해 토요일과 일요일 낮을 지킨다 (취업규칙 제6조, 오너 지시 2027-01-02).

- 고르는 법: 당직을 적게 선 사람, 덜 지친 사람부터. 임원과 야간조는 빼고, 들어온 지 2주가 안 된 사람은 뒤로 미루며, 한 사람이 이틀을 서지 않는다.
- 하는 일: 층을 돌아보고, 그 층 사람들이 맡은 일에 실제로 벌어진 것(issues.py) 가운데 큰 것을 확인해 담당자에게 알린다. 없으면 없다고 일지에 적는다.
해외 지사는 현지 시각으로 선다.
- 비상 호출 (오너 지시 2027-01-02): 쉬는 날 급한 일이 나면 당직이 전화하고, 불린 담당자는 집에서 메신저로 일을 받는다. 급한 일은 지어내지 않는다: 회사·당국이 어제나 오늘 낸 큰 발표(newsroom)와 파급력이 큰 발언(statements)뿐이다.
  불린 사람의 일은 에이전트가 실제로 한다(python scripts/duty.py calls → 사업 자료철). 자료철에 새 원문이 들어온 뒤에만 끝났다고 답한다.
기록: data/society/calls.json {날짜: [{m, duty, who, ticker, what, url, done}]}"""
import datetime as dt
import re

import issues
from chatter import josa
from common import COMPANY, DATA, read_json, rng, write_json

MARK = "주말 당직"
TOP = ("회장", "부회장", "C-Level", "연구소장", "부소장", "감사본부장", "과장", "지사장")
ONLY = {"9F": ("comp_",), "2F": ("hr_",), "B1": ("admin_", "records_"), "1F": ("client_",)}  # 그 층에서 당직을 설 수 있는 자리
BIG = 10  # 이보다 무거운 이슈는 쉬는 담당자에게 알린다
IN, OUT = 9 * 60 + 10, 18 * 60
CALLS, MAX_CALLS, HEAVY = DATA / "society" / "calls.json", 3, 12  # HEAVY: 이보다 파급력이 큰 발언이면 부른다
# 쉬는 날에도 담당자를 부를 만한 발표: (제목에 있는 말, 우리말, 먼저 부를 자리 0 수석 1 재무 2 사업)
URGENT = [(r"(quarter|full.year|fiscal).*(results|earnings)|(results|earnings).*(quarter|full.year|fiscal)|preliminary results", "실적 발표", 1), (r"guidance|outlook", "전망 변경", 1), (r"deliveries", "인도량 발표", 2), (r"\brecall\b", "리콜", 2),
          (r"to acquire|acquisition of|\bmerger\b", "인수·합병 발표", 0), (r"\bfda\b|european commission approves|approv(es|ed|al)", "승인 소식", 2), (r"phase 3.*(meets|results|fail|miss|superior)|(meets|fail|miss).*primary endpoint", "임상 결과", 2),
          (r"(ceo|cfo|chief (executive|financial)).*(step|transition|appoint|retire|resign|depart)|(appoints|names).*(ceo|cfo|chief (executive|financial))", "경영진 교체", 0)]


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


def calls(day):
    return (read_json(CALLS) or {}).get(day, [])


def _urgent(stocks, since):
    """어제와 오늘 생긴 급한 일 [(무게, 종목, 무슨 일, 주소, 먼저 부를 자리)]"""
    import newsroom
    import statements
    out = []
    for s in stocks:
        for x in newsroom.load(s["ticker"]):
            k = next(((w, n) for rx, w, n in URGENT if re.search(rx, x["title"], re.I)), None) if x["at"] >= since and x["who"] != "미국 임상시험 등록처" else None
            if k:
                out.append((20, s, f"{x['who']} {k[0]} ({int(x['at'][5:7])}월 {int(x['at'][8:])}일)", x["url"], k[1]))
    for name, L in statements.load().items():
        for x in L:
            w = statements.weight(x)
            for t in list(x["hits"])[:1] if w >= HEAVY and x["at"] >= since else ():
                out += [(w, s, f"{name}의 말. {x['claim'].rstrip('.')}", x["url"], 0) for s in stocks if s["ticker"] == t]
    return sorted(out, key=lambda x: -x[0])


def watch(now, stocks):
    """쉬는 날 낮, 급한 일이 새로 났으면 당직이 담당자를 부른다. 한 번 적은 호출은 바꾸지 않는다. 돌려주는 것: 이번에 새로 적은 수"""
    import attend
    import business
    day, m, n = now.date().isoformat(), now.hour * 60 + now.minute, 0
    if now.weekday() < 5 or not IN + 20 <= m <= OUT - 30:
        return 0
    A = read_json(CALLS) or {}
    L, old = A.setdefault(day, []), {(c["ticker"], c["url"]) for v in A.values() for c in v}
    W = (read_json(DATA / "society" / "state.json") or {}).get("weekend") or {}
    S = {s["id"]: s for s in read_json(COMPANY / "roster.json")["staff"]}
    crew, off = set(W.get("days", {}).get(day, [])), attend.load(now.date())
    on = [i for i in crew if i in S and is_duty(W["why"].get(i)) and not S[i].get("branch")]
    near = lambda who: next((i for p, ids in places(S).items() if who in ids for i in on if i in ids), min(on))  # 그 층의 당직이 먼저고, 없으면 다른 층의 당직이 건다
    for c in L:  # 불린 사람이 원문을 자료철에 넣었으면 끝난 것이다
        if "done" not in c:
            x = next((x for x in (read_json(business.ROOT / f"{c['ticker']}.json") or {}).get("items", []) if x["h"] not in c["had"] and x["on"] >= day), None)
            if x:
                c["done"], n = {"m": m + 2, "fact": business.ko(x["fact"]).split(". ")[0]}, n + 1
    for _, s, what, url, role in _urgent(stocks, (now.date() - dt.timedelta(days=1)).isoformat()) if on else ():
        if len(L) >= MAX_CALLS:
            break
        if (s["ticker"], url) in old or s["ticker"] in {c["ticker"] for c in L}:
            continue
        T = [s["team"][role], *s["team"]]
        if m < 11 * 60 and crew & set(T):  # 그 팀이 이미 나와 있다
            continue
        who = next((i for i in T if i in S and not S[i].get("away") and i not in off), None)
        if who:
            I = (read_json(business.ROOT / f"{s['ticker']}.json") or {}).get("items", [])
            L.append({"m": m + 3 + 9 * sum(c["m"] >= m for c in L), "duty": near(who), "who": who, "ticker": s["ticker"], "name": s["name"], "what": what, "url": url, "had": [x["h"] for x in I]})
            n += 1
    if n:
        write_json(CALLS, {k: A[k] for k in sorted(A)[-12:]})
    return n


def ring(D):
    """오늘의 비상 호출: 당직의 전화, 메신저로 주고받은 말, 일을 마친 답."""
    for c in calls(D.day.isoformat()):
        a, b, r = c["duty"], c["who"], rng("call", D.day.isoformat(), c["ticker"])
        if a not in D.S or b not in D.S:
            continue
        P = set(D.S[b].get("personality", []))
        yes = ("네, 바로 보겠습니다. 원문부터 열어 확인하고 숫자를 맞춰 보겠습니다." if P & {"꼼꼼함", "완벽주의", "원칙주의", "신중함", "모범생"} else "그거 나올 줄 알았어요. 집에서 바로 봅니다." if P & {"열정적", "승부욕 강함", "경쟁적", "대담함", "끈질김"} else
               "쉬는 날인데… 네, 이건 봐야죠. 노트북 켰습니다." if P & {"츤데레", "직설적", "자유분방", "쿨함", "고집 셈"} else "연락 주셔서 고맙습니다. 지금 집이라 바로 볼 수 있어요.")
        D.add(c["m"], "work_start", a, None, f"(전화) {D.S[b]['title']}께 급한 일로 연락드립니다.", dur=4, tag="통화 중")
        D.dm(c["m"] + 5, a, b, [(a, f"쉬시는데 죄송합니다. {c['what']} 건입니다. 급해 보여서 전화드렸어요. {c['url']}"), (b, yes), (a, r.choice(["고맙습니다. 저는 자리에서 다른 소식을 계속 보겠습니다.", "네, 필요한 것 있으면 여기로 말씀 주세요. 당직은 여섯 시까지 있습니다."]))])
        D.say(c["m"] + 6, "근무", f"[비상 호출] {josa(D.S[a]['title'], '이', '가')} 쉬고 있던 {D.S[b]['title']}에게 전화해 일을 맡겼다. {c['what']}.", [a, b])
        D.A[b]["stress"] = min(1, D.A[b]["stress"] + .03)  # 쉬는 날 불려 나온 값
        if c.get("done"):
            D.dm(c["done"]["m"], b, a, [(b, f"확인했습니다. {c['done']['fact'].rstrip('.')}. 자료철에 원문과 함께 넣었고, 월요일 노트에 반영하겠습니다."), (a, "고생하셨습니다. 당직 일지에 적어 두겠습니다. 편히 쉬세요.")])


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


if __name__ == "__main__":
    from common import now_kst
    for c in calls(now_kst().date().isoformat()):
        if "done" not in c:
            print(c["ticker"], "|", c["who"], "|", c["what"], "|", c["url"])
