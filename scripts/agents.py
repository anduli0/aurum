"""AI 직원 판단층. 규칙 대신 Claude(Claude Code 에이전트)가 직원 한 사람 한 사람으로서 그날의 행동을 스스로 정한다.

흐름 (하루 한 번, 아침):
  1. python scripts/agents.py brief      → data/agents/brief/<날짜>/<팀>.json  (팀별 상황 설명서)
  2. Claude Code 에이전트가 팀마다 brief 를 읽고 직원별 결정을 data/agents/decide/<날짜>/<팀>.json 에 쓴다
     (API가 아니라 Claude Code 세션의 에이전트로 돌린다. 지시문은 PROMPT)
  3. python scripts/agents.py check      → 형식 검사, 잘못된 id·긴 말풍선을 걸러 data/agents/decide/<날짜>/_merged.json
  4. society.simulate 가 결정을 읽어 실행한다. 코드는 시간·장소·빈 시간 같은 물리 규칙만 맡고, 결정이 없는 사람만 규칙으로 채운다.
"""
import datetime as dt
import json
import sys

from common import COMPANY, DATA, now_kst, read_json, write_json

ROOT = DATA / "agents"

PROMPT = """너는 AURUM이라는 주식 리서치 회사의 직원들이다. 아래 brief 파일의 직원 한 사람 한 사람이 되어, 오늘 하루를 각자 스스로 판단해 정한다.
규칙이 아니라 그 사람의 성격, 지금 기분과 스트레스, 최근 성과, 가까운 사람과 경쟁 상대, 오늘 일정, 회사 문화와 규율에 비추어 그 사람이라면 어떻게 할지를 정한다.
HR 문화: HR 부서 사람끼리는 직급을 떼고 서로 이름에 '님'을 붙여 부른다(예: "Miru님", "Jessie님"). 다른 부서와는 평소대로 직책으로 부른다.
지킬 것: 시장 수치는 brief 의 '오늘 소식'에 있는 것만 말한다(지어내지 않는다). 말풍선은 40자 이내, 존댓말, 사람은 직책으로 부른다. 차별하는 말은 쓰지 않는다.
말끝은 한 가지로: 존댓말로 시작했으면 그 대화가 끝날 때까지 존댓말이다. 말하는 문장을 "~했다.", "~이다."처럼 글말로 끝내지 않는다("~했습니다.", "~입니다."). 한 사람이 한 대화에서 높임과 낮춤을 섞지 않는다.
갈등도 자연스럽다: 안 맞는 사람, 서운한 일, 의견 충돌, 말다툼, 며칠 가는 냉기가 있어도 된다. 성격과 쌓인 일에 따라 그 사람답게 부딪치고, 억지로 화해시키거나 좋게 끝내지 않는다.
대화는 이어져야 한다: chats 에는 나와 상대가 주고받는 대화 한 편을 통째로 쓴다. 상대의 말을 받아서 묻고, 그 답에 다시 반응한다. 각자 자기 말만 하는 것은 대화가 아니다.
상대의 말투는 상대의 성격(같은 파일에 있으면 그 사람 정보)을 따른다. 6~10줄, 인사와 맞장구만으로 채우지 않는다.
대화: 진짜 사람처럼 주제와 말투를 넓게 쓴다. 일 얘기만 하지 말고 취미, 주말, 음식, 날씨, 출퇴근길, 요즘 읽는 것, 사내 소문, 오늘 시장 소식 등을 섞는다.
말투는 brief 의 speech 와 성격대로. 서로 다른 사람이 같은 문장을 쓰지 않는다(말끝, 어휘, 문장 길이, 농담의 결까지 다르게). 말투는 그 사람 성격대로(짧고 건조하게, 수다스럽게, 농담 섞어, 조심스럽게). 같은 문장 틀을 반복하지 않는다. 친한 동기끼리는 편한 존댓말도 된다.
근태와 눈치: 탕비실 커피는 자유롭게, 휴게실에서 오래 쉬는 것은 눈치를 본다. 성과가 나쁘면 기분이 드러나는 사람도 있고 참는 사람도 있다.
다시 판단할 때: brief 의 now 는 지금 시각이다. 이미 지난 일(today_so_far)은 바꿀 수 없고, 그 일을 보고 남은 하루를 다시 정한다(오전에 반려됐으면 기분, 점심 상대가 달라질 수 있다).
출력: decide 파일에 JSON 하나. {"team": 팀, "decided_by": "claude-code agent", "people": [ {직원 결정} ... ]}  brief 의 모든 직원을 빠짐없이.
직원 결정 형식:
{"id": "직원 id", "intent": "오늘의 생각과 계획 한 문장(60자 이내)",
 "coffee_with": ["같이 커피 마시고 싶은 직원 id", ...최대 2], "lunch_with": ["점심 같이 할 id", ...최대 3],
 "chats": [{"with": "coffee_with 또는 lunch_with 의 id", "topic": "주제 한 단어구", "lines": [["me", "내 말(40자 이내)"], ["you", "상대가 그 말을 받아 하는 말"], ["me", "그 답에 대한 반응"], ... 6~10줄]}, ...최대 2편],
 "topic": "대화 주제 한 단어구",
 "meeting_stance": "agree 또는 hold", "meeting_line": "회의에서 낼 판단 그 자체(60자 이내). 무엇을 어떻게 하자는지 들어 있어야 한다. '제 판단은 이렇습니다'처럼 내용 없는 말은 쓰지 않는다", "meeting_why": "그 판단의 이유. brief 에 있는 숫자나 사실(90자 이내)", "meeting_flip": "내 판단이 틀렸다고 볼 조건(70자 이내)",
 "dm": null 또는 {"to": "id", "lines": [["me", "메신저 대화창에 보낼 말"], ["you", "상대 답"], ... 2~8줄]},
 "memo": null 또는 {"to": "id", "title": "쪽지 제목(20자 이내)", "body": "쪽지 본문. 대화창보다 조금 격식 있게 한두 문장"},
 "request": null 또는 {"kind": "인력|교육|장비|일정", "text": "무엇이 왜 필요한지 한두 문장. 정말 필요할 때만 낸다. 받는 부서가 실제 상태를 보고 정한다"},
 "board": null 또는 {"cat": "칭찬|불만|제안|질문|잡담", "title": "제목", "body": "본문 두 문장 이내"},
 "rest": true 또는 false,
 "views": brief 에 forecast_task 가 있는 사람만. [{"ticker": 티커, "hz": "1m|3m|12m", "tilt": -2~2 정수(퀀트 기준보다 내릴지 올릴지, 0은 동의), "reason": "근거 한 줄(60자 이내, forecast_task 의 실제 수치만)"}]}
예측 의견은 회사 판단(하우스 뷰)에 파워로 가중돼 들어가고, 만기에 맞으면 평판·파워가 오르고 틀리면 깎인다. 근거 없이 세게 걸지 않는다.
coffee_with, lunch_with, dm.to 는 반드시 brief 의 candidates 에 있는 id 만 쓴다."""


def groups(roster):
    """판단 단위: 방(팀) 기준, 너무 크면 나눈다."""
    by = {}
    for s in roster["staff"]:
        by.setdefault(s["room"], []).append(s)
    out = {}
    for room, ss in by.items():
        ss.sort(key=lambda s: s["id"])
        for k in range(0, len(ss), 16):
            out[f"{room}" + (f"-{k // 16}" if len(ss) > 16 else "")] = ss[k:k + 16]
    return out


def brief(day=None):
    import society
    day = day or now_kst().date()
    roster = read_json(COMPANY / "roster.json")
    stocks = read_json(COMPANY / "universe.json")["stocks"]
    st = read_json(DATA / "society" / "state.json") or {}
    S = {s["id"]: s for s in roster["staff"]}
    soc = society.Society(roster, stocks)
    A = st.get("agents", {})
    rel = st.get("rel", {})
    inputs = read_json(DATA / "society" / "inputs" / f"{day.isoformat()}.json") or {}
    news = [it["text"] for it in inputs.get("items", [])]
    culture = read_json(COMPANY / "culture.json") or {}
    sched = {}
    ev = read_json(DATA / "events" / f"{(day - dt.timedelta(days=7)).isoformat()}.json")  # 지난주 같은 요일 일정으로 오늘의 대략적인 일정을 알려 준다
    for e in (ev or {}).get("demo", []):
        if e["type"] == "meeting" and e.get("title"):
            for i in [e["actor"], *e.get("with", [])]:
                sched.setdefault(i, []).append(f"{e['t'][11:16]} {e['title']}")
    done = {}  # 오늘 이미 공개된 일: 다시 판단할 때 반응하라고 사람별로 최근 몇 건을 준다
    for e in (read_json(DATA / "society" / "days" / f"{day.isoformat()}.json") or {}).get("events", []):
        for i in {e.get("actor"), e.get("target"), *(e.get("with_") or e.get("with") or [])}:
            if i in S:
                done.setdefault(i, []).append(f"{e['t'][11:16]} {e.get('text', '')}"[:70])
    import quant
    task = {}  # 종목팀 직원에게 담당 종목의 퀀트 기준 예측과 최근 실제 수치를 준다
    for t in {x for st_ in roster["staff"] for x in st_.get("cover") or []}:
        last = {}
        for r in quant.read_ledger(t):
            last[r["hz"]] = r
        if last:
            task[t] = {hz: {k: last[hz][k] for k in ("base", "median", "lo", "hi", "p_up")} for hz in ("1m", "3m", "12m") if hz in last}
    out = ROOT / "brief" / day.isoformat()
    n = 0
    for g, ss in groups(roster).items():
        people = []
        for s in ss:
            i, a = s["id"], A.get(s["id"], {})
            mine = sorted(((k, v) for k, v in rel.items() if i in k.split("|")), key=lambda kv: -kv[1]["aff"])
            other = lambda k: next(x for x in k.split("|") if x != i)
            close = [{"id": other(k), "title": S[other(k)]["title"], "aff": v["aff"]} for k, v in mine[:5] if other(k) in S]
            rivals = [{"id": other(k), "title": S[other(k)]["title"], "riv": v["riv"]} for k, v in sorted(mine, key=lambda kv: -kv[1]["riv"])[:2] if v["riv"] >= 40 and other(k) in S]
            same_floor = [x for x in roster["staff"] if x["room"] == s["room"] and x["id"] != i][:6]
            cross = [x for x in roster["staff"] if x["dept"] != s["dept"] and not x.get("branch")]
            cross = cross[(sum(map(ord, i)) * 7 % max(1, len(cross) - 6)):][:6] if not s.get("branch") else []
            cand = {c["id"]: c["title"] for c in close} | {x["id"]: x["title"] for x in same_floor + cross}
            people.append({"id": i, "title": s["title"], "rank": s["rank"], "dept": s["dept"], "gender": s["look"]["g"],
                           "personality": s["personality"], "work_style": s["work_style"], "strength": s["strength"], "weakness": s["weakness"], "duties": s.get("duties"), "hobby": s["hobby"], "quirk": s["quirk"],
                           "tendency": s["tendency"], "speech": s.get("speech") or f"{s['voice']['reg']} 말투. 말을 꺼낼 때 " + ", ".join(s["voice"]["open"]) + " 같은 버릇이 있다", "mood": a.get("mood"), "stress": a.get("stress"), "reputation": a.get("rep"),
                           "market_view": a.get("view"), "recent": {"approved": a.get("ok", 0), "rejected": a.get("no", 0), "praised": a.get("praise", 0)},
                           "close": close, "rivals": rivals, "schedule_hint": sched.get(i, [])[:4], "today_so_far": done.get(i, [])[-6:], "forecast_task": {t: task[t] for t in s.get("cover") or [] if t in task} if s["rank"] in ("과장", "수석 애널리스트", "애널리스트") else None, "branch": s.get("branch"),
                           "candidates": cand})
        write_json(out / f"{g}.json", {"date": day.isoformat(), "now": now_kst().strftime("%H:%M") if day == now_kst().date() else "07:00", "team": g, "instructions": PROMPT, "news_today": news,
                                       "culture": {"motto": culture.get("motto"), "credo": culture.get("credo")}, "people": people})
        n += 1
    return n


def script(lines, least):
    """[["me", 말], ["you", 말], ...] 형식만 남긴다. 두 사람이 모두 말하고 least 줄 이상이어야 대화로 친다."""
    out = [[w, str(t)[:48]] for w, t in (x for x in lines or [] if isinstance(x, (list, tuple)) and len(x) == 2) if w in ("me", "you") and str(t).strip()][:12]
    return out if len(out) >= least and (least < 2 or {w for w, _ in out} == {"me", "you"}) else []


def check(day=None):
    """결정 파일 검사와 합치기. 잘못된 id·후보 밖 상대·긴 말은 걸러 낸다."""
    day = day or now_kst().date()
    roster = {s["id"]: s for s in read_json(COMPANY / "roster.json")["staff"]}
    d = ROOT / "decide" / day.isoformat()
    merged, bad = {}, []
    for f in sorted(d.glob("*.json")) if d.exists() else []:
        if f.name.startswith("_"):
            continue
        try:
            x = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:
            bad.append(f"{f.name}: JSON 오류 {e}")
            continue
        b = read_json(ROOT / "brief" / day.isoformat() / f.name) or {"people": []}
        cands = {p["id"]: set(p["candidates"]) for p in b["people"]}
        for p in x.get("people", []):
            i = p.get("id")
            if i not in roster:
                bad.append(f"{f.name}: 없는 직원 {i}")
                continue
            ok = cands.get(i, set(roster))
            clean = {"intent": str(p.get("intent", ""))[:80], "topic": str(p.get("topic", ""))[:20],
                     "coffee_with": [c for c in p.get("coffee_with", []) if c in ok and c in roster][:2],
                     "lunch_with": [c for c in p.get("lunch_with", []) if c in ok and c in roster][:3],
                                          "meeting_stance": "hold" if p.get("meeting_stance") == "hold" else "agree", "meeting_line": str(p.get("meeting_line", ""))[:70], "meeting_why": str(p.get("meeting_why", ""))[:110], "meeting_flip": str(p.get("meeting_flip", ""))[:90],
                     "rest": bool(p.get("rest"))}
            dm = p.get("dm")
            if isinstance(dm, dict) and dm.get("to") in ok and dm.get("to") in roster:
                clean["dm"] = {"to": dm["to"], "text": str(dm.get("text", ""))[:40], "lines": script(dm.get("lines"), 2)}
            rq = p.get("request")
            if isinstance(rq, dict) and rq.get("kind") in ("인력", "교육", "장비", "일정") and rq.get("text"):
                clean["request"] = {"kind": rq["kind"], "text": str(rq["text"])[:160]}
            mm = p.get("memo")
            if isinstance(mm, dict) and mm.get("to") in ok and mm.get("to") in roster and mm.get("body"):
                clean["memo"] = {"to": mm["to"], "title": str(mm.get("title") or "쪽지")[:24], "body": str(mm["body"])[:160]}
            clean["chats"] = [{"with": c["with"], "topic": str(c.get("topic", ""))[:20], "lines": script(c.get("lines"), 4)} for c in p.get("chats") or []
                              if isinstance(c, dict) and c.get("with") in ok and c.get("with") in roster and script(c.get("lines"), 4)][:2]
            bd = p.get("board")
            if isinstance(bd, dict) and bd.get("cat") in ("칭찬", "불만", "제안", "질문", "잡담"):
                clean["board"] = {"cat": bd["cat"], "title": str(bd.get("title", ""))[:40], "body": str(bd.get("body", ""))[:160]}
            mine = set(roster[i].get("cover") or [])
            clean["views"] = [{"ticker": v["ticker"], "hz": v["hz"], "tilt": max(-2, min(2, int(v["tilt"]))), "reason": str(v.get("reason", ""))[:80]}
                              for v in p.get("views") or [] if isinstance(v, dict) and v.get("ticker") in mine and v.get("hz") in ("1m", "3m", "12m")
                              and isinstance(v.get("tilt"), (int, float)) and v.get("reason")][:6]
            merged[i] = clean
    seen = {}  # 다른 사람이 똑같은 말을 쓰면 문제로 적는다 (다시 맡길 때 참고)
    for i, p in merged.items():
        for t in [p["meeting_line"], p["intent"], *(x for c in p.get("chats", []) for w, x in c["lines"] if w == "me")]:
            if len(t) > 8 and seen.setdefault(t, i) != i:
                bad.append(f"{i}: {seen[t]} 과 같은 문장 '{t[:20]}'")
    out = {"date": day.isoformat(), "decided_at": now_kst().strftime("%H:%M"), "by": "Claude Code agents", "people": merged, "problems": bad,
           "coverage": f"{len(merged)}/{len(roster)}"}
    write_json(d / "_merged.json", out)
    return out


def load(day):
    return read_json(ROOT / "decide" / day.isoformat() / "_merged.json")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "brief"
    day = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else None
    if cmd == "brief":
        print("brief", brief(day), "팀")
    elif cmd == "check":
        r = check(day)
        print("결정", r["coverage"], "문제", len(r["problems"]))
        for b in r["problems"][:10]:
            print(" -", b)
