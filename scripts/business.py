"""사업 자료철. 사업 담당 애널리스트가 원문을 찾아 읽고 쓰는 것: 무엇으로 버는가, 기술과 제품(제약은 신약과 임상, 소비재는 신제품과 브랜드), 수요와 공급 전망, 고객 반응, 경쟁, 경영진의 추진력.
리포트는 재무만 보고 쓰지 않는다 (오너 지시 2027-01-02).

- 쓰기: 사업 담당(에이전트)이 data/sources/decide/biz/<티커>.json 에 {"by": "<티커>_biz", "thesis": "투자 포인트 한 문장", "items": [{"part", "fact", "read", "name", "publisher", "url", "seen"}]}
    fact 원문에 있는 사실 한두 문장(내 말로, 숫자는 원문 그대로), read 그것이 이 회사의 앞날에 무엇을 뜻하는지 담당자의 판단, seen 그 페이지에 그대로 있는 낱말 2~4개(원문의 언어로)
- 검사: 스크립트가 원문을 다시 열어 숫자와 seen 이 정말 있는지 본다. 맞지 않으면 버린다. python scripts/business.py check <티커> 로 쓰자마자 확인한다
- 쓰임: 자료철(evidence.build), 사업 담당의 일감(agents.team_task), 종목 노트의 사업 절(reports.note). 협조에서 사업 근거가 빠진 노트는 한 번 돌려보낸다(flow)"""
import datetime as dt
import hashlib
import html
import json
import re
import sys

import sources
from common import now_kst, read_json, write_json

DECIDE, ROOT = sources.DECIDE / "biz", sources.ROOT / "_biz"
KIND = {"health": "신약과 임상", "consumer": "신제품과 브랜드"}
OLD = 120  # 이보다 오래 전에 확인한 것은 쓰지 않는다
MAX_PER_RUN = 3
FIRST = {"health": ("tech", "demand", "boss"), "consumer": ("people", "tech", "sells"), "semi": ("demand", "tech", "rival"), "bigtech": ("sells", "rival", "tech"), "growth": ("boss", "tech", "demand")}  # 이 업종에서 먼저 볼 것
LEAN = {"숫자": ("sells", 2), "최악": ("rival", 3), "새로움": ("tech", 6), "직설": ("demand", 2), "대화": ("people", 5), "근거": ("sells", 4)}  # 글 쓰는 사람의 성향: 먼저 꺼내는 것, 몇 가지나 쓰는가


def parts(s):
    return {"sells": "무엇으로 버는가", "tech": KIND.get(s["desk"], "기술과 제품"), "demand": "수요와 공급 전망", "people": "고객 반응", "rival": "경쟁", "boss": "경영진의 추진력"}


def verify(w):
    """(정리한 것, 못 받은 이유)"""
    if not isinstance(w, dict) or not all(str(w.get(k) or "").strip() for k in ("part", "fact", "read", "name", "publisher", "url")):
        return None, "형식이 맞지 않음"
    seen = [str(x).strip() for x in w.get("seen") or [] if len(str(x).strip()) >= 3][:5]
    if len(seen) < 2:
        return None, "원문에서 본 낱말(seen)이 두 개보다 적음"
    try:
        page = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", sources._open_public(str(w["url"]))))))
    except Exception as e:
        return None, f"원문을 열지 못함: {str(e)[:80]}"
    miss = sources.numbers(str(w["fact"])) - sources.numbers(page)
    gone = [x for x in seen if x.lower() not in page.lower()]
    if miss or gone:
        return None, f"원문에 없음: {sorted(miss) + gone}"
    from reports import lint
    if lint(str(w["fact"]) + str(w["read"])):
        return None, f"사규에서 쓰지 않는 표현 {lint(str(w['fact']) + str(w['read']))}"
    extra = sources.numbers(str(w["read"])) - sources.numbers(str(w["fact"]))
    if extra:
        return None, f"read 에 fact 에 없는 숫자 {sorted(extra)}"
    return shape(w), None


def shape(w):
    return {k: str(w[k]).strip()[:n] for k, n in (("part", 10), ("fact", 300), ("read", 260), ("name", 80), ("publisher", 60), ("url", 400))}


def thesis(d):
    """사업 절의 제목이 되는 한 문장. 숫자는 쓰지 않는다 (본문의 각주가 숫자를 맡는다)."""
    x = str(d.get("thesis") or "").strip().rstrip(".")
    return x if 8 <= len(x) <= 60 and not sources.numbers(x) else None


def _hash(w):
    return hashlib.sha256(json.dumps(w, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]


def check(s):
    """쓴 것을 원문과 대조해 통과한 것만 쌓는다. 이미 본 것은 다시 열지 않는다. 돌려주는 것: [(항목, 이유)] 못 받은 것."""
    d, p = read_json(DECIDE / f"{s['ticker']}.json") or {}, ROOT / f"{s['ticker']}.json"
    old = read_json(p) or {"items": [], "done": []}
    seen = read_json(DECIDE / "_ok" / f"{s['ticker']}.json") or {}  # {표지: 조사할 때 원문 대조를 통과한 날}
    bad, new, now_ = [], [], {_hash(w) for w in d.get("items") or []}  # 같은 출처의 다른 사실은 함께 둔다. 고쳐 쓴 것만 바뀐다
    for w in (d.get("items") or [])[:14]:
        h = _hash(w)
        if h in old["done"]:
            continue
        x, err = verify(w) if isinstance(w, dict) and w.get("part") in parts(s) else (None, "항목 이름이 맞지 않음")
        if not x and str(err).startswith("원문을 열지") and h in seen:  # 여기서는 막힌 곳이지만 조사할 때 같은 검사를 통과했다
            x = shape(w)
        if x:
            new.append({**x, "by": d.get("by") or s["team"][2], "on": seen.get(h) or now_kst().date().isoformat(), "h": h})
        else:
            bad.append((str(w.get("name") if isinstance(w, dict) else w)[:60], err))
        if x or not str(err).startswith("원문을 열지"):  # 잠깐 열리지 않은 것은 다음에 다시 본다
            old["done"] = (old["done"] + [h])[-60:]
    if new or bad:
        write_json(p, {"items": (new + [x for x in old["items"] if x.get("h") in now_ or (x["part"], x["url"]) not in {(n["part"], n["url"]) for n in new}])[:40], "done": old["done"], "bad": bad, "thesis": thesis(d) or old.get("thesis")})
    elif thesis(d) and thesis(d) != old.get("thesis"):
        write_json(p, {**old, "thesis": thesis(d)})
    return bad


def collect(stocks):
    """새로 쓴 것이 있는 종목만, 한 번에 조금씩."""
    wait = [s for s in stocks if any(_hash(w) not in (read_json(ROOT / f"{s['ticker']}.json") or {"done": []})["done"] for w in (read_json(DECIDE / f"{s['ticker']}.json") or {}).get("items") or [])]
    for s in wait[:MAX_PER_RUN]:
        check(s)
    return len(wait[:MAX_PER_RUN])


def load(s):
    """{항목: [확인한 것]} 항목마다 새로 확인한 둘까지."""
    since, out = (now_kst().date() - dt.timedelta(days=OLD)).isoformat(), {}
    for x in (read_json(ROOT / f"{s['ticker']}.json") or {}).get("items", []):
        if x["on"] >= since and len(out.setdefault(x["part"], [])) < 2:
            out[x["part"]].append({**x, "fact": ko(x["fact"]), "read": ko(x["read"])})
    return out


UNIT = {"million": .01, "백만": .01, "billion": 10, "십억": 10, "trillion": 1e4}  # 억으로
_AMT = re.compile(r"(\d[\d,]*(?:\.\d+)?)(?:\s*(?:to|~|–|-)\s*(\d[\d,]*(?:\.\d+)?))?\s*(million|billion|trillion|백만|십억)")


def ko(x):
    """원문의 단위(million, billion)를 우리 단위로. 저장한 사실은 원문 표기 그대로 두고 보일 때만 바꾼다."""
    def one(v, u):
        v = float(v.replace(",", "")) * UNIT[u]
        return f"{v / 1e4:,.2f}".rstrip("0").rstrip(".") + "조" if v >= 1e4 else f"{v:,.1f}".removesuffix(".0") + "억" if v >= 1 else f"{v * 1e4:,.0f}만"
    return re.sub(r"(억|조|만)(달러|유로|위안|엔|파운드|대만)", r"\1 \2", _AMT.sub(lambda m: (one(m[1], m[3]) + "~" + one(m[2], m[3]) if m[2] else one(m[1], m[3])), x.replace("퍼센트", "%")))


def point(s):
    """투자 포인트 한 문장. 사업 담당이 아직 쓰지 않았으면 None."""
    return (read_json(ROOT / f"{s['ticker']}.json") or {}).get("thesis")


def rows(s):
    """자료철에 들어가는 항목 [{item, state, note, links}]"""
    L = load(s)
    return [{"item": name, "state": "확인", "note": " ".join(f"{x['fact'].rstrip('.')}. {x['read'].rstrip('.')}." for x in L[k]), "links": [{"at": x["on"], "source": x["publisher"], "url": x["url"]} for x in L[k]]} if k in L else
            {"item": name, "state": "확인 못 함", "note": "사업 담당이 아직 원문으로 확인하지 못했다.", "links": []} for k, name in parts(s).items()]


def order(s, style):
    """이 작성자가 이 회사를 쓸 때 고르는 항목과 차례. 나머지는 자료(material)로 넘어가 에이전트가 골라 쓴다."""
    lead, n = LEAN[style]
    return list(dict.fromkeys([lead, *FIRST.get(s["desk"], ()), *parts(s)]))[:n]


def section(s, n, style="새로움"):
    """노트의 사업 절과 출처. 확인한 것이 없으면 (None, [])."""
    L, src, out, P = load(s), [], [], parts(s)
    for k in order(s, style):
        name = P[k]
        if k in L:
            bits = []
            for x in L[k]:
                src.append({"n": n + len(src), "name": x["publisher"], "what": x["name"], "url": x["url"]})
                bits.append(f"{x['fact'].rstrip('.')} [{src[-1]['n']}]. {x['read'].rstrip('.')}.")
            out.append(f"**{name}.** " + " ".join(bits))
    if not out:
        return None, []
    gone = [P[k] for k in order(s, style) if k not in L]
    return "\n\n".join(out) + (f"\n\n{', '.join(gone)}에 관한 것은 아직 원문으로 확인하지 못했다." if gone else ""), src


if __name__ == "__main__":
    from common import COMPANY
    st = next((s for s in read_json(COMPANY / "universe.json")["stocks"] if len(sys.argv) > 2 and s["ticker"] == sys.argv[2].upper()), None)
    if not st:
        sys.exit("쓰는 법: python scripts/business.py check <티커>")
    for name, err in check(st):
        print("못 받음:", name, "|", err)
    d = read_json(DECIDE / f"{st['ticker']}.json") or {}
    good = {(x["part"], x["fact"]): x["on"] for x in (read_json(ROOT / f"{st['ticker']}.json") or {}).get("items", [])}
    write_json(DECIDE / "_ok" / f"{st['ticker']}.json", {_hash(w): good[k] for w in d.get("items") or [] if (k := (w.get("part"), str(w.get("fact")).strip()[:300])) in good})
    print("확인된 항목:", {parts(st)[k]: len(v) for k, v in load(st).items()}, "| 빈 항목:", [v for k, v in parts(st).items() if k not in load(st)])
