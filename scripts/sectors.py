"""산업 연구. 우리가 맡은 회사만 보지 않고 산업 전체를 본다: 시중의 개발 현황, 될 가능성, 비슷한 과거, 시장의 반응, 규제, 다음에 확인할 것 (오너 지시 2027-01-02).

- 쓰기: 산업 동향 분석팀의 담당(에이전트)이 주제를 스스로 정하고 원문을 찾아 읽어 data/sources/decide/industry/<데스크>.json 에 쓴다
    {"by": "industry_desk_f5", "topic": "이번 연구의 물음 한 문장", "claim": "찾은 답 한 문장(리포트 제목이 된다, 숫자 없이)", "pics": ["사진을 찾을 영어 낱말"],
     "items": [{"part", "at", "fact", "read", "name", "publisher", "url", "seen"}]}   형식과 검사는 business.py 와 같다
    part: now 지금 벌어지는 일, odds 얼마나 될 법한가(성공 확률, 기저율), past 비슷한 과거와 그 결말, market 시장의 반응, rule 규제와 정책, next 무엇을 언제 확인하나
- 재기: 헬스케어는 미국 임상시험 등록처에서 회사를 가리지 않고 병마다 3상이 몇 건이고 몇 건이 멈췄는지를 스크립트가 센다(pipeline)
- 쓰임: 산업 리포트(한 주에 산업마다 한 편), 종목팀의 자료(flow._material). 산업 팀은 종목팀의 판단을, 종목팀은 산업 팀의 연구를 서로 읽는다
python scripts/sectors.py check <데스크> | todo"""
import datetime as dt
import json
import sys
import urllib.parse

import business
import newsroom
import sources
from chatter import josa
from common import COMPANY, now_kst, read_json, write_json

DECIDE, ROOT = sources.DECIDE / "industry", sources.ROOT / "_industry"
PARTS = {"now": "지금 벌어지는 일", "odds": "얼마나 될 법한가", "past": "비슷한 과거와 그 결말", "market": "시장의 반응", "rule": "규제와 정책", "next": "무엇을 언제 확인하나"}
AGELESS = ("odds", "past")  # 과거 사례와 기저율은 오래된 것이 오히려 증거다
DAY = {"bigtech": 0, "semi": 1, "growth": 2, "consumer": 3, "health": 4}  # 산업마다 리포트를 내는 요일
WHO = {"bigtech": "industry_desk_f1", "semi": "industry_desk_f2", "growth": "industry_desk_f3", "consumer": "industry_desk_f4", "health": "industry_desk_f5"}
FIELD = {"비만": "obesity", "당뇨": "diabetes", "알츠하이머": "alzheimer disease", "유방암": "breast cancer", "폐암": "lung cancer", "다발골수종": "multiple myeloma", "심부전": "heart failure", "우울증": "depression"}


def pipeline():
    """병마다 지금 도는 3상, 마친 3상, 중간에 멈춘 3상의 수 {병: [모집 중, 완료, 중단]}. 회사를 가리지 않은 전 세계 등록 건수다. 한 주에 한 번 센다."""
    p = ROOT / "_pipeline.json"
    d = read_json(p)
    if d and d["at"] > (now_kst() - dt.timedelta(days=7)).isoformat():
        return d["v"]
    v = {}
    for ko, en in FIELD.items():
        n = []
        for st in ("RECRUITING", "COMPLETED", "TERMINATED"):
            q = urllib.parse.urlencode({"query.cond": en, "filter.advanced": "AREA[Phase]PHASE3", "filter.overallStatus": st, "countTotal": "true", "pageSize": 1, "fields": "NCTId"})
            n.append(json.loads(sources.get("https://clinicaltrials.gov/api/v2/studies?" + q))["totalCount"])
        v[ko] = n
    write_json(p, {"at": now_kst().isoformat(timespec="minutes"), "v": v})
    return v


def check(desk):
    """새로 쓴 것을 원문과 대조해 쌓는다. 돌려주는 것: 못 받은 것 [(항목, 이유)]"""
    d, p = read_json(DECIDE / f"{desk}.json") or {}, ROOT / f"{desk}.json"
    old, ok = read_json(p) or {"items": [], "done": []}, read_json(DECIDE / "_ok" / f"{desk}.json") or {}
    bad, new = [], []
    for w in (d.get("items") or [])[:16]:
        h = business._hash(w)
        if h in old["done"]:
            continue
        x, err = (None, "항목 이름이 맞지 않음") if not isinstance(w, dict) or w.get("part") not in PARTS else (None, "나온 날(at)이 없음") if not w.get("at") else (None, "남의 글을 옮긴 곳") if newsroom.grade("", str(w.get("url"))) == "옮김" else \
            (None, "한 해가 지난 것") if w["part"] not in AGELESS and business.past(w["at"], business.OLDEST) else business.verify(w)
        if not x and str(err).startswith("원문") and h in ok:
            x = business.shape(w)
        if x:
            new.append({**x, "h": h, "on": ok.get(h) or now_kst().date().isoformat()})
        else:
            bad.append((str(w.get("name") if isinstance(w, dict) else w)[:60], err))
        if x or not str(err).startswith("원문을 열지"):
            old["done"] = (old["done"] + [h])[-80:]
    if new or bad:
        import pictures
        pics = old.get("pics") or []
        try:
            pics = [{"q": q, "line": pictures.line(x)} for q in (d.get("pics") or [])[:3] for x in pictures.find(q, 2)]
        except Exception:  # 사진은 없어도 된다
            pass
        write_json(p, {"items": (new + old["items"])[:60], "done": old["done"], "bad": bad, "pics": pics})
    return bad


def collect():
    n = sum(bool((read_json(DECIDE / f"{k}.json") or {}).get("items")) and any(business._hash(w) not in (read_json(ROOT / f"{k}.json") or {"done": []})["done"] for w in read_json(DECIDE / f"{k}.json")["items"]) and len(check(k)) >= 0 for k in DAY)
    pipeline()
    return n


def load(desk):
    """{항목: [확인한 것]} 담당자의 파일에 지금 있는 것만."""
    d, out = read_json(DECIDE / f"{desk}.json") or {}, {}
    now_ = {business._hash(w) for w in d.get("items") or []}
    for x in (read_json(ROOT / f"{desk}.json") or {}).get("items", []):
        if x["h"] in now_:
            out.setdefault(x["part"], []).append({**x, "fact": business.ko(x["fact"]), "read": business.ko(x["read"])})
    return {k: sorted(out[k], key=lambda x: x["at"], reverse=k not in AGELESS)[:3] for k in PARTS if k in out}


def asked(d):
    """연구의 물음. 물음표로 끝나면 그대로, 아니면 마침표로 맺는다."""
    x = str(d.get("topic") or "").strip()
    return x if x.endswith("?") else x.rstrip(".") + "."


def brief(desk):
    """종목팀에 넘기는 산업 연구 한 문단. 없으면 None"""
    L, d = load(desk), read_json(DECIDE / f"{desk}.json") or {}
    if not L:
        return None
    return f"산업 동향 분석팀이 이번에 본 물음은 이것이다: {asked(d)} " + " ".join(f"{PARTS[k]}: {v[0]['fact'].rstrip('.')}. {v[0]['read'].rstrip('.')}." for k, v in L.items())


def report(desk, stocks, day, S):
    """산업 리포트 한 편의 자료를 담당자에게 넘긴다. 이번 주에 새로 쓴 연구가 없으면 내지 않는다."""
    import house
    import reports
    who, L, d = WHO[desk], load(desk), read_json(DECIDE / f"{desk}.json") or {}
    if who not in S or not DAY[desk] <= day.weekday() < 5 or sum(map(len, L.values())) < 5 or S[who].get("joined", "") >= day.isoformat():
        return None
    last = max((p.stem[9:19] for k in ("industry", "_flow") for p in (sources.DATA / "reports" / k).glob(f"industry-*-{desk}.json")), default="")
    if last >= (day - dt.timedelta(days=day.weekday())).isoformat():  # 이번 주 것을 이미 냈다. 차례인 날에 못 냈으면 그 주 안에 낸다
        return None
    if last and max(x["on"] for v in L.values() for x in v) <= last:  # 지난 리포트 뒤로 새로 본 것이 없다
        return None
    name = next(x["name"] for x in read_json(COMPANY / "universe.json")["desks"] if x["id"] == desk)
    src, out, seen = [], [], set()
    for k, v in L.items():
        bits = []
        for x in v:
            src.append({"n": len(src) + 1, "name": x["publisher"], "what": f"{x['name']} · {x['at']}", "url": x["url"]})
            bits.append(business.gloss(f"{x['fact'].rstrip('.')} [{len(src)}]. {x['read'].rstrip('.')}.", seen))
        out.append(f"## {PARTS[k]}\n" + "\n\n".join(bits))
    if desk == "health" and read_json(ROOT / "_pipeline.json"):
        P = pipeline()
        n = len(src) + 1
        src.append({"n": n, "name": "ClinicalTrials.gov", "what": "병마다 등록된 3상의 수", "url": "https://clinicaltrials.gov/"})
        stop = {k: round(c / (b + c) * 100) for k, (a, b, c) in P.items() if b + c}
        hi, lo = max(stop, key=stop.get), min(stop, key=stop.get)
        out.insert(1, f"## 숫자로 보는 개발 현황\n회사를 가리지 않고 미국 등록처에 오른 3상(약이 듣는지 많은 환자로 확인하는 마지막 시험)을 세었다 [{n}].\n\n| 병 | 모집 중 | 마친 것 | 중간에 멈춘 것 |\n| --- | --- | --- | --- |\n"
                   + "\n".join(f"| {k} | {a}건 | {b}건 | {c}건 |" for k, (a, b, c) in P.items()) + f"\n\n끝난 3상(마친 것과 멈춘 것) 가운데 중간에 멈춘 몫은 {josa(hi, '이', '가')} {stop[hi]}%로 가장 높고 {josa(lo, '이', '가')} {stop[lo]}%로 가장 낮다 [{n}]. 마쳤다는 것은 시험을 끝냈다는 뜻이지 성공했다는 뜻이 아니다.")
    mine = [s for s in stocks if s["desk"] == desk]
    link = [f"- {s['name']}({s['ticker']}): {business.point(s)}" for s in mine if business.point(s)]
    if link:
        out.append("## 우리가 맡은 회사에 뜻하는 것\n종목팀이 지금 보는 투자 포인트다. 위의 흐름이 이 판단을 돕는지 거스르는지 견주어 읽는다.\n" + "\n".join(link))
    title = str(d.get("claim") or d.get("topic") or f"{name} 산업의 흐름").strip().rstrip(".")
    body = f"핵심 요약: {asked(d)} {title}.\n\n" + "\n\n".join(out) + "\n\n## 출처\n"
    return reports.publish(f"industry-{day.isoformat()}-{desk}", "industry", f"산업 리포트 · {name}", title, who, body, src, [s["ticker"] for s in mine], [], "industry_head" if "industry_head" in S and S["industry_head"].get("joined", "") <= day.isoformat() else "cio", extra={"pics": (read_json(ROOT / f"{desk}.json") or {}).get("pics") or []},
                           reviewer="industry_desk_f0" if "industry_desk_f0" in S else None,
                           facts=[["한두 회사의 이야기를 산업 전체의 이야기로 넓힌 것은 아닙니까?", "이 글의 근거는 여러 회사와 기관의 자료이고, 회사를 가리지 않고 센 통계를 함께 보았다.", "여러 회사와 기관"],
                                  ["과거에 비슷한 기대가 어떻게 끝났는지 적었습니까?", "비슷한 과거와 그 결말을 따로 한 절로 적었다.", "과거"]])


def write_all(stocks, day):
    S = {s["id"]: s for s in (read_json(COMPANY / "roster.json") or {"staff": []})["staff"]}
    return [r for r in (report(k, stocks, day, S) for k in DAY) if r]


def todo():
    """[(데스크, 담당, 까닭)] 이번 주 차례가 가까운 산업부터."""
    now, out = now_kst().date(), []
    for k, wd in DAY.items():
        L = load(k)
        on = max((x["on"] for v in L.values() for x in v), default="")
        gone = [PARTS[p] for p in PARTS if p not in L]
        age = (now - dt.date.fromisoformat(on)).days if on else 99
        if age >= 5 or gone:
            out.append(((wd - now.weekday()) % 7 or 7, k, WHO[k], (f"새로 본 지 {age}일" if on else "아직 연구한 것이 없음") + (f", 빈 항목: {', '.join(gone)}" if gone else "")))
    return [x[1:] for x in sorted(out)]


if __name__ == "__main__":
    if sys.argv[1:2] == ["todo"]:
        for k, who, why in todo():
            print(k, "|", who, "|", why)
    elif len(sys.argv) > 2 and sys.argv[1] == "check" and sys.argv[2] in DAY:
        k = sys.argv[2]
        for n, e in check(k):
            print("못 받음:", n, "|", e)
        good = {x["h"]: x["on"] for x in (read_json(ROOT / f"{k}.json") or {}).get("items", [])}
        write_json(DECIDE / "_ok" / f"{k}.json", {h: good[h] for w in (read_json(DECIDE / f"{k}.json") or {}).get("items") or [] if (h := business._hash(w)) in good})
        print("확인된 항목:", {PARTS[p]: len(v) for p, v in load(k).items()}, "| 빈 항목:", [PARTS[p] for p in PARTS if p not in load(k)] or "없음")
    else:
        sys.exit("쓰는 법: python scripts/sectors.py check <bigtech|semi|growth|consumer|health> | todo")
