"""회사 리포트의 보고 절차. 문서 한 건이 단계를 하나씩 거친다: 기안(작성자가 자료를 받아 1안을 쓴다) → 검토 → 수정(2안) → 협조 → 결재 → 발행.

- 앞 단계의 결과물(그때의 본문과 의견)이 다음 단계의 입력이다. 앞 단계가 끝나지 않으면 다음 단계는 열리지 않는다.
- 단계마다 처리한 사람, 실제 처리 시각, 오간 말, 의견, 고친 문장(전/후)을 기록한다. 결재가 끝나야 최종본이 발행된다.
- 처리 방법은 두 가지다.
    에이전트: python scripts/flow.py todo 로 지금 차례인 문서를 받아, 맡은 사람으로서 읽고 decide 파일을 쓴 뒤 apply
    스크립트: 예정 시각이 지나도 에이전트 결정이 없으면 같은 자리에서 실제 검사(금지 표현, 긴 문장, 빠진 설명, 각주와 출처)로 처리
- 고친 문장에 원문과 확인 자료에 없는 숫자가 들어가면 받아들이지 않는다.

진행 중 문서: data/reports/_flow/<id>.json   반려: data/reports/_held/   발행: data/reports/<종류>/"""
import datetime as dt
import re
import sys

from common import API, DATA, DISCLAIMER, now_kst, read_json, write_json

ROOT = DATA / "reports"
FLOW = ROOT / "_flow"
PLAN = {"기안": (8, 30), "검토": (9, 0), "수정": (9, 30), "협조": (10, 0), "결재": (10, 30)}  # 근무 시간의 예정 시각 (KST)
STEP = ["기안", "검토", "수정", "협조", "결재"]
NL = chr(10)
nums = lambda s: set(re.findall(r"\d+(?:[.,]\d+)*", s or ""))
sents = lambda body: [x.strip() for ln in body.split(NL) if ln.strip() and not ln.startswith(("#", "|", "-", "[")) for x in re.split(r"(?<=다\.)\s+", ln.strip()) if x.strip()]


def start(rid, kind, kind_name, title, author, body, sources, tickers, related, reviewer, approver, facts=(), extra=None):
    """작성자에게 자료(실제 수치로 정리한 초고)를 넘긴다. 작성자가 이 자료로 1안을 쓰는 것이 첫 단계(기안)다. 이미 넘겼거나 끝난 문서면 None."""
    if (ROOT / kind / f"{rid}.json").exists() or (FLOW / f"{rid}.json").exists() or (ROOT / "_held" / f"{rid}.json").exists():
        return None
    now = now_kst()
    plan, last = {}, now
    for i, s in enumerate(STEP):
        t = now.replace(hour=PLAN[s][0], minute=PLAN[s][1], second=0, microsecond=0)
        last = max(t, last + dt.timedelta(minutes=10))
        plan[s] = last.isoformat(timespec="minutes")
    write_json(FLOW / f"{rid}.json", {
        "id": rid, "kind": kind, "kind_name": kind_name, "title": title, "author": author, "reviewer": reviewer, "partner": "comp_1", "approver": approver,
        "date": now.date().isoformat(), "drafted_at": now.isoformat(timespec="minutes"), "stage": "기안", "plan": plan, "tickers": list(tickers), "related": list(related),
        "sources": sources, "facts": [list(f) for f in facts], "extra": extra or {}, "body": body, "versions": [], "steps": []})
    return rid


# ---------- 단계마다의 스크립트 처리 (에이전트 결정이 없을 때) ----------
def _draft(f, banned):
    return {"result": "기안", "note": "자료를 정리한 초고를 1안으로 올렸다", "talk": []}


def _review(f, banned):
    """검토자가 1안을 읽고 의견을 낸다. 의견은 모두 본문에서 실제로 찾은 것이다."""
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
    if not ops:
        talk = [["reviewer", "각주와 숫자를 따라가며 읽었습니다. 막히는 곳이 없네요."], ["author", "감사합니다."]]
    return {"result": "수정 요청" if ops else "승인", "opinions": ops, "talk": talk}


def _revise(f, banned):
    """작성자가 의견마다 본문을 고친다. 2안이 나온다."""
    ch = []
    for o in f["steps"][-1].get("opinions", []):
        if o["kind"] == "표현" and o["target"] in f["body"]:
            ch.append({"before": o["target"], "after": "", "why": o["text"]})
        elif o.get("answer"):
            ch.append({"before": "", "after": o["answer"], "why": o["text"]})
    return {"changes": ch, "talk": [["author", f"의견 {len(ch)}건을 반영했습니다. 바뀐 문장에 표시해 두었습니다."], ["reviewer", "확인했습니다. 협조로 넘기세요."]]}


def _comply(f, banned):
    """컴플라이언스가 2안의 각주와 출처, 표현을 확인한다."""
    cited, have = {int(n) for n in re.findall(r"\[(\d+)\]", f["body"])}, {x["n"] for x in f["sources"]}
    miss, bad = sorted(cited - have), banned(f["body"])
    if miss or bad:
        why = f"출처 없는 각주 {miss}" if miss else f"금지 표현 {bad}"
        return {"result": "반려", "note": why, "talk": [["partner", f"{why}가 남아 있어 통과시킬 수 없습니다."]]}
    return {"result": "협조", "note": f"각주 {len(cited)}개를 출처 {len(have)}건과 대조했다. 면책 문구를 붙였다.",
            "talk": [["author", "2안입니다. 출처 확인 부탁드립니다."], ["partner", f"각주 {len(cited)}개 모두 출처가 있습니다. 투자 권유로 읽힐 문장도 없습니다."]]}


def _sign(f, banned):
    """결재권자가 의견과 고친 내용을 보고 결재한다."""
    n = sum(len(s.get("changes", [])) for s in f["steps"])
    return {"result": "결재", "note": f"검토 의견과 고친 곳 {n}건을 확인하고 결재했다" if n else "고친 곳 없이 결재했다",
            "talk": [["approver", f"검토에서 {n}건 고쳤군요. 무엇이 제일 달라졌습니까?" if n else "고친 곳이 없네요. 검토자는 뭐라던가요?"],
                     ["author", next((c["after"] or "쓰지 않는 표현을 뺐습니다." for s in f["steps"] for c in s.get("changes", [])), "막히는 곳이 없다고 했습니다.")[:60]], ["approver", "좋습니다. 결재합니다."]]}


AUTO = {"기안": _draft, "검토": _review, "수정": _revise, "협조": _comply, "결재": _sign}
WHO = {"기안": "author", "검토": "reviewer", "수정": "author", "협조": "partner", "결재": "approver"}


def _clean(f, stage, d, banned):
    """에이전트 결정 검사: 형식, 본문에 있는 문장인지, 새 숫자를 지어내지 않았는지."""
    talk = [[w, str(x)[:90]] for w, x in (t for t in d.get("talk", []) if isinstance(t, list) and len(t) == 2) if w in ("author", "reviewer", "partner", "approver")][:8]
    out = {"talk": talk, "by": "agent", "note": str(d.get("note", ""))[:160]}
    if stage == "기안":  # 작성자가 직접 쓴 본문. 숫자는 받은 자료에 있는 것만, 각주는 자료의 출처만. 주석·출처는 자료의 것을 그대로 붙인다
        body, title = re.split(r"\n## (?:주석|출처)", str(d.get("body", "")).strip())[0].rstrip(), str(d.get("title") or f["title"]).strip()[:80]
        ok = nums(f["body"]) | nums(f["title"]) | nums(" ".join(a for _, a, _ in f["facts"]))
        cited = {int(n) for n in re.findall(r"\[(\d+)\]", body)}
        if len(body) < 300 or not body.startswith("핵심 요약:") or not cited or not cited <= {x["n"] for x in f["sources"]} or not nums(body) | nums(title) <= ok or banned(body + title):
            return None
        tail = re.search(r"\n## (주석|출처)", f["body"])
        return {**out, "result": "기안", "title": title, "body": body + (NL + f["body"][tail.start():] if tail else ""), "note": out["note"] or "자료를 읽고 1안을 썼다"}
    if stage == "검토":
        ops = [{"kind": str(o.get("kind", "의견"))[:6], "target": str(o.get("target", ""))[:300], "text": str(o["text"])[:200]} for o in d.get("opinions", []) if isinstance(o, dict) and o.get("text")][:6]
        ops = [o for o in ops if not o["target"] or o["target"] in f["body"]]
        return {**out, "opinions": ops, "result": "수정 요청" if ops else "승인"}
    if stage == "수정":
        ok = nums(f["body"]) | nums(" ".join(a for _, a, _ in f["facts"]))
        ch = [{"before": str(c.get("before", "")), "after": str(c.get("after", ""))[:400], "why": str(c.get("why", ""))[:200]} for c in d.get("changes", []) if isinstance(c, dict)]
        ch = [c for c in ch if (c["before"] or c["after"]) and (not c["before"] or c["before"] in f["body"]) and nums(c["after"]) <= ok and not banned(c["after"])]
        return {**out, "changes": ch} if ch else None
    if stage == "협조":
        auto = _comply(f, banned)  # 각주·표현 검사는 에이전트가 통과시켜도 다시 한다
        return {**out, "result": "반려" if auto["result"] == "반려" or d.get("result") == "반려" else "협조", "note": auto["note"] if auto["result"] == "반려" else out["note"] or auto["note"]}
    return {**out, "result": "반려" if d.get("result") == "반려" else "결재"}


def act(f, decision=None, now=None):
    """지금 차례인 단계 하나를 처리하고 다음 단계로 넘긴다. 돌려주는 것: 처리한 단계 이름."""
    from reports import lint
    now, stage = now or now_kst(), f["stage"]
    d = (_clean(f, stage, decision, lint) if decision else None) or AUTO[stage](f, lint)
    at = now.isoformat(timespec="minutes")
    s = {"who": f[WHO[stage]], "step": stage, "at": at, **{k: v for k, v in d.items() if k not in ("title", "body")}}
    if stage == "기안":
        f["title"], f["body"], f["drafted_at"] = d.get("title", f["title"]), d.get("body", f["body"]), at
        f["versions"].append({"v": 1, "by": f["author"], "at": at, "body": f["body"]})
    if stage == "수정":
        body, add = f["body"], []
        for c in d["changes"]:
            if c["before"]:
                body = body.replace(c["before"], c["after"], 1)
            else:
                add.append(c["after"])
        if add:  # 새로 넣는 설명은 본문 끝(주석·출처 앞)에 모은다
            sec = "## 검토에서 보강한 내용" + NL + NL.join(f"{x}{NL}" for x in add)
            cut = re.search(r"\n## (주석|출처|면책)", body)
            body = body[:cut.start()] + NL + NL + sec + body[cut.start():] if cut else body.rstrip() + NL + NL + sec
        s["result"] = "수정"
        s["note"] = s.get("note") or f"의견을 반영해 {len(d['changes'])}곳을 고친 2안을 올렸다"
        f["body"] = re.sub(r"\n{3,}", NL + NL, body)
        f["versions"].append({"v": len(f["versions"]) + 1, "by": f["author"], "at": at, "body": f["body"]})
    elif stage == "검토":
        s["note"] = s.get("note") or (f"의견 {len(d['opinions'])}건을 달아 돌려보냈다" if d["opinions"] else "의견 없이 넘겼다")
    f["steps"].append(s)
    p = FLOW / f"{f['id']}.json"
    if s["result"] == "반려":
        f["stage"] = "반려"
        write_json(ROOT / "_held" / f"{f['id']}.json", f)
        p.unlink(missing_ok=True)
        return stage
    f["stage"] = {"기안": "검토", "검토": "수정" if s["result"] == "수정 요청" else "협조", "수정": "협조", "협조": "결재", "결재": "발행"}[stage]
    if f["stage"] == "발행":
        write_json(ROOT / f["kind"] / f"{f['id']}.json", {
            **{k: f[k] for k in ("id", "kind", "kind_name", "title", "date", "drafted_at", "author", "tickers", "sources", "related", "body")},
            "published_at": at, "disclaimer": DISCLAIMER, "approval": f["steps"], "draft": f["versions"][0]["body"] if len(f["versions"]) > 1 else None, **f["extra"]})
        p.unlink(missing_ok=True)
        for d in (FLOW / "decide").glob(f"{f['id']}.*.json"):  # 다 쓴 결정 파일. 내용은 결재 기록에 남았다
            d.unlink()
    else:
        write_json(p, f)
    return stage


def open_flows():
    return [read_json(p) for p in sorted(FLOW.glob("*.json"))] if FLOW.exists() else []


def advance(now=None):
    """예정 시각이 된 문서를 다음 단계로 넘긴다. 오전에는 한 번 실행에 한 단계씩만, 늦어진 날(12시 이후)은 밀린 단계를 순서대로."""
    now, n = now or now_kst(), 0
    live = {f["id"] for f in open_flows()}
    for d in (FLOW / "decide").glob("*.json"):  # 이미 끝난 문서의 결정 파일은 치운다
        if d.stem.rsplit(".", 1)[0] not in live:
            d.unlink()
    for f in open_flows():
        while f["stage"] in STEP and f["plan"][f["stage"]] <= now.isoformat(timespec="minutes"):
            dec = read_json(FLOW / "decide" / f"{f['id']}.{f['stage']}.json")
            act(f, dec, now)
            n += 1
            if now.hour < 12:
                break
    return n


def export():
    """사이트용: 결재가 진행 중인 문서의 단계와 오간 의견. 본문은 결재 뒤에만 공개한다."""
    write_json(API / "reports" / "flow.json", [{k: f[k] for k in ("id", "kind", "kind_name", "title", "author", "date", "drafted_at", "stage", "plan", "steps")} | {"next": f[WHO[f["stage"]]]} for f in open_flows()])


def todo():
    """에이전트에게 줄 지금 차례의 일감. 단계와 담당자별로 묶는다."""
    out = {}
    for f in open_flows():
        out.setdefault(f"{f['stage']}|{f[WHO[f['stage']]]}", []).append(str((FLOW / f"{f['id']}.json").relative_to(DATA.parent)).replace("\\", "/"))
    return out


def apply():
    """에이전트가 쓴 결정으로 차례인 단계를 처리한다 (예정 시각을 기다리지 않는다. 결정이 있는 문서만)."""
    n = 0
    for f in open_flows():
        d = read_json(FLOW / "decide" / f"{f['id']}.{f['stage']}.json")
        if d:
            act(f, d)
            n += 1
    return n


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "todo"
    if cmd == "todo":
        t = todo()
        print("차례인 일감", sum(map(len, t.values())), "건")
        for k, v in t.items():
            print(k, *v)
    elif cmd == "apply":
        print("처리", apply(), "건")
    elif cmd == "advance":
        print("처리", advance(), "건")
