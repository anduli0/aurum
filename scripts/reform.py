"""개편. 회사의 틀도 고정된 것이 아니다 (오너 지시 2027-01-02: 정말 핵심적인 것 빼고는 회사가 스스로 바꾼다).

- 발의: 임원, 과장, 연구소장, 팀장, HR, 건물관리본부의 에이전트가 필요를 보고 낸다(그날 결정의 reform). 필요가 없으면 아무도 내지 않는다.
- 의결: 그날 오후 간부회의. 임원이 저마다 회사의 실제 상태와 자기 성향으로 찬반을 내고, 과반이면 통과한다. 사람과 돈이 드는 일은 회장이 결재한다.
- 시행: 팀 신설은 방 공사(works.py)와 채용(needs.py)으로, 팀 분리·통합은 HR의 금요일 검토(hr.py)로, 정기 회의는 일정표(plan.py)로, 제도는 사규(rulebook.py)로 실제로 이어진다.
- 바꾼 것은 회사답게 남긴다: 누가 왜 냈고, 누가 찬성하고 반대했고, 언제부터 바뀌는지.
핵심이라 개편으로 바꾸지 않는 것 (KEEP): 예측 원장과 지난 기록, 면책 문구, 비밀값과 개인정보, 공개 범위, 돈이 드는 바깥 서비스, 저장소 설정. 예측 산식은 모델 검증팀이 지난 기록으로 더 낫다고 확인한 것만 바뀐다(improve.py).
기록: data/society/reforms.json (추가 전용)"""
import datetime as dt
import re

from chatter import josa
from common import COMPANY, DATA, read_json, rng, write_json

PATH, MEET = DATA / "society" / "reforms.json", DATA / "society" / "meetings.json"
KINDS = ("팀 신설", "팀 분리", "팀 통합", "회의 신설", "회의 폐지", "제도", "결재선")
CORE = re.compile(r"원장|지난 기록|면책|비밀값|토큰|개인정보|연락처|공개 범위|저장소|유료|결제|예측 산식|방법 계약")
VOTE = ("vc", "hr_0", "cio", "ce", "qh", "audit_head", "lab_head")
M0 = 16 * 60 + 20


DOCS = {"notes": "종목 예측 노트", "industry": "산업 리포트", "trends": "유가·거시·발언 보고", "quant": "퀀트 일보"}  # 결재선을 바꿀 수 있는 글
SIGNER = ("회장", "부회장", "C-Level", "과장")
LINES = DATA / "society" / "lines.json"


def signer(kind, default, day, people=()):
    """그 글을 마지막으로 결재할 사람. 간부회의가 바꾸었으면 그 사람, 아니면 지금까지의 사람. 쓰거나 검토한 사람은 결재하지 않는다"""
    x = (read_json(LINES) or {}).get(kind)
    return x["approver"] if x and x["from"] <= day.isoformat() and x["approver"] not in people else default


def ledger():
    return read_json(PATH) or []


def clean(p, i, roster):
    """에이전트가 낸 개편안을 정리한다. 쓸 수 없으면 None"""
    if not isinstance(p, dict) or p.get("kind") not in KINDS or not p.get("name") or not p.get("why") or not p.get("what"):
        return None
    if CORE.search(" ".join(str(p.get(k) or "") for k in ("name", "what"))):
        return None
    x = {"kind": p["kind"], "name": str(p["name"])[:20], "what": str(p["what"])[:200], "why": str(p["why"])[:200]}
    if p["kind"] == "결재선":  # 어느 글을 누가 마지막으로 결재하는가. 통합 리포트는 정관이 회장으로 정해 두었다
        if p.get("doc") not in DOCS or (roster.get(p.get("approver")) or {}).get("rank") not in SIGNER:
            return None
        x |= {"doc": p["doc"], "approver": p["approver"]}
    if p["kind"] == "팀 신설":
        roles = [str(t).strip()[:24] for t in p.get("roles") or [] if str(t).strip()][:6]
        if len(roles) < 2:
            return None
        x["roles"] = roles
    if p["kind"] in ("팀 분리", "팀 통합"):
        if p.get("room") not in {s["room"] for s in roster.values()}:
            return None
        x["room"] = p["room"]
    if p["kind"] == "회의 신설":
        hh = re.match(r"(\d{1,2}):(\d{2})", str(p.get("at") or ""))
        att = [a for a in dict.fromkeys(p.get("members") or []) if a in roster and a != i][:8]
        if not hh or p.get("day") not in tuple("월화수목금") or len(att) < 2:
            return None
        x |= {"m": max(540, min(1080, int(hh[1]) * 60 + int(hh[2]))), "wd": "월화수목금".index(p["day"]), "dur": max(10, min(60, int(p.get("dur") or 30))), "members": att}
    return x


SAY = {  # 찬반의 까닭. 임원마다 자기 눈으로 말한다: (찬성, 반대)
    "사람": (["지금 팀들이 지쳐 있습니다. 나눠 질 사람이 필요합니다.", "맡을 사람이 정해져야 일이 시작됩니다.", "한 사람이 겸해 온 일을 이제 제자리에 놓는 셈입니다.", "작게 시작해 석 달 뒤에 다시 봅시다.", "리포트에 바로 드러날 변화라고 봅니다.", "늦게 만들수록 더 비싸집니다.", "저는 이 일을 오래 기다렸습니다."],
             ["지금 인원으로 할 수 있는지 먼저 따져 봅시다.", "맡을 일이 옆 팀과 겹칩니다.", "석 달 뒤 무엇으로 성과를 잴지가 빠졌습니다.", "사람을 뽑기 전에 TF로 시험해 보시죠.", "새 팀보다 지금 팀의 빈자리가 급합니다.", "누구에게 보고하는 팀인지가 흐립니다.", "필요는 알겠지만 이번 분기는 아닙니다."]),
    "최근": ([], ["지난달에 만든 팀이 자리 잡는 것부터 보고 싶습니다.", "한 달에 두 번은 직원들이 숨이 찹니다.", "먼저 만든 팀의 첫 결과를 보고 정하시죠."]),
    "회의": (["짧게, 정해 놓고 만나는 편이 낫습니다.", "따로따로 묻던 것을 한자리에서 끝낼 수 있습니다.", "안건이 없는 주에는 쉬기로 하면 찬성입니다.", "얼굴을 보고 고치는 글이 더 빨리 좋아집니다.", "한 달만 해 보고 계속할지 정합시다."],
             ["회의가 늘면 분석할 시간이 줄어듭니다.", "메신저로 되는 일 같습니다.", "지금 있는 회의에 안건으로 넣어도 됩니다.", "그 시간대는 이미 일이 몰려 있습니다.", "무엇을 정하는 회의인지가 안 보입니다."]),
    "덜기": (["덜어 내는 일은 언제나 어렵지만 필요합니다.", "없어도 아무도 모를 일이라면 없애는 게 맞습니다.", "남는 시간을 분석에 쓰면 됩니다.", "두 번 하던 일을 한 번으로 줄이는 셈입니다."],
             ["없앤 뒤에 빈 곳을 누가 맡는지가 빠졌습니다.", "그 일을 아끼는 직원이 꽤 있습니다.", "한 번 없애면 되살리기 어렵습니다.", "줄이기 전에 고쳐 볼 길을 먼저 찾읍시다."]),
    "제도": (["규칙보다 먼저 몸에 밴 일이라 적어 두는 게 맞습니다.", "예외가 생기면 그때 고치면 됩니다.", "누가 봐도 같은 뜻으로 읽힙니다.", "지킬 수 있는 만큼만 적혀 있어 좋습니다."],
             ["지켜지지 않을 규칙은 없는 편이 낫습니다.", "현장의 말을 한 번 더 듣고 정합시다.", "지금 조문으로도 할 수 있는 일입니다.", "문장이 넓어 사람마다 다르게 읽겠습니다."])}


def vote(D, i, x, used=()):
    """이 임원의 찬반과 까닭. 회사의 실제 상태와 자기 성향으로 정한다."""
    S, A, t = D.S, D.A, D.S[i]["tendency"]
    g = rng("vote", D.day.isoformat(), i, x["name"])
    v = .58 + .3 * (t.get("risk", .5) - .5) + .24 * (g.random() - .5)
    tired = sum(a["stress"] for a in A.values()) / max(1, len(A)) > .4
    r = (D.st.get("rel") or {}).get("|".join(sorted((i, x["by"])))) or {}
    v += (r.get("aff", 50) - 50) / 250 - r.get("riv", 0) / 400  # 사이도 표에 섞인다
    k, recent = {"팀 신설": "사람", "팀 분리": "사람", "회의 신설": "회의", "회의 폐지": "덜기", "팀 통합": "덜기", "제도": "제도", "결재선": "제도"}[x["kind"]], 0
    if k == "사람":
        recent = x["kind"] == "팀 신설" and sum(y["ok"] and y["kind"] == "팀 신설" and (D.day - dt.date.fromisoformat(y["date"])).days < 30 for y in ledger())
        v += (.12 if tired else -.03) - .15 * recent
    elif k == "회의":
        v -= .12 if tired else 0
    elif k == "덜기":
        v += .1
    ok = v >= .5
    L = SAY[k][0 if ok else 1] + (SAY["최근"][1] if recent and not ok else [])
    return ok, next((s for s in g.sample(L, len(L)) if s not in used), L[0])


def step(D):
    """그날 나온 개편안 가운데 하나를 간부회의에 올린다."""
    S, iso, L = D.S, D.day.isoformat(), ledger()
    if D.wd >= 5 or "chairman" not in S:
        return
    got = next((x for x in L if x["date"] == iso), None)
    if not got:
        P = [(i, d["reform"]) for i, d in sorted(D.ai.items()) if d.get("reform") and i in S and not any(y["name"] == d["reform"]["name"] and (D.day - dt.date.fromisoformat(y["date"])).days < 30 for y in L)]
        if not P or D.cut is None or D.cut < M0 - 40 or D.cut > M0 + 30:  # 회의 전에 정해 적고, 그 뒤로는 적힌 대로 보인다
            return
        i, x = max(P, key=lambda p: (S[p[0]]["power"], p[0]))
        x = {"id": f"{iso}-{i}", "date": iso, "by": i, **x}
        V = []
        for j in VOTE:
            if j in S and j != i and D.free(j, M0, M0 + 30):
                V.append((j, *vote(D, j, x, {s for _, _, s in V})))
        if len(V) < 3:
            return
        yes = sum(a for _, a, _ in V)
        x |= {"m": x.get("m"), "votes": [{"who": j, "ok": a, "say": s} for j, a, s in V], "ok": yes * 2 > len(V)}
        if x["kind"] == "팀 신설":
            x |= {"room": f"t{iso.replace('-', '')[2:]}_desk", "near": None}
        L.append(x)
        write_json(PATH, L)
        got = x
        if x["ok"]:
            carry(D, x)
    x, i = got, got["by"]
    if i not in S:
        return
    names = lambda ok: ", ".join(S[v["who"]]["title"] for v in x["votes"] if v["ok"] == ok and v["who"] in S) or "없음"
    att = [v["who"] for v in x["votes"] if v["who"] in S] + ([i] if i != "chairman" else [])
    at = str(len(att) - 1) if i != "chairman" else "A"
    a, b = next((v for v in x["votes"] if v["ok"]), x["votes"][0]), next((v for v in x["votes"] if not v["ok"]), x["votes"][-1])
    D.add(M0, "meeting", "chairman", "exec_meeting", f"{x['name']} 안건을 들어 봅시다.", dur=30, with_=att, title=f"개편 심의: {x['name']}"[:30], kind="심의",
          dlg=[["A", f"{x['name']} 안건을 들어 봅시다."], [at, x["what"][:60]], [at, x["why"][:60]], [str(att.index(a["who"])), a["say"]], [str(att.index(b["who"])), b["say"]], ["A", "찬성이 많습니다. 그렇게 합시다. 바뀌는 것을 빠짐없이 적어 두세요." if x["ok"] else "오늘은 접어 둡시다. 나온 걱정에 답을 달아 다시 가져오세요."]])
    n, k = sum(v["ok"] for v in x["votes"]), len(x["votes"])
    t = f"{iso}T{(M0 + 35) // 60:02d}:{(M0 + 35) % 60:02d}+09:00"
    after = {"팀 신설": "방 공사와 채용을 시작한다.", "팀 분리": "이번 주 금요일 HR이 사람을 나눈다.", "결재선": "다음 근무일에 여는 글부터 새 결재선을 따른다.", "팀 통합": "이번 주 금요일 HR이 시행한다.", "회의 신설": "다음 주부터 일정표에 넣는다.", "회의 폐지": "다음 주부터 열지 않는다.", "제도": "오늘부터 시행하고 사규에 적는다."}[x["kind"]]
    D.notices.append({"t": t, "cat": "개편", "title": f"[간부회의] {x['name']} {'의결' if x['ok'] else '부결'}", "pin": (D.day + dt.timedelta(days=3)).isoformat() if x["ok"] else None,
                      "body": f"{S[i]['title']}의 발의다. {x['what'].rstrip('.')}. 까닭: {x['why'].rstrip('.')}. 찬성 {n}명({names(True)}), 반대 {k - n}명({names(False)}). " + (after if x["ok"] else "나온 걱정을 풀어 다시 올릴 수 있다.")})
    D.say(M0 + 35, "개편", f"[간부회의] {josa(x['name'], '을', '를')} 찬성 {n}, 반대 {k - n}{'으로' if (k - n) % 10 in (0, 3, 6) else '로'} {'의결했다' if x['ok'] else '부결했다'}. {x['kind']}, 발의 {S[i]['title']}.", [i, "chairman"])


def carry(D, x):
    """의결한 것을 실제로 잇는다. 방과 층은 works.py 가, 팀 나누기는 hr.py 가 이 기록을 읽어 한다."""
    from needs import workday
    import rulebook
    iso = D.day.isoformat()
    if x["kind"] == "팀 신설":
        H = read_json(COMPANY / "hires.json") or []
        dept = D.S[x["by"]]["dept"]
        start = workday(D.day, 9)  # 공사와 면접을 마치는 날
        rank = lambda k: "팀장" if k == 0 else "애널리스트" if dept.startswith(("RA", "Quant", "산업", "섹터", "금", "기술", "여론", "규제")) else "연구원" if dept == "연구소" else "매니저"
        H += [{"id": f"{x['room']}_f{k}", "title": t, "rank": rank(k), "dept": dept, "room": x["room"], "date": workday(D.day, 2).isoformat(), "at": 10 * 60 + 10 * k, "start": start.isoformat(), "by": x["by"], "where": x["name"], "why": x["why"]} for k, t in enumerate(x["roles"])]
        write_json(COMPANY / "hires.json", H)
    elif x["kind"] == "회의 신설":
        write_json(MEET, (read_json(MEET) or []) + [{"do": "add", "title": x["name"], "wd": x["wd"], "m": x["m"], "dur": x["dur"], "chair": x["by"], "members": x["members"], "from": workday(D.day, 1).isoformat(), "id": x["id"]}])
    elif x["kind"] == "회의 폐지":
        write_json(MEET, (read_json(MEET) or []) + [{"do": "drop", "title": x["name"], "from": workday(D.day, 1).isoformat(), "id": x["id"]}])
    elif x["kind"] == "결재선":
        write_json(LINES, {**(read_json(LINES) or {}), x["doc"]: {"approver": x["approver"], "from": workday(D.day, 1).isoformat(), "id": x["id"]}})
    elif x["kind"] == "제도":
        rulebook._put(rulebook.LEDGER, {"id": f"{x['id']}-reform", "at": f"{iso}T{(M0 + 35) // 60:02d}:{(M0 + 35) % 60:02d}+09:00", "book": "work", "article": x["name"], "text": [x["what"]], "why": x["why"], "by": x["by"], "sign": "간부회의 의결, 회장 결재"})


def meetings(day, base):
    """정기 회의 목록에 개편을 입힌다."""
    for c in read_json(MEET) or []:
        if c["from"] > day.isoformat():
            continue
        if c["do"] == "drop":
            base = [r for r in base if r[0] != c["title"]]
        elif c["wd"] == day.weekday() and not any(r[0] == c["title"] for r in base):
            base = base + [(c["title"], c["m"], c["dur"], c["chair"], "f3_meeting", c["members"])]
    return base


def asked(day, kind, days=7):
    """이번 주 간부회의가 나누거나 합치라고 의결한 방"""
    return [x["room"] for x in ledger() if x["ok"] and x["kind"] == kind and 0 <= (day - dt.date.fromisoformat(x["date"])).days < days]


def export(api):
    write_json(api / "org" / "reforms.json", ledger()[::-1])
