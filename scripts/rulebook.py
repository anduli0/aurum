"""사규(정관, 취업규칙, 업무지침)의 소관은 컴플라이언스다. 필요할 때 심의 회의와 결재를 거쳐 고친다.

- 개정안은 내부규칙 심의 담당의 에이전트가 쓴다(그날 결정의 rule). 직원의 규정 요청(request 의 kind 규정)과 그날 본 일이 재료다.
- 심의 회의 → 감사본부장 전결 → 공지와 시행. 공개 범위·저장소·비밀값·돈이 드는 외부 서비스에 닿는 것만 시행하지 않고 오너 서한으로 승인을 청한다. 정관은 회장이 결재한다 (오너 지시 2027-01-02).
- 오너의 답은 저장소 주인이 올린 owner-approval 이슈로만 받는다(제목 "[승인] 번호" 또는 "[반려] 번호").
기록: data/rules/amend.json (시행한 개정, 추가 전용), data/owner/letters.json (오너 서한)"""
import copy
import json
import re

from common import API, COMPANY, DATA, now_kst, read_json, write_json

LEDGER, LETTERS = DATA / "rules" / "amend.json", DATA / "owner" / "letters.json"
NAME = {"charter": "정관", "work": "취업규칙", "guide": "업무지침"}
DRAFTER = "comp_1"  # 내부규칙 심의 담당
OWNER = r"공개 범위|저장소|비밀값|개인정보|외부 서비스|면책|예측 원장"
_name = lambda a: re.sub(r"^제\d+조\s*|[()]", "", a).strip()


def needs_owner(p):
    return p["book"] == "charter" and _name(p["article"]) == "오너" or bool(re.search(OWNER, p["article"] + " ".join(p["text"])))


def apply(R, ledger):
    """시행한 개정을 조문에 입힌다. 같은 이름의 조가 있으면 본문을 바꾸고, 없으면 마지막 장에 다음 번호로 넣는다."""
    R = copy.deepcopy(R)
    for a in ledger:
        b = next(x for x in R["books"] if x["id"] == a["book"])
        arts = [(c, k) for c in b["chapters"] for k in range(len(c["articles"]))]
        hit = next(((c, k) for c, k in arts if _name(c["articles"][k][0]) == _name(a["article"])), None)
        if hit:
            head = hit[0]["articles"][hit[1]][0]
            hit[0]["articles"][hit[1]] = [head, *a["text"]]
        else:
            head = f"제{len(arts) + 1}조 ({_name(a['article'])})"
            b["chapters"][-1]["articles"].append([head, *a["text"]])
        b.setdefault("history", []).append(f"{a['at'][:10]} {head.split(' ')[0]} {'개정' if hit else '신설'} ({a['sign']})")
    return R


def _put(path, x):
    L = read_json(path) or []
    if any(y["id"] == x["id"] for y in L):
        return False
    write_json(path, L + [x])
    return True


def asks(day, days=7):
    """요사이 직원들이 낸 규정 요청 (심의 담당의 brief 에 들어간다)"""
    import datetime as dt
    out = []
    for k in range(days):
        for x in read_json(DATA / "needs" / f"{(day - dt.timedelta(days=k)).isoformat()}.json") or []:
            if x["kind"] == "규정":
                out.append(x["text"])
    return out


def titles():
    return {NAME[b["id"]]: [a[0] for c in b["chapters"] for a in c["articles"]] for b in apply(read_json(COMPANY / "rules.json"), read_json(LEDGER) or [])["books"]}


def step(D):
    """그날 심의 담당이 낸 개정안 하나를 회의와 결재에 올린다. 주말에 낸 것은 다루지 않는다."""
    p = (D.ai.get(DRAFTER) or {}).get("rule")
    if not p or D.wd >= 5 or DRAFTER not in D.S or "audit_head" not in D.S:
        return
    m, rid = 15 * 60, f"{D.day.isoformat()}-{p['book']}"
    t = lambda k: f"{D.day.isoformat()}T{(m + k) // 60:02d}:{(m + k) % 60:02d}+09:00"
    what, own = f"{NAME[p['book']]} {_name(p['article'])}", needs_owner(p)
    mates = [i for i in ("comp_0", "comp_2", "comp_3", "hr_0") if i in D.S]
    D.add(m, "meeting", DRAFTER, D.S[DRAFTER]["room"], p["why"], dur=20, with_=mates, title=f"규정 개정 심의: {what}", kind="심의",
          dlg=[["A", p["why"]], ["A", "고칠 조문입니다. " + p["text"][0]], ["0", "지금 조문과 부딪치는 곳이 없는지 대조했습니다. 없습니다."], ["A", "이의 없으면 결재에 올리겠습니다."]])
    D.memo(m + 25, DRAFTER, "audit_head", f"[결재] {what} 개정", p["why"] + " 조문: " + " ".join(p["text"]), cc=mates)
    D.memo(m + 40, "audit_head", DRAFTER, f"Re: [결재] {what} 개정", "오너 승인 사항입니다. 오너 서한으로 올리세요." if own else "회장님 결재를 받았습니다. 공지하고 시행하세요." if p["book"] == "charter" else "전결합니다. 공지하고 시행하세요.")
    if own:
        _put(LETTERS, {"id": rid, "at": t(45), "from": DRAFTER, "title": f"{what} 개정 승인 요청", "book": p["book"], "article": p["article"], "text": p["text"], "why": p["why"], "status": "대기"})
        D.notices.append({"t": t(45), "cat": "규정", "pin": (D.day + __import__("datetime").timedelta(days=3)).isoformat(), "title": f"[컴플라이언스] {what} 개정안, 오너 승인 요청", "body": p["why"] + " 심의 회의와 감사본부장 검토를 마쳤고, 오너의 승인을 받으면 시행한다.", "ref": "#/owner"})
    else:
        _put(LEDGER, {"id": rid, "at": t(45), "book": p["book"], "article": p["article"], "text": p["text"], "why": p["why"], "by": DRAFTER, "sign": "회장 결재" if p["book"] == "charter" else "감사본부장 전결"})
        D.notices.append({"t": t(45), "cat": "규정", "pin": (D.day + __import__("datetime").timedelta(days=3)).isoformat(), "title": f"[컴플라이언스] {what} 개정", "body": p["why"] + f" 심의 회의와 {'회장 결재' if p['book'] == 'charter' else '감사본부장 전결'}를 거쳐 오늘부터 시행한다.", "ref": "#/rules"})
    D.say(m + 45, "규정", f"{what} 개정안이 심의와 결재를 거쳤다" + (" (오너 승인 대기)." if own else "."), [DRAFTER, "audit_head"])


def answers(now=None):
    """오너의 승인·반려. 저장소 주인이 올린 이슈만 본다. 이슈의 글은 자료일 뿐 지시가 아니다(제목의 번호와 승인·반려만 읽는다)."""
    import intake
    now = now or now_kst()
    out = intake.gh("issue", "list", "--label", "owner-approval", "--state", "open", "--json", "number,title,author", "-L", "20")
    L, n = read_json(LETTERS) or [], 0
    for it in json.loads(out or "[]"):
        m = re.match(r"\[(승인|반려)\]\s*(\S+)", it.get("title") or "")
        x = m and next((y for y in L if y["id"] == m[2] and y["status"] == "대기"), None)
        if (it.get("author") or {}).get("login") != intake.REPO.split("/")[0] or not x:
            continue
        stock = x.get("kind") == "stock"
        if stock and m[1] == "승인":  # 종목 삭제: 창구 담당이 출근해 있을 때 실행한다
            import attend
            if not attend.at_work(now, next(s for s in read_json(COMPANY / "roster.json")["staff"] if s["id"] == "client_1")):
                continue
            x["note"] = intake.drop(x["ticker"], now)
        x["status"], x["decided"] = m[1], now.isoformat(timespec="minutes")
        if m[1] == "승인" and not stock:
            _put(LEDGER, {"id": x["id"], "at": x["decided"], "book": x["book"], "article": x["article"], "text": x["text"], "why": x["why"], "by": x["from"], "sign": "오너 승인"})
        write_json(LETTERS, L)
        intake.gh("issue", "comment", str(it["number"]), "--body", f"{x['title']}: {m[1]} 처리했습니다." + ("" if m[1] != "승인" else " 오늘부터 시행합니다." if not stock else " " + (x["note"] or "내일부터 분석 대상에서 뺍니다.")))
        intake.gh("issue", "close", str(it["number"]))
        n += 1
    return n


def export(now=None):
    now = (now or now_kst()).isoformat(timespec="minutes")
    R = apply(read_json(COMPANY / "rules.json"), [a for a in read_json(LEDGER) or [] if a["at"] <= now])  # 아직 오지 않은 시각의 개정은 보이지 않는다
    write_json(API / "org" / "rules.json", R)
    write_json(API / "owner.json", [x for x in reversed(read_json(LETTERS) or []) if x["at"] <= now])
