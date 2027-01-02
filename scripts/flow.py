"""회사 리포트의 보고 절차. 문서 한 건이 단계를 하나씩 거친다: 기안(작성자가 자료를 받아 초안을 쓴다) → 검토 → 수정(수정본) → 협조 → 결재 → 발행.

- 앞 단계의 결과물(그때의 본문과 의견)이 다음 단계의 입력이다. 앞 단계가 끝나지 않으면 다음 단계는 열리지 않는다.
- 단계마다 처리한 사람, 실제 처리 시각, 오간 말, 의견, 고친 문장(전/후)을 기록한다. 결재가 끝나야 최종본이 발행된다.
- 처리 방법은 두 가지다.
    에이전트: python scripts/flow.py todo 로 지금 차례인 문서를 받아, 맡은 사람으로서 읽고 decide 파일을 쓴 뒤 apply
    스크립트: 예정 시각이 지나도 에이전트 결정이 없으면 같은 자리에서 실제 검사(금지 표현, 긴 문장, 빠진 설명, 각주와 출처)로 처리
- 담당자가 사무실에 있을 때만 그 단계를 처리한다(here). 출근 전, 퇴근 뒤, 연차, 쉬는 주말이면 문서는 그 사람을 기다린다 (오너 지시 2027-01-02).
- 고친 문장에 원문과 확인 자료에 없는 숫자가 들어가면 받아들이지 않는다.

진행 중 문서: data/reports/_flow/<id>.json   반려: data/reports/_held/   발행: data/reports/<종류>/"""
import datetime as dt
import re
import sys

import pictures
from common import API, COMPANY, DATA, DISCLAIMER, now_kst, read_json, write_json

ROOT = DATA / "reports"
FLOW = ROOT / "_flow"
STEP = ["기안", "검토", "수정", "협조", "결재"]
EDITIONS = {"아침판": 8 * 60 + 30, "낮판": 12 * 60 + 30, "오후판": 16 * 60 + 30}  # 정규 발행 시각 (KST, 오너 지시)
LEAD = {"기안": 80, "검토": 60, "수정": 45, "협조": 30, "결재": 15}  # 발행 몇 분 전에 그 단계를 할지
LAST = {"기안": 39, "검토": 37, "수정": 28, "협조": 26, "결재": 6}  # 발행 몇 분 전까지 담당 에이전트가 못 쓰면 규칙이 대신하나. 에이전트는 매시 40분에 일하니 발행 39분 전부터는 기다릴 것이 없다
EDGE = {"검토": 16, "수정": 12, "협조": 6, "결재": 2}  # 줄이 길어도 발행 몇 분 전에는 이 단계를 마친다


def edition_of(kind, rid, tickers):
    """어느 판에 싣는가: 발언·연구 노트는 낮, 파리 종목은 파리 개장 전, 나머지는 출근길."""
    if kind in ("research", "industry") or rid.startswith("voices"):
        return "낮판"
    if kind == "notes" and tickers:
        paris = {s["ticker"] for s in (read_json(COMPANY / "universe.json") or {"stocks": []})["stocks"] if s.get("market") == "FR" or s.get("currency") == "EUR"}
        if tickers[0] in paris:
            return "오후판"
    return "아침판"


def slot(now, want=None, need=55):
    """need 분 뒤에 오는 첫 정규 발행 시각. want: 그날 그 판보다 앞서 싣지 않는다."""
    t, first = now + dt.timedelta(minutes=need), EDITIONS.get(want, 0)
    for d in range(5):
        for name, m in EDITIONS.items():
            x = (now + dt.timedelta(days=d)).replace(hour=m // 60, minute=m % 60, second=0, microsecond=0)
            if x.weekday() < 5 and x >= t and (d or m >= first):  # 결재할 사람이 쉬는 주말에는 내지 않는다
                return name, x


def schedule(now, out, steps=STEP, first=None):
    """단계마다의 예정 시각. 오늘 나갈 문서는 발행 시각에서 거꾸로 세고, 다음 날 나갈 문서는 오늘 퇴근 전에 마칠 수 있으면 오늘 차례로 한다.
    담당 에이전트는 매시 40분에 일하므로 오늘의 첫 차례는 다음 50분이다. first: 이미 써 둔 결정이 있으면 지금부터."""
    plan, k = {}, len(steps)
    go = first or next(x for x in (now.replace(minute=50, second=0, microsecond=0) + dt.timedelta(hours=h) for h in range(3)) if x >= now + dt.timedelta(minutes=5))
    end = go + dt.timedelta(minutes=10 * (k - 1))
    today = out.date() > now.date() and now.weekday() < 5 and end.date() == now.date() and end.hour * 60 + end.minute <= 19 * 60 + 30 and now.hour >= 7
    last = now - dt.timedelta(minutes=10)
    for n, s in enumerate(steps):
        last = max(go + dt.timedelta(minutes=10 * n) if first or today else out - dt.timedelta(minutes=LEAD[s]), last + dt.timedelta(minutes=10))
        plan[s] = last.isoformat(timespec="minutes")
    return {**plan, "발행": out.isoformat(timespec="minutes")}


def deadlines(out):
    return {s: (out - dt.timedelta(minutes=LAST[s])).isoformat(timespec="minutes") for s in STEP}


NL = chr(10)
nums = lambda s: set(re.findall(r"\d+(?:[.,]\d+)*", re.sub(r"\[도표 ?\d+\]|(?m:^::사진.*$)|https?://\S+", "", s or "")))  # 도표 번호와 사진의 주소·이용 조건은 수치가 아니다
sents = lambda body: [x.strip() for ln in body.split(NL) if ln.strip() and not ln.startswith(("#", "|", "-", "[", "::")) for x in re.split(r"(?<=다\.)\s+", ln.strip()) if x.strip()]


def start(rid, kind, kind_name, title, author, body, sources, tickers, related, reviewer, approver, facts=(), extra=None):
    """작성자에게 자료(실제 수치로 정리한 초고)를 넘긴다. 작성자가 이 자료로 초안을 쓰는 것이 첫 단계(기안)다. 이미 넘겼거나 끝난 문서면 None."""
    if (ROOT / kind / f"{rid}.json").exists() or (FLOW / f"{rid}.json").exists() or (ROOT / "_held" / f"{rid}.json").exists():
        return None
    now = now_kst()
    if now.weekday() >= 5:  # 쓰고 결재할 사람이 쉬는 날이다. 월요일에 그때의 자료로 연다
        return None
    series = re.match(r"(voices|daily|quant|macro|oil)-", rid)
    for p in FLOW.glob(f"{series.group(0)}*.json") if series and FLOW.exists() else []:  # 결재를 기다리다 날이 지난 같은 글은 거둔다. 새 자료로 쓴 글이 대신한다
        x = read_json(p)
        if x and x["stage"] in STEP:
            write_json(ROOT / "_held" / p.name, {**x, "stage": "거둠"})
            p.unlink()
    import reform
    approver = reform.signer(kind, approver, now.date(), (author, reviewer))
    name, out = slot(now, edition_of(kind, rid, list(tickers)))
    plan = schedule(now, out)
    f = {
        "id": rid, "kind": kind, "kind_name": kind_name, "title": title, "author": author, "reviewer": reviewer, "partner": "comp_1", "approver": approver,
        "date": now.date().isoformat(), "drafted_at": now.isoformat(timespec="minutes"), "stage": "기안", "plan": plan, "edition": name, "late": deadlines(out), "tickers": list(tickers), "related": list(related),
        "sources": sources, "facts": [list(f) for f in facts], "extra": extra or {}, "body": body, "versions": [], "steps": []}
    _enrich(f)  # 기안하는 사람이 숫자 밖의 재료, 상사의 성향, 자기 글버릇을 처음부터 받는다. 여기서 굳혀 두어야 나중에 숫자를 대조할 때 같은 자료를 본다
    write_json(FLOW / f"{rid}.json", f)
    return rid


def drafted(rid, note):
    """작성자(에이전트)가 이미 직접 쓴 글이면 기안을 마친 것으로 적고 검토부터 시작한다."""
    p = FLOW / f"{rid}.json"
    f, now = read_json(p), now_kst()
    at, out = now.isoformat(timespec="minutes"), dt.datetime.fromisoformat(f["plan"]["발행"])
    f["steps"].append({"who": f["author"], "step": "기안", "at": at, "by": "agent", "result": "기안", "note": note, "talk": []})
    f["versions"].append({"v": 1, "by": f["author"], "at": at, "body": f["body"]})
    f.update(stage="검토", plan={"기안": at, **schedule(now, out, STEP[1:])})
    write_json(p, f)


# ---------- 단계마다의 스크립트 처리 (에이전트 결정이 없을 때) ----------
def _enrich(f):
    """검토와 결재에서 쓸 것: 재무 근거, 인사이트 질문거리, 상사의 스타일과 지난 지적."""
    import coach
    f["coach"] = [coach.brief(f[w], f["author"], f["id"]) for w in ("reviewer", "approver")]
    f["pen"] = {w: coach.pen(f[w]) for w in ("author", "reviewer", "approver")}  # 글과 말은 그 사람의 글버릇대로 (docs/voice-style.md A-2)
    import business
    f["terms"] = business.words(" ".join([f.get("given", f["body"]), *(f.get("material") or {}).values()]))  # 읽는 사람이 모를 말과 뜻
    f["write"] = coach.writing(f["author"], f["reviewer"], f["id"])  # 지난 글에 남은 버릇과 검토자가 놓친 것
    if f["kind"] == "notes" and "ask" not in f and f["tickers"]:
        import evidence
        s = next((x for x in read_json(COMPANY / "universe.json")["stocks"] if x["ticker"] == f["tickers"][0]), None)
        x = s and evidence.paragraph(s, max([y["n"] for y in f["sources"]] + [0]) + 1)
        if x:  # 아직 재무 자료를 받지 못했으면 다음 실행에서 다시 본다
            f["evidence"], f["ask"] = [x[0], x[1][0], x[1]], evidence.insights(s)
    if f["kind"] == "notes" and "material" not in f and f["tickers"]:
        f["material"] = _material(f)
    f["pics"] = f["extra"].pop("pics", None) or f.get("pics") or []  # 이용이 풀린 사진. 넣을지는 작성자가 정한다
    if f["kind"] == "notes" and "series" not in f and f["tickers"]:  # 그래프로 쓸 수 있는 숫자. 넣을지는 작성자와 상사의 성향이 정한다
        import evidence
        s = next((x for x in read_json(COMPANY / "universe.json")["stocks"] if x["ticker"] == f["tickers"][0]), None)
        f["series"] = evidence.series(s) if s else []


def _material(f):
    """숫자 밖의 재료. 작성자가 자기 성향대로 골라 쓴다(다 쓸 필요는 없다): 산업 동향, 섹터 위치, 차트와 지난 닮은 국면, 보도, 닮은 기업, 거시, 팀원이 본 것."""
    import evidence
    U = read_json(COMPANY / "universe.json")["stocks"]
    s = next((x for x in U if x["ticker"] == f["tickers"][0]), None)
    if not s:
        return {}
    out = {x["item"]: x["note"] for x in evidence.build(s) if x["item"] not in ("회계", "재무") and x["state"] != "확인 못 함"}
    peers = []
    for x in U:
        h = x["desk"] == s["desk"] and x["ticker"] != s["ticker"] and next((h for h in (read_json(API / "forecast" / f"{x['ticker']}.json") or {}).get("horizons", []) if h["hz"] == "12m"), None)
        if h and h.get("p_up"):
            peers.append(f"{x['name']} {h['p_up']}%")
    if peers:
        out["같은 데스크의 닮은 기업"] = "같은 데스크 종목의 12개월 상승 확률은 " + ", ".join(peers) + "입니다."
    import sectors
    ind = sectors.brief(s["desk"])  # 산업 팀의 연구: 우리가 맡은 회사만이 아니라 산업 전체의 이야기
    if ind:
        out["산업 연구"] = ind
    mac = max((p for d in ("_flow", "trends") for p in (ROOT / d).glob("macro-*.json")), key=lambda p: p.name, default=None)
    lead = mac and next((l for l in (read_json(mac) or {}).get("body", "").split(NL) if l.startswith("핵심 요약:")), None)
    if lead:
        out["거시"] = re.sub(r"\s*\[\d+\]", "", lead[6:]).strip()
    return out


def _beyond(f, P):
    """작성자가 성향대로 고른 숫자 밖의 재료. 추세를 따르는 사람은 차트부터, 아니면 산업부터 본다. 꼼꼼한 사람은 더 많이 넣는다. [(항목, 문단)]"""
    M, p = f.get("material") or {}, P.get(f["author"], {})
    t, per = p.get("tendency") or {}, set(p.get("personality", []))
    order = ["차트·거래량", "계량 신호", "산업 연구", "산업 동향", "섹터 위치"] if t.get("trend", 0) >= .5 else ["산업 연구", "산업 동향", "섹터 위치", "차트·거래량", "계량 신호"]
    order += ["거시", "같은 데스크의 닮은 기업"] if t.get("risk", 0) < .5 else ["같은 데스크의 닮은 기업", "거시"]
    n = 5 if per & {"꼼꼼함", "완벽주의", "신중함", "끈질김", "원칙주의"} else 2 if per & {"쿨함", "대담함", "느긋함"} or "한 장" in p.get("work_style", "") else 3
    return [(k, M[k]) for k in order if k in M and M[k][:30] not in f["body"]][:n]


def _question(f, boss):
    """이 상사가 물을 인사이트 하나와, 작성자가 자기 성향대로 하는 답. 이미 나온 질문은 다시 묻지 않는다."""
    import coach
    import evidence
    done = {q["key"] for q in f.get("qa", [])}
    x = evidence.pick(f.get("ask", []), coach.people()[boss], done, want=coach.STYLES[coach.style(boss)][3])
    if not x or x["key"] in done:
        return None
    return {"key": x["key"], "by": boss, "q": coach.line(boss, 5, x["key"], q=x["q"]), "a": evidence.answer(x, coach.people()[f["author"]])}


def _biz_gap(f):
    """사업 자료를 받아 두고도 본문에 쓰지 않았는가. 얼마나 쓸지는 작성자에게 달렸다. 하나도 쓰지 않았고 왜 뺐는지도 적지 않았을 때만 한 번 묻는다 (오너: 의무가 아니라 허락)."""
    m = re.search(r"\n## [^\n]*투자 포인트[^\n]*\n(.*?)(?=\n## |\Z)", f.get("given", ""), re.S)
    have = set(re.findall(r"\[(\d+)\]", m.group(1))) if m else set()
    used = have & set(re.findall(r"\[(\d+)\]", re.split(r"\n## (?:주석|출처)", f["body"])[0]))
    if f["kind"] != "notes" or used or not have or re.search(r"사업|제품|기술|신약|고객|경영진", next((s.get("note", "") for s in f["steps"] if s["step"] == "기안" and s.get("by") == "agent"), "")) or any(s["result"] == "보완 요청" for s in f["steps"]):
        return None
    return [{"kind": "근거", "target": "", "text": "재무와 가격만 보고 썼다. 무엇을 팔아 버는지, 기술과 제품(신약), 고객 반응, 경쟁, 경영진의 추진력 가운데 이 판단에 닿는 것을 각주와 함께 넣거나, 이번 글에서 뺀 까닭을 밝힐 것.", "answer": m.group(1).strip()}]


def _bare(body):
    """뜻을 밝히지 않고 쓴 어려운 말 {말: 뜻}. 괄호로 달지 않았어도 글로 풀어 썼을 수 있으니 판단은 검토자가 한다."""
    import business
    return dict([(k, d) for k, d in business.words(body).items() if d not in body and not re.search(re.escape(k) + r"(?:\(|[은는]? ?(?:이?란|이라는|라는))", body)][:12])


def _gap(f):
    """근거 자료가 빠진 노트인가. 재무 수치를 받아 두고도 본문에 쓰지 않았으면 돌려보낸다."""
    e = f.get("evidence")
    if not e or e[1]["url"] in {s["url"] for s in f["sources"]}:
        return None
    m = re.search(r"셋째, 실적 발표와 공시는 아직 이 노트에 반영하지 못한다\. 재무 자료 제공처가 연동되지 않았기 때문이다\.", f["body"])
    return [{"kind": "근거", "target": "", "text": "재무제표와 실적을 확인하지 않은 채 결론을 냈다. 매출, 이익, 현금흐름을 확인해 본문에 넣고, 확인하지 못한 것은 못 했다고 적을 것.", "answer": e[0]}] +         ([{"kind": "표현", "target": m.group(0), "text": "재무 자료를 확인했으니 '반영하지 못한다'는 문장은 사실이 아니다. 뺄 것."}] if m else [])


def _team(f):
    """종목 노트는 수석 혼자 쓰지 않는다. 재무 담당과 사업 담당이 맡은 쪽에서 한 가지씩 찾아 자기 읽기를 붙여 넘긴다. [(직함, 문단)]"""
    import coach
    import evidence
    if f["kind"] != "notes" or not f.get("ask") or not f["tickers"]:
        return []
    s = next((x for x in read_json(COMPANY / "universe.json")["stocks"] if x["ticker"] == f["tickers"][0]), None)
    P, out, used = coach.people(), [], set()
    for m, want in ((s["team"][1], "cash"), (s["team"][2], "growth")) if s else ():
        x = m in P and evidence.pick([y for y in f["ask"] if y["key"] not in used and y["lens"] == want], P[m], want=want)
        if x:
            used.add(x["key"])
            out.append((P[m]["title"], f"{x['fact']} {x['up'] if evidence.lean(P[m]) else x['down']} {x['flip']}"))
    c = s and s["ticker"].lower() + "_chart"
    if c in P:  # 차트 분석 담당이 본 값의 자리
        import technical
        T = technical.ta(s)
        if T:
            out.append((P[c]["title"], f"{T[0]['fact']} {T[0]['up'] if evidence.lean(P[c]) else T[0]['down']} {T[0]['flip']}"))
    return out


def _qa_in(body, para):
    """물음과 답을 본문의 '결재 과정에서 나온 질문과 답' 아래에 넣는다."""
    head = "## 결재 과정에서 나온 질문과 답"
    i = body.find(head)
    if i >= 0:
        j = body.find(NL + "## ", i + 5)
        j = len(body) if j < 0 else j
        return body[:j].rstrip() + NL + NL + para + NL + body[j:]
    cut = re.search(r"\n## (주석|출처|면책)", body)
    k = cut.start() if cut else len(body)
    return body[:k].rstrip() + NL + NL + head + NL + para + NL + body[k:]


def _graph(f, n=1):
    """본문에 아직 없는 그래프를 재무 근거 뒤(없으면 주석 앞)에 넣는다."""
    import coach
    k, S = coach.style(f["author"]), [x for x in f.get("series", []) if x.split(NL)[0] not in f["body"]]  # 사람마다 손이 가는 모양부터 고른다
    like = {"숫자": ("세로막대", "막대"), "최악": ("범위", "막대"), "새로움": ("묶음", "선"), "직설": ("막대", "세로막대"), "대화": ("선", "세로막대"), "근거": ("묶음", "범위")}[k]
    L = sorted(S, key=lambda x: next((n_ for n_, w in enumerate(like) if x.startswith(f"::{w} ")), 9))[:n]
    if L:
        m = re.search(r"\n## [^\n]*재무[^\n]*\n.*?(?=\n## |\Z)", f["body"], re.S) or re.search(r"(?=\n## (주석|출처|면책)|\Z)", f["body"])
        f["body"] = f["body"][:m.end()].rstrip(NL) + NL + NL + (NL + NL).join(L) + NL + f["body"][m.end():]
    return L


def _draft(f, banned):
    """작성자는 팀원이 넘긴 것을 넣고, 같은 상사가 예전에 물은 것을 떠올려 미리 넣는다."""
    import coach
    if coach.chart(f["author"]) == 2:  # 그래프를 즐겨 쓰는 사람은 초안부터 넣는다
        _graph(f, 2)
    team = [(t, x) for t, x in _team(f) if x[:30] not in f["body"]]
    more = _beyond(f, coach.people())
    if more:
        cut = re.search(r"\n## (주석|출처|면책)", f["body"])
        sec = NL + NL + "## 숫자 밖에서 본 것" + NL + (NL + NL).join(f"{k}: {x}" for k, x in more) + NL
        lead = re.search(r"\n## ", f["body"]) if (coach.people().get(f["author"], {}).get("tendency") or {}).get("conviction", 0) >= .6 else None  # 확신이 강한 사람은 숫자 밖에서 본 것을 맨 앞에 세운다
        cut = lead or cut
        f["body"] = f["body"][:cut.start()] + sec.rstrip(NL) + NL + f["body"][cut.start():] if lead else f["body"][:cut.start()] + sec + f["body"][cut.start():] if cut else f["body"] + sec
    if team:
        cut = re.search(r"\n## (주석|출처|면책)", f["body"])
        sec = NL + NL + "## 팀에서 나눠 본 것" + NL + (NL + NL).join(f"{t}: {x}" for t, x in team) + NL
        f["body"] = f["body"][:cut.start()] + sec + f["body"][cut.start():] if cut else f["body"] + sec
    add = [a for q, a, has in f["facts"] if has not in f["body"] and coach.learned(f["reviewer"], f["author"], q, f["id"])]
    if not add:
        return {"result": "기안", "body": f["body"], "note": f"{'와 '.join(t for t, _ in team)}에게서 받은 {len(team)}건을 넣어 초안을 올렸다" if team else "자료를 정리해 초안으로 올렸다", "talk": []}
    cut = re.search(r"\n## (주석|출처|면책)", f["body"])
    sec = NL + NL + "## 미리 확인한 것" + NL + (NL + NL).join(add) + NL
    return {"result": "기안", "body": f["body"][:cut.start()] + sec + f["body"][cut.start():] if cut else f["body"] + sec, "talk": [], "note": f"전에 같은 상사에게 지적받은 {len(add)}가지를 미리 넣어 초안을 올렸다"}


def _review(f, banned):
    """검토자가 초안을 읽고 의견을 낸다. 의견은 모두 본문에서 실제로 찾은 것이다."""
    ops, talk = [], []
    for b in banned(f["body"]):
        s = next((x for x in sents(f["body"]) if b in x), b)
        ops.append({"kind": "표현", "target": s, "text": f"'{b}'은(는) 사규에서 쓰지 않는 표현이다. 이 문장을 빼거나 다시 쓸 것."})
        talk += [["reviewer", f"'{b}'은 쓰지 않는 표현이에요. 빼도 뜻이 남습니까?"], ["author", "남습니다. 그 문장을 빼겠습니다."]]
    for q, a, has in f["facts"]:
        if has in f["body"]:
            continue
        ops.append({"kind": "보강", "target": "", "text": q, "answer": a})
        talk += [["reviewer", q], ["author", "본문에 없습니다. 근거와 함께 넣겠습니다."]]
        if len([o for o in ops if o["kind"] == "보강"]) >= 2:
            break
    if __import__("coach").chart(f["reviewer"]) == 2 and "::" not in f["body"] and f.get("series"):  # 작성자가 넣지 않았어도 상사가 그래프를 좋아하면 넣게 된다
        ops.append({"kind": "보강", "target": "", "text": "숫자가 말로만 이어진다. 비교되는 것은 그래프로 보여 달라.", "answer": f["series"][0]})
        talk += [["reviewer", "숫자가 줄글에 묻혀 있어요. 비교되는 건 그래프로 보여 주세요."], ["author", "저는 글이 편한데, 읽는 분께는 그게 낫겠네요. 막대로 넣겠습니다."]]
    for a in dict.fromkeys(a for a, _ in __import__("coach").look(f["body"], f["id"])["dup"] if f["body"].count(a) > 1):
        ops.append({"kind": "중복", "target": a, "text": "같은 문장이 두 번 나온다. 하나만 남길 것."})
        talk += [["reviewer", "같은 문장이 두 번 나와요. 하나는 빼세요."], ["author", "네, 뒤에 나온 것만 남기겠습니다."]]
    x = _question(f, f["reviewer"])
    if x:
        ops.append({"kind": "인사이트", "target": "", "text": x["q"]})
        talk += [["reviewer", x["q"]], ["author", x["a"]]]
    if not ops:
        talk = [["reviewer", "각주와 숫자를 따라가며 읽었습니다. 막히는 곳이 없네요."], ["author", "감사합니다."]]
    return {"result": "수정 요청" if any(o["kind"] != "인사이트" for o in ops) else "승인", "opinions": ops, "talk": talk, **({"qa": x} if x else {})}


def _revise(f, banned):
    """작성자가 의견마다 본문을 고친다. 수정본이 나온다."""
    ch = []
    for o in f["steps"][-1].get("opinions", []):
        if o["target"] and o["target"] in f["body"] and (o["kind"] in ("표현", "중복") or o.get("answer")):
            ch.append({"before": o["target"], "after": o.get("answer", ""), "why": o["text"]})
        elif o.get("answer"):
            ch.append({"before": "", "after": o["answer"], "why": o["text"]})
    if f["steps"][-1]["result"] == "보완 요청":  # 컴플라이언스가 돌려보낸 것: 고친 것을 컴플라이언스에 다시 보낸다
        return {"changes": ch, "talk": [["author", "빠진 근거를 넣었습니다. 다시 확인 부탁드립니다."], ["partner", "받았습니다. 출처부터 대조하겠습니다."]]}
    return {"changes": ch, "talk": [["author", f"의견 {len(ch)}건을 반영했습니다. 바뀐 문장에 표시해 두었습니다."], ["reviewer", "확인했습니다. 협조로 넘기세요."]]}


def _comply(f, banned):
    """컴플라이언스가 수정본의 각주와 출처, 표현을 확인한다."""
    gap = _gap(f)
    if not gap and _biz_gap(f):
        return {"result": "보완 요청", "opinions": _biz_gap(f), "note": "사업 근거가 없어 작성자에게 돌려보냈다",
                "talk": [["partner", "사업 담당이 찾은 것이 본문에 하나도 없습니다. 숫자만으로 이 회사를 설명할 수 있습니까?"], ["author", "가격과 재무에 치우쳤습니다. 제품과 고객, 경영진 쪽을 넣겠습니다."]]}
    if gap:
        if any(s["result"] == "보완 요청" for s in f["steps"]):
            return {"result": "반려", "note": "재무 근거를 넣으라는 요청이 반영되지 않았다", "talk": [["partner", "지난번에 요청한 재무 근거가 아직 없습니다. 이대로는 내보낼 수 없습니다."]]}
        return {"result": "보완 요청", "opinions": gap, "note": "재무 근거가 없어 작성자에게 돌려보냈다",
                "talk": [["partner", "출처 목록에 재무제표가 없습니다. 실적을 보지 않고 결론을 낸 겁니까?"], ["author", "가격 자료만 보고 썼습니다. 매출과 이익, 현금흐름을 확인해 넣겠습니다."], ["partner", "확인하지 못한 항목은 못 했다고 적어 주세요. 그게 빈칸보다 낫습니다."]]}
    cited, have = {int(n) for n in re.findall(r"\[(\d+)\]", f["body"])}, {x["n"] for x in f["sources"]}
    miss, bad = sorted(cited - have), banned(f["body"])
    if miss or bad:
        why = f"출처 없는 각주 {miss}" if miss else f"금지 표현 {bad}"
        return {"result": "반려", "note": why, "talk": [["partner", f"{why}가 남아 있어 통과시킬 수 없습니다."]]}
    return {"result": "협조", "note": f"각주 {len(cited)}개를 출처 {len(have)}건과 대조했다. 면책 문구를 붙였다.",
            "talk": [["author", "수정본입니다. 출처 확인 부탁드립니다."], ["partner", f"각주 {len(cited)}개 모두 출처가 있습니다. 투자 권유로 읽힐 문장도 없습니다."]]}


def _sign(f, banned):
    """결재권자가 의견과 고친 내용을 보고 결재한다."""
    import coach
    n, boss = sum(len(s.get("changes", [])) for s in f["steps"]), f["approver"]
    x = _question(f, boss)
    talk = [["author", coach.STYLES[coach.style(boss)][4] + f" 결론은 한 줄입니다. '{f['title']}'"]]
    talk += [["approver", x["q"]], ["author", x["a"]]] if x else [["approver", f"검토에서 {n}건을 고쳤군요. 남은 걱정은 없습니까?" if n else "고친 곳이 없네요. 검토자는 뭐라던가요?"], ["author", "확인하지 못한 것은 본문에 못 했다고 적었습니다." if n else "막히는 곳이 없다고 했습니다."]]
    return {"result": "결재", "note": (f"고친 곳 {n}건을 확인하고" if n else "고친 곳 없이 올라온 것을 읽고") + (", 물음에 한 답을 본문에 적게 한 뒤 결재했다" if x else " 결재했다"), "talk": talk + [["approver", coach.line(boss, 6, f["id"])]], **({"qa": x} if x else {})}


AUTO = {"기안": _draft, "검토": _review, "수정": _revise, "협조": _comply, "결재": _sign}
WHO = {"기안": "author", "검토": "reviewer", "수정": "author", "협조": "partner", "결재": "approver"}


def key(f):
    """지금 단계의 결정 파일 이름. 컴플라이언스가 돌려보내 같은 단계를 다시 하면 수정2, 협조2 처럼 센다 (먼저 쓴 결정을 또 읽지 않게)."""
    n = sum(s["step"] == f["stage"] for s in f["steps"])
    return f["stage"] + (str(n + 1) if n else "")


def _known(f):
    """작성자가 써도 되는 숫자: 받은 자료, 재무 근거, 인사이트 자료에 있는 것."""
    return nums(" ".join([f.get("given", "")] + f.get("series", []) + [a for _, a, _ in f["facts"]] + f.get("evidence", [""])[:1] + [x[k] for x in f.get("ask", []) for k in ("q", "fact", "up", "down", "flip")] + list((f.get("material") or {}).values()) + [x for _, x in _team(f)]))


def _clean(f, stage, d, banned):
    """에이전트 결정 검사: 형식, 본문에 있는 문장인지, 새 숫자를 지어내지 않았는지."""
    talk = [[w, str(x)[:220]] for w, x in (t for t in d.get("talk", []) if isinstance(t, list) and len(t) == 2) if w in ("author", "reviewer", "partner", "approver")][:8]
    out = {"talk": talk, "by": "agent", "note": __import__("agents").clip(d.get("note", ""), 160)}
    qa = d.get("qa")  # 인사이트 질문과 답. 답의 숫자는 본문과 받은 자료에 있는 것만
    if stage in ("검토", "결재") and isinstance(qa, dict) and qa.get("q") and qa.get("a") and nums(str(qa["a"])) <= nums(f["body"]) | _known(f):
        out["qa"] = {"key": str(qa.get("key", ""))[:20], "by": f[WHO[stage]], "q": str(qa["q"])[:200], "a": str(qa["a"])[:400]}
    if stage == "기안":  # 작성자가 직접 쓴 본문. 숫자는 받은 자료에 있는 것만, 각주는 자료의 출처만. 주석·출처는 자료의 것을 그대로 붙인다
        body, title = pictures.clean(re.split(r"\n## (?:주석|출처)", str(d.get("body", "")).strip())[0].rstrip()), str(d.get("title") or f["title"]).strip()[:80]
        ok = nums(f["body"]) | nums(f["title"]) | _known(f)
        cited = {int(n) for n in re.findall(r"\[(\d+)\]", body)}
        if len(body) < 200 or not cited or not cited <= {x["n"] for x in f["sources"]} or not nums(body) | nums(title) <= ok or banned(body + title):
            return None
        tail = re.search(r"\n## (주석|출처)", f["body"])
        return {**out, "result": "기안", "title": title, "body": body + (NL + f["body"][tail.start():] if tail else ""), "note": out["note"] or "자료를 읽고 초안을 썼다"}
    if stage == "검토":
        ops = [{"kind": str(o.get("kind", "의견"))[:6], "target": str(o.get("target", ""))[:300], "text": str(o["text"])[:200]} for o in d.get("opinions", []) if isinstance(o, dict) and o.get("text")][:6]
        ops = [o for o in ops if not o["target"] or o["target"] in f["body"]]
        return {**out, "opinions": ops, "result": "수정 요청" if any(o["kind"] != "인사이" and o["kind"] != "인사이트" for o in ops) else "승인"}
    if stage == "수정":
        ok = nums(f["body"]) | _known(f)
        ch = [{"before": str(c.get("before", "")), "after": str(c.get("after", ""))[:400], "why": str(c.get("why", ""))[:200]} for c in d.get("changes", []) if isinstance(c, dict)]
        ch = [{**c, "after": pictures.clean(c["after"])} for c in ch]
        ch = [c for c in ch if (c["before"] or c["after"]) and (not c["before"] or c["before"] in f["body"]) and nums(c["after"]) <= ok and not banned(c["after"])]
        try:  # 상사가 목표가의 근거를 따졌고 작성자가 받아들였으면 가격도 고친다. 고칠지는 작성자의 성향과 판단이다
            p = float(str(d.get("target")).replace(",", "").lstrip("$€")) if f["kind"] == "notes" and f["tickers"] and d.get("target_why") else None
        except ValueError:
            p = None
        return {**out, "changes": ch, **({"target": round(p, 2), "target_why": str(d["target_why"])[:80]} if p else {})} if ch or p else None
    if stage == "협조":
        auto = _comply(f, banned)
        if auto["result"] == "보완 요청":  # 재무 근거가 빠졌으면 에이전트가 통과시켜도 돌려보낸다
            return {**out, "result": "보완 요청", "opinions": auto["opinions"], "note": auto["note"], "talk": talk or auto["talk"]}
        if auto["result"] != "반려" and d.get("result") == "보완 요청" and not any(s["result"] == "보완 요청" for s in f["steps"]):  # 고치면 된다고 본 것은 한 번 돌려보낸다. 반려는 담당자의 판단 그대로 반려다 (오너 지시)
            why = str(d.get("note") or "확인되지 않은 곳이 있다")
            return {**out, "result": "보완 요청", "opinions": [{"kind": "보강", "target": "", "text": str(o.get("text", o) if isinstance(o, dict) else o)[:200]} for o in d.get("opinions") or []] or [{"kind": "보강", "target": "", "text": why}]}
        # 각주·표현 검사는 에이전트가 통과시켜도 다시 한다
        return {**out, "result": "반려" if auto["result"] == "반려" or d.get("result") in ("반려", "보완 요청") else "협조", "note": auto["note"] if auto["result"] == "반려" else out["note"] or auto["note"]}
    return {**out, "result": "반려" if d.get("result") == "반려" else "결재"}


TAKES = {"기안": 0, "검토": 5, "수정": 5, "협조": 3, "결재": 3}  # 한 건을 보는 데 걸리는 분
DESK = ("comp_1", "comp_3", "comp_4", "comp_0")  # 협조를 나눠 맡는 컴플라이언스 사람들


SOON = 45  # 곧 출근할 사람의 일은 이 시간(분) 안에서 미리 써 둘 수 있다. 처리 시각은 출근한 뒤로 남는다


def here(i, t):
    """이 사람이 t 이후 처음으로 사무실에 있는 시각."""
    import attend
    import coach
    s = coach.people().get(i)
    if not s:
        return t
    crew = ((read_json(DATA / "society" / "state.json") or {}).get("weekend") or {})
    for d in range(10):
        day = (t + dt.timedelta(days=d)).replace(hour=0, minute=0, second=0, microsecond=0)
        a, b = s["hours"][0] + 10, s["hours"][1] - 5  # 화면의 출근 시각은 사람마다 몇 분씩 다르다
        off = attend.load(day.date()).get(i)
        if day.weekday() >= 5:
            if i not in crew.get("days", {}).get(day.date().isoformat(), []):
                continue
            a, b = 9 * 60 + 15, 17 * 60 + 30 if "(" in (crew.get("why") or {}).get(i, "") else 11 * 60  # 주말 근무 시간. 층 당직은 저녁까지
        elif off and off["kind"] == "연차":
            continue
        elif off:
            a, b = (off["m"] + 5, b) if off["kind"] == "오전 반차" else (a, off["m"] - 5)
        x = max(t, day + dt.timedelta(minutes=a))
        if x < day + dt.timedelta(minutes=b):
            return x
    return t


def away(f, now):
    """지금 차례인 사람이 사무실에 없으면 나오는 시각, 있으면 None. 협조는 컴플라이언스 가운데 한 사람만 있으면 된다."""
    import coach
    who = [i for i in DESK if i in coach.people()] if f["stage"] == "협조" else [f[WHO[f["stage"]]]] if f["stage"] in WHO else []
    at = min((here(i, now) for i in who), default=now)
    return at if at > now + dt.timedelta(minutes=SOON) else None


def turn(f, stage, now):
    """이 문서를 볼 차례의 시각. 한 사람은 한 번에 한 건만 본다: 앞의 것을 마칠 때까지 기다린다. 협조는 손이 가장 먼저 비는 사람이 맡는다."""
    T, busy = now.isoformat(timespec="minutes"), {}
    for p in [*FLOW.glob("*.json"), *ROOT.glob(f"*/*{now.date().isoformat()}*.json")] if FLOW.exists() else []:
        x = read_json(p)
        if isinstance(x, dict) and x.get("id") != f["id"]:
            for s in x.get("steps") or x.get("approval") or []:
                if s.get("at", "")[:10] == T[:10] and s["step"] in TAKES and s["step"] != "기안" and not (s["step"] == "결재" and x.get("kind") == "notes"):
                    end = (dt.datetime.fromisoformat(s["at"]) + dt.timedelta(minutes=TAKES[s["step"]])).isoformat(timespec="minutes")
                    busy[s["who"]] = max(busy.get(s["who"], ""), end)
    last = f["steps"][-1]["at"] if f["steps"] else T
    in_ = lambda x: here(f[WHO[stage]], dt.datetime.fromisoformat(x)).isoformat(timespec="minutes")
    if stage == "협조" and not any(s["step"] == "협조" for s in f["steps"]):
        import coach
        f["partner"] = min((i for i in DESK if i in coach.people()), key=lambda i: (max(busy.get(i, ""), here(i, now).isoformat(timespec="minutes")), DESK.index(i)), default=f["partner"])
    if stage == "기안" or stage == "결재" and f.get("kind") == "notes":  # 종목 노트는 과장들이 모인 결재 회의에서 한 번에 본다
        return in_(max(T, last))
    out = (f.get("plan") or {}).get("발행")
    cap = (dt.datetime.fromisoformat(out) - dt.timedelta(minutes=EDGE[stage])).isoformat(timespec="minutes") if out else "9"  # 발행 시각을 넘기지 않는다
    return in_(max(T, last, min(cap, busy.get(f[WHO[stage]], ""))))


def _retarget(f, s, body, at):
    """작성자가 고친 목표가를 이 노트와, 같은 가격을 싣고 아직 발행하지 않은 문서(데일리)에 함께 넣는다."""
    import house
    got = house.retarget(f, s["target"], s["target_why"], at)
    if not got:
        s.pop("target"), s.pop("target_why")
        return body
    old, new = got
    t = f["tickers"][0]
    st = next(x for x in read_json(COMPANY / "universe.json")["stocks"] if x["ticker"] == t)
    fix = lambda x: house.swap(x, old, new, st["currency"])
    from reports import money
    a, b = (money(L["12m"]["median"], st["currency"]) for L in got)
    f["title"], f["facts"], f["series"] = fix(f["title"]), [[fix(y) for y in x] for x in f["facts"]], [fix(x) for x in f.get("series", [])]
    for r in f["related"]:
        if r.get("hz") in new:
            r.update(median=new[r["hz"]]["median"], p_up=new[r["hz"]]["p_up"])
    s["changes"] = s.get("changes", []) + [{"before": f"12개월 목표가 {a}", "after": f"12개월 목표가 {b}", "why": s["target_why"]}]
    for p in FLOW.glob("*.json"):  # 데일리의 그 종목 줄
        x = read_json(p)
        if x and x["id"] != f["id"] and x["kind"] == "daily" and f"({t})" in x["body"]:
            x["body"] = NL.join(fix(ln) if ln.startswith("|") and f"({t})" in ln else ln for ln in x["body"].split(NL))
            write_json(p, x)
    return fix(body)


def act(f, decision=None, now=None):
    """지금 차례인 단계 하나를 처리하고 다음 단계로 넘긴다. 돌려주는 것: 처리한 단계 이름."""
    from reports import lint
    now, stage = now or now_kst(), f["stage"]
    _enrich(f)
    if stage == "결재" and _gap(f) and not any(s["result"] == "보완 요청" for s in f["steps"]):  # 협조를 이미 지난 문서도 근거가 없으면 결재하지 않는다
        stage, decision = "협조", None
    d = (_clean(f, stage, decision, lint) if decision else None) or AUTO[stage](f, lint)
    at = turn(f, stage, now)
    s = {"who": f[WHO[stage]], "step": stage, "at": at, "by": "rule", **{k: v for k, v in d.items() if k not in ("title", "body", "qa")}}  # by: 에이전트가 썼으면 agent, 규칙이 대신했으면 rule
    if d.get("qa"):  # 물음에 한 답은 말로 끝나지 않는다. 그 자리에서 본문에 적고, 고친 곳으로 남긴다
        import coach
        q, T = d["qa"], lambda i: coach.people()[i]["title"]
        f.setdefault("qa", []).append(q)
        f["body"] = _qa_in(f["body"], f"{T(q['by'])}: {q['q']}{NL}{NL}{T(f['author'])}: {q['a']}")
        s["changes"] = s.get("changes", []) + [{"before": "", "after": q["a"], "why": f"{T(q['by'])}의 물음에 한 답을 본문에 적는다."}]
        f["versions"].append({"v": len(f["versions"]) + 1, "by": f["author"], "at": at, "body": f["body"]})
    if stage == "기안":
        f.setdefault("given", f["body"])  # 작성자에게 준 자료. 글이 새로 쓰인 뒤에도 숫자의 출처를 여기서 확인한다
        f["title"], f["body"], f["drafted_at"] = d.get("title", f["title"]), d.get("body", f["body"]), at
        f["versions"].append({"v": 1, "by": f["author"], "at": at, "body": f["body"]})
    if stage == "수정":
        body, add = f["body"], []
        for c in d["changes"]:
            if c["before"]:
                body = body.replace(c["before"], NL + NL + c["after"] + NL + NL if c["after"].startswith("::") or NL + "::" in c["after"] else c["after"], 1)
            else:
                add.append(c["after"])
        if add:  # 새로 넣는 설명은 본문 끝(주석·출처 앞)에 모은다
            sec = ("## 돌려받아 보강한 근거" if f["steps"][-1]["result"] == "보완 요청" else "## 검토에서 보강한 내용") + NL + NL.join(f"{x}{NL}" for x in add)
            cut = re.search(r"\n## (주석|출처|면책)", body)
            body = body[:cut.start()] + NL + NL + sec + body[cut.start():] if cut else body.rstrip() + NL + NL + sec
        s["result"] = "수정"
        body = _retarget(f, s, body, at) if s.get("target") else body
        e = f.get("evidence")
        if e and f"[{e[1]['n']}]" in " ".join(c["after"] for c in d["changes"]):
            f["sources"] += e[2] if len(e) > 2 else [e[1]]
        s["note"] = s.get("note") or f"의견을 반영해 {len(s.get('changes', []))}곳을 고친 수정본을 올렸다"
        if s.get("target"):
            s["note"] += f". 지적이 맞다고 보고 목표가도 고쳤다: {s['target_why']}"
        f["body"] = re.sub(r"\n{3,}", NL + NL, body)
        f["versions"].append({"v": len(f["versions"]) + 1, "by": f["author"], "at": at, "body": f["body"]})
    elif stage == "검토":
        s["note"] = s.get("note") or ("의견 없이 넘겼다" if not d["opinions"] else f"의견 {len(d['opinions'])}건을 달아 돌려보냈다" if s["result"] == "수정 요청" else "물음에 답을 듣고, 그 답을 본문에 적게 한 뒤 넘겼다")
    f["steps"].append(s)
    f["reads"] = {**__import__("coach").look(f["body"], f["id"]), "unexplained": _bare(f["body"])}  # 다음 사람이 볼 것: 되풀이한 말, 긴 문장, 다른 글에도 있는 문장
    p = FLOW / f"{f['id']}.json"
    if s["result"] == "반려":
        f["stage"] = "반려"
        write_json(ROOT / "_held" / f"{f['id']}.json", f)
        p.unlink(missing_ok=True)
        return stage
    f["stage"] = {"기안": "검토", "검토": "수정" if s["result"] == "수정 요청" else "협조", "수정": "협조", "협조": "수정" if s["result"] == "보완 요청" else "결재", "결재": "발행"}[stage]
    if s["result"] == "보완 요청":
        for k, x in enumerate(("수정", "협조", "결재")):
            f["plan"][x] = (now + dt.timedelta(minutes=5 * (k + 1))).isoformat(timespec="minutes")
    if f["stage"] == "발행" and f["plan"].get("발행"):  # 결재를 마치면 정규 발행 시각까지 기다린다. 20분 넘게 늦었으면 다음 판으로
        if f["plan"]["발행"] < (now - dt.timedelta(minutes=20)).isoformat(timespec="minutes"):
            f["edition"], x = slot(now, None, 0)
            f["plan"]["발행"] = x.isoformat(timespec="minutes")
        write_json(p, f)
        if f["plan"]["발행"] <= now.isoformat(timespec="minutes") and at <= now.isoformat(timespec="minutes"):
            publish(f, now)
    elif f["stage"] == "발행":
        publish(f, now)
    else:
        write_json(p, f)
    return stage


def publish(f, now=None):
    """결재를 마친 문서를 발행한다."""
    p, at = FLOW / f"{f['id']}.json", (now or now_kst()).isoformat(timespec="minutes")
    import coach
    for q in f.get("qa", []):  # 예전 방식으로 진행되던 문서: 아직 본문에 없는 물음과 답을 싣는다
        if q["q"] not in f["body"]:
            f["body"] = _qa_in(f["body"], f"{coach.people()[q['by']]['title']}: {q['q']}{NL}{NL}{coach.people()[f['author']]['title']}: {q['a']}")
    write_json(ROOT / f["kind"] / f"{f['id']}.json", {
        **{k: f[k] for k in ("id", "kind", "kind_name", "title", "date", "drafted_at", "author", "tickers", "sources", "related", "body")},
        "date": at[:10], "published_at": at, "edition": f.get("edition"), **({"slipped": f["slipped"]} if f.get("slipped") else {}), "disclaimer": DISCLAIMER, "approval": f["steps"], "coach": f.get("coach"), "draft": f["versions"][0]["body"] if len(f["versions"]) > 1 else None, **f["extra"]})
    p.unlink(missing_ok=True)
    for d in (FLOW / "decide").glob(f"{f['id']}.*.json"):  # 다 쓴 결정 파일. 내용은 결재 기록에 남았다
        d.unlink()


def open_flows():
    return [read_json(p) for p in sorted(FLOW.glob("*.json"))] if FLOW.exists() else []


def slip(f, now):
    """기한까지 담당자가 못 썼으면 다음 판으로 미루고 더 기다린다. 두 번까지. 그날의 시황을 적는 글은 날을 넘기지 않는다 (오너 지시 2027-01-02: 늦게라도 에이전트가 쓰고, 그래도 안 내면 규칙이 쓴다)"""
    L, old, left = f.setdefault("slipped", []), dt.datetime.fromisoformat(f["plan"]["발행"]), STEP[STEP.index(f["stage"]):]
    name, out = slot(max(now, old), None, 10 * len(left) + 5)
    if len(L) >= 2 or (out.date() != old.date() and f["kind"] in ("daily", "trends", "quant")):
        return False
    L.append({"from": f["plan"]["발행"], "to": out.isoformat(timespec="minutes"), "step": f["stage"], "who": f[WHO[f["stage"]]]})
    f["edition"], f["plan"], f["late"] = name, {**f["plan"], **schedule(now, out, left)}, deadlines(out)
    write_json(FLOW / f"{f['id']}.json", f)
    return True


def advance(now=None):
    """예정 시각이 된 문서를 다음 단계로 넘기고, 결재를 마친 문서를 정규 발행 시각에 낸다."""
    now, n = now or now_kst(), 0
    live = {f["id"] for f in open_flows()}
    for d in (FLOW / "decide").glob("*.json"):  # 이미 끝난 문서의 결정 파일은 치운다
        if d.stem.rsplit(".", 1)[0] not in live:
            d.unlink()
    T = now.isoformat(timespec="minutes")
    for f in open_flows():
        rest = dt.datetime.fromisoformat(f["plan"]["발행"]).weekday() >= 5 if f["plan"].get("발행") else False  # 쉬는 날로 잡힌 발행
        if rest and not f["steps"]:  # 쉬는 날 열려 아무도 손대지 않은 문서는 거둔다. 월요일에 그때의 자료로 다시 연다
            (FLOW / f"{f['id']}.json").unlink()
            continue
        if f["stage"] in STEP and (rest or not f.get("late")):  # 남은 단계의 시각을 지금부터 다시 잡는다
            left = STEP[STEP.index(f["stage"]):]
            f["edition"], out = slot(now, edition_of(f["kind"], f["id"], f["tickers"]), 10 * len(left) + 5)
            ready = (FLOW / "decide" / f"{f['id']}.{key(f)}.json").exists()
            f["plan"], f["late"] = {**f["plan"], **schedule(now, out, left, now if ready else None)}, deadlines(out)
            write_json(FLOW / f"{f['id']}.json", f)
        ready_ = lambda: not f["steps"] or f["steps"][-1]["at"] <= T  # 앞 단계가 아직 끝나지 않았으면 기다린다
        while f["stage"] in STEP and f["plan"][f["stage"]] <= T and ready_() and not away(f, now):
            dec, late = read_json(FLOW / "decide" / f"{f['id']}.{key(f)}.json"), f["late"][f["stage"]]
            if not dec and (late > T or slip(f, now)):
                break  # 리포트는 담당 직원(에이전트)이 쓴다. 두 번 미뤄도 못 썼을 때만 규칙이 대신한다 (오너 지시)
            act(f, dec, now)
            n += 1
        if f["stage"] == "발행" and (FLOW / f"{f['id']}.json").exists() and f["plan"]["발행"] <= T and ready_():
            publish(f, now)
            n += 1
    return n


def export():
    """사이트용: 결재가 진행 중인 문서의 단계와 오간 의견. 본문은 결재 뒤에만 공개한다. away: 담당자가 자리에 없어 기다리는 문서가 다시 움직이는 시각."""
    now = now_kst()
    write_json(API / "reports" / "flow.json", [{k: f[k] for k in ("id", "kind", "kind_name", "title", "author", "date", "drafted_at", "stage", "plan", "steps", "coach", "edition", "late", "slipped") if k in f} | {"next": f[WHO.get(f["stage"], "approver")]} | ({"away": x.isoformat(timespec="minutes")} if (x := away(f, now)) else {}) for f in open_flows()])


def todo():
    """에이전트에게 줄 지금 차례의 일감. 단계와 담당자별로 묶는다."""
    out = {}
    for f in (f for f in open_flows() if f["stage"] in STEP and not away(f, now_kst())):
        if "pen" not in f or (f["kind"] == "notes" and "material" not in f):
            _enrich(f)
            write_json(FLOW / f"{f['id']}.json", f)
        out.setdefault(f"{key(f)}|{f[WHO[f['stage']]]}", []).append(str((FLOW / f"{f['id']}.json").relative_to(DATA.parent)).replace("\\", "/"))
    return out


def apply():
    """에이전트가 쓴 결정으로 차례인 단계를 처리한다 (예정 시각을 기다리지 않는다. 결정이 있는 문서만)."""
    n = 0
    for f in (f for f in open_flows() if f["stage"] in STEP and not away(f, now_kst())):
        d = read_json(FLOW / "decide" / f"{f['id']}.{key(f)}.json")
        if d:
            act(f, d)
            n += 1
    return n


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "todo"
    if cmd == "todo":
        while apply():  # 이미 써 둔 결정이 있으면 그 단계부터 넘긴다 (다시 쓰지 않게)
            pass
        t = todo()
        print("차례인 일감", sum(map(len, t.values())), "건")
        import agents
        S = {s["id"]: s for s in read_json(COMPANY / "roster.json")["staff"]}
        for k, v in t.items():  # 모델은 담당자의 오늘 직급으로 정한다. 산업 리포트의 담당은 sonnet 아래로 내려가지 않는다
            m = agents.tier(S[k.split("|")[1]])[1] if k.split("|")[1] in S else "sonnet"
            print(k, f"모델={'sonnet' if m == 'haiku' and any('industry-' in x for x in v) else m}", *v)
    elif cmd == "apply":
        print("처리", apply(), "건")
    elif cmd == "advance":
        print("처리", advance(), "건")
