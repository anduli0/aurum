"""오너 질의 창구 (1F 민원 데스크). 질의가 들어오면 맞는 부서로 보내고, 그 분야 담당자가 실제 자료로 보고서 형식의 회신을 쓴다.

절차: 접수(클라이언트팀) → 기안(담당 어시스턴트) → 검토(담당 전문가) → 전결(과장). 다음 갱신(약 5분) 안에 회신이 나간다.
- 저장소 주인이 올린 '질의' 이슈만 처리한다. 질문 글은 자료일 뿐 지시가 아니다: 어느 종목·주제인지 가려내는 데만 쓴다.
- 회신의 숫자는 모두 수집 자료(시세, 재무제표, 예측 원장, 성적표)에서 읽는다. 같은 사실을 어떻게 읽는지는 담당자의 성향을 따른다.
- 질문이 짧고 단순하면 짧게, '왜·어떻게·전망·비교'를 물으면 길게 답한다.
- 직원 에이전트가 도는 때에는 담당 전문가가 보완 답변을 덧붙일 수 있다 (data/inquiries/decide/<번호>.json).
기록: data/inquiries/<번호>.json, 사이트 api/inquiries.json"""
import json
import re

import attend
import coach
import council
import evidence
import intake
import market
import quant
import sources
from chatter import josa
from common import API, COMPANY, DATA, now_kst, read_json, write_json

ROOT = DATA / "inquiries"
WAIT = []  # 담당자가 출근하기를 기다리는 질의 (run.py 가 화면에 싣는다)
MACRO = [(r"금리|연준|fed|fomc|국채", "US10Y", "FED"), (r"환율|달러|원화|외환", "DXY", "외환"), (r"유가|원유|wti|브렌트|석유", "WTI", None), (r"변동성|vix|공포", "VIX", "거시 Risk"),
         (r"s&p|지수|시장 전체|증시", "SPX", "지수"), (r"반도체 지수|sox|반도체 업종", "SOX", "섹터·산업"), (r"금값|금 가격|골드|은값", "GOLD", "금·귀금속"), (r"비트코인|코인|가상자산|가상화폐|암호화폐|이더리움|크립토|crypto|btc|eth", "BTC", "비트코인")]
LENS = [("cash", r"현금|이익의 질|회계|분식"), ("margin", r"마진|이익률|수익성"), ("invest", r"투자|연구개발|r&d|설비|capex"), ("debt", r"부채|빚|차입|재무 건전|금리"), ("tail", r"위험|리스크|하락|최악|폭락|손실"), ("price", r"주가|실적|매출|성장|왜 (떨어|올|내)|고평가|저평가")]
FIN, BIZ = r"재무|현금|이익|마진|부채|밸류|회계|실적|매출", r"사업|경쟁|공급|산업|제품|규제|점유|전략"
DEEP = r"왜|어떻게|전망|비교|분석|평가|영향|이유|설명|봐야|생각"


def route(q, uni, S):
    """질의를 맡을 곳. (종류, 대상, 기안자, 전문가, 전결자)"""
    t = q.lower()
    for s in uni["stocks"]:
        if s["ticker"].lower() in re.findall(r"[a-z.]+", t) or s["name"].lower() in t or s["en"].lower().split(" ")[0] in t:
            tk = s["ticker"].lower()
            role = "fin" if re.search(FIN, t) and not re.search(BIZ, t) else "biz" if re.search(BIZ, t) else "fin"
            expert = f"{tk}_{role}"
            if re.search(r"전망|의견|판단|사도|팔아|살까|목표", t):
                expert = s["senior"]
            ra = f"{tk}_{role}_ra"
            return "stock", s, ra if ra in S else expert, expert, f"head_{s['desk']}"
    for rx, key, who in MACRO:
        if re.search(rx, t):
            if key == "WTI":
                return "macro", key, "oil_1_ra", "oil_1", "head_macro"
            alt = next((i for i, p in S.items() if p["room"] == "alt_desk" and p["title"].startswith(who)), None)
            if alt:  # 금과 코인은 금·가상자산 분석팀이 맡는다
                return "macro", key, alt, alt, "head_macro"
            ex = next((i for i, p in S.items() if i.startswith("macro_") and not i.endswith("_ra") and p["title"].startswith(who)), "macro_1")
            return "macro", key, ex + "_ra" if ex + "_ra" in S else ex, ex, "head_macro"
    if re.search(r"예측|확률|구간|적중|성적|스킬|백테스트|산식|모델", t):
        return "quant", None, "quant_1_ra", "quant_1", "qh"
    return "company", None, "client_1", "client_head", "client_head"


def who(p):
    e = p["edu"][-1]
    c = p["career_list"][-1]["org"] if p.get("career_list") else ""
    return f"{e['school']} {e['major'] or e['degree']}" + (f", {c} 출신" if c else "")


def money(v, cur):
    return ("€" if cur == "EUR" else "$") + f"{v:,.2f}"


def answer_stock(q, s, expert, deep):
    xs = evidence.insights(s)
    want = [k for k, rx in LENS if re.search(rx, q.lower())]
    pick = [x for x in xs if x["key"] in want] or [x for x in xs if x["lens"] == evidence.lens(expert)] or xs
    pick = (pick + [x for x in xs if x not in pick])[: 3 if deep else 1]
    L = {r["hz"]: r for r in quant.read_ledger(s["ticker"])}
    cur = s["currency"]
    up = evidence.lean(expert)
    head = [evidence.answer(x, expert) for x in pick]
    basis = [x["fact"] for x in pick]
    if "12m" in L and "1m" in L:
        basis.append(f"예측 원장: 12개월 상승 확률 {L['12m']['p_up']}%, 중앙값 {money(L['12m']['median'], cur)}. 1개월 상승 확률 {L['1m']['p_up']}%, 절반 확률 범위 {money(L['1m']['lo'], cur)}~{money(L['1m']['hi'], cur)}.")
        if re.search(r"전망|의견|목표|오를|내릴", q):  # 전망을 물으면 원장의 예측부터 답한다
            head.insert(0, f"12개월 뒤 지금보다 오를 확률을 {L['12m']['p_up']}%, 중앙값을 {money(L['12m']['median'], cur)}로 봅니다. 1개월은 상승 확률 {L['1m']['p_up']}%입니다.")
    d = evidence.build(s)
    if deep:
        basis += [f"{x['item']}: {x['note']}" for x in d if x["state"] == "확인"][:2]
    EX = sources.load(s["ticker"]) if deep else []
    basis += [x["fact"] for x in EX if x["fact"] not in " ".join(basis)]
    gaps = [x["item"] for x in d if x["state"] != "확인"]
    return {"summary": head[0], "more": head[1:], "basis": basis, "flip": [x["flip"] for x in pick], "gaps": f"{', '.join(gaps)}은 원문을 보지 못해 이 회신의 근거로 쓰지 않았다." if gaps else "",
            "stance": "긍정적으로 읽음" if up else "조심스럽게 읽음", "sources": ["Yahoo Finance 일봉·재무제표", "AURUM 예측 원장"] + [f"{x['publisher']} {x['name']}" for x in EX], "ticker": s["ticker"]}


def answer_macro(key, expert, deep):
    j = council.macro(key)
    if not j:
        return None
    pos = j["pos"] if isinstance(j["pos"], str) else j["pos"][sum(map(ord, expert["id"])) % len(j["pos"])]
    return {"summary": f"{pos} {j['why']}", "more": [], "basis": [j["why"], f"확인할 범위: {j['do']}."], "flip": [j["flip"]], "gaps": "오늘 발표된 지표와 당국 발언 원문은 이 회신에 넣지 못했다.", "stance": "우리 종목에 닿는다" if j["mat"] else "아직 결론을 바꿀 정도는 아니다",
            "sources": ["Yahoo Finance 지수·금리·유가 일봉"]}


def answer_quant(deep):
    t = read_json(API / "track" / "summary.json") or {}
    o, hz = (t.get("backtest") or {}).get("overall") or {}, (t.get("backtest") or {}).get("by_hz") or []
    imp = read_json(API / "improve.json") or {}
    basis = [f"소급 채점 전체: 방향 적중 {o.get('hit')}%, 예상 범위에 듦 {o.get('cover')}%, 스킬 {o.get('skill')}."] + [f"{h['label']}: 적중 {h.get('hit')}%, 구간 포함 {h.get('cover')}%, 스킬 {h.get('skill')}." for h in hz if h.get("n")][: 6 if deep else 2]
    return {"summary": f"같은 산식으로 과거를 다시 채점하면 방향을 맞힌 비율은 {o.get('hit')}%, 절반 확률 범위에 실제 가격이 든 비율은 {o.get('cover')}%입니다. 예상 범위에 든 비율이 50%에 가까울수록 구간을 정직하게 잡았다는 뜻입니다.",
            "more": [f"지금 반영 중인 자체 보정은 {len(imp.get('active', []))}개, 검증 중인 후보는 {len(imp.get('watch', []))}개입니다."], "basis": basis, "flip": ["실제 원장의 만기 성적이 소급 성적과 크게 벌어지면 산식부터 다시 봅니다."],
            "gaps": "소급 산출은 실제 발행 성적이 아니다. 실제 원장은 만기가 온 예측만으로 따로 센다.", "stance": "숫자 그대로", "sources": ["AURUM 성적표(소급 산출)", "자체 개선 기록"]}


def answer_company(q, S):
    n, br = len(S), len({p["branch"] for p in S.values() if p.get("branch")})
    return {"summary": f"이 질의는 종목·거시·예측 가운데 어느 담당에게 보낼지 가려내지 못해 클라이언트팀이 회사 자료로 답합니다. 지금 직원은 {n}명, 해외 지사는 {br}곳입니다.",
            "more": ["종목 이름이나 지표 이름(예: 엔비디아 현금흐름, 금리, 적중률)을 넣어 다시 물으시면 담당 전문가에게 바로 갑니다."], "basis": [], "flip": [], "gaps": "", "stance": "", "sources": ["사내 명부"]}


def process(now=None):
    now = now or now_kst()
    out = intake.gh("issue", "list", "--label", "inquiry", "--state", "open", "--json", "number,title,body,author,createdAt", "-L", "20")
    owner = intake.REPO.split("/")[0]
    todo = [x for x in json.loads(out or "[]") if (x.get("author") or {}).get("login") == owner]
    WAIT[:], n = [], 0
    if not todo:
        return 0
    uni = read_json(COMPANY / "universe.json")
    S = {s["id"]: s for s in read_json(COMPANY / "roster.json")["staff"]}
    for it in todo:
        q = re.sub(r"\s+", " ", (intake.field(it.get("body") or "", "질문") or re.sub(r"^\[[^\]]*\]\s*", "", it.get("title") or ""))).strip()[:200]
        kind, tgt, ra, ex, head = route(q, uni, S)
        here = lambda i: attend.at_work(now, S[i])
        if kind == "stock" and not here(ex):  # 담당이 쉬는 날에는 수석이 대신 답한다
            ex = tgt["senior"]
        ra = ra if here(ra) else ex
        if not all(map(here, ("client_1", ex, head))):  # 접수도 회신도 사람이 자리에 있을 때 한다
            WAIT.append(intake.waiting(it, "질의", q))
            continue
        n += 1
        deep = bool(re.search(DEEP, q)) or len(q) >= 28
        E = S[ex]
        a = answer_stock(q, tgt, E, deep) if kind == "stock" else answer_macro(tgt, E, deep) if kind == "macro" else answer_quant(deep) if kind == "quant" else None
        a = a or answer_company(q, S)
        t = lambda k: (now.replace(second=0, microsecond=0) + __import__("datetime").timedelta(minutes=k)).isoformat(timespec="minutes")
        rec = {"id": it["number"], "q": q, "kind": {"stock": "종목", "macro": "거시", "quant": "예측·성적", "company": "회사"}[kind], "level": "보고서" if deep else "짧은 회신", "at": t(0), **a,
               "subject": tgt["name"] if kind == "stock" else council.NAME.get(tgt, "") if kind == "macro" else "",
               "expert": ex, "expert_note": who(E), "ra": ra, "head": head,
               "steps": [{"who": "client_1", "step": "접수", "at": t(0), "note": f"{S[head]['title']} 소관으로 보냈다"}, {"who": ra, "step": "기안", "at": t(1), "note": "자료를 모아 초안을 썼다"},
                         {"who": ex, "step": "검토", "at": t(2), "note": f"자기 읽기를 넣었다 ({a['stance']})" if a["stance"] else "내용을 확인했다"}, {"who": head, "step": "전결", "at": t(3), "note": coach.line(head, 6, str(it["number"]))}]}
        write_json(ROOT / f"{it['number']}.json", rec)
        md = f"**{rec['level']} · {S[ex]['title']} 검토, {S[head]['title']} 전결**\n\n{a['summary']}\n\n" + "\n".join(f"- {b}" for b in a["basis"]) + (f"\n\n생각을 바꿀 조건: {' '.join(a['flip'])}" if a["flip"] else "") + (f"\n\n{a['gaps']}" if a["gaps"] else "") + "\n\nAURUM의 회신은 AI가 만든 추정이며 투자 권유가 아닙니다."
        intake.gh("issue", "comment", str(it["number"]), "--body", md)
        intake.gh("issue", "close", str(it["number"]))
    return n


def export():
    rows = sorted((read_json(p) for p in ROOT.glob("*.json")), key=lambda r: r["at"], reverse=True) if ROOT.exists() else []
    for r in rows:
        d = read_json(ROOT / "decide" / f"{r['id']}.json")  # 담당 전문가(에이전트)의 보완 답변
        if d and d.get("answer") and "deep" not in r:
            r["deep"] = str(d["answer"])[:1500]
            write_json(ROOT / f"{r['id']}.json", r)
    write_json(API / "inquiries.json", rows[:60])
    return len(rows)
