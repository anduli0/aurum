"""사업 자료철. 사업 담당 애널리스트가 원문을 찾아 읽고 쓰는 것: 무엇으로 버는가, 기술과 제품(제약은 신약과 임상, 소비재는 신제품과 브랜드), 수요와 공급 전망, 고객 반응, 경쟁, 경영진의 추진력.
리포트는 재무만 보고 쓰지 않는다 (오너 지시 2027-01-02).

- 쓰기: 사업 담당(에이전트)이 data/sources/decide/biz/<티커>.json 에 {"by": "<티커>_biz", "thesis": "투자 포인트 한 문장", "items": [{"part", "at", "fact", "read", "name", "publisher", "url", "seen"}]}
    at 그 글이 나온 날 YYYY-MM-DD (날짜가 없고 달만 있으면 YYYY-MM). 원문에 그 날짜가 적혀 있어야 한다
    fact 원문에 있는 사실 한두 문장(내 말로, 숫자는 원문 그대로), read 그것이 이 회사의 앞날에 무엇을 뜻하는지 담당자의 판단, seen 그 페이지에 그대로 있는 낱말 2~4개(원문의 언어로)
- 출처의 결(newsroom.grade): 원문(회사·당국이 직접 낸 것) / 보도(직접 취재하거나 조사한 곳) / 옮김(남의 글을 옮긴 곳). 옮김은 받지 않는다.
  무엇으로 버는지, 기술과 제품, 경영진은 원문이 먼저다. 고객 반응과 경쟁은 거꾸로 회사 밖의 눈이 먼저다: 회사는 제 손님이 불만이라고 말하지 않는다
- 오래된 것: 반년(FRESH)이 지난 것은 같은 항목에 새것이 없을 때만 쓰고 날짜를 밝힌다. 한 해(OLDEST)가 지난 것은 받지 않는다
- 차례: python scripts/business.py todo 가 새 발표가 났거나 자료가 약한 종목부터 까닭과 함께 낸다
- 검사: 스크립트가 원문을 다시 열어 숫자와 seen 이 정말 있는지 본다. 맞지 않으면 버린다. python scripts/business.py check <티커> 로 쓰자마자 확인한다
- 쓰임: 자료철(evidence.build), 사업 담당의 일감(agents.team_task), 종목 노트의 사업 절(reports.note). 협조에서 사업 근거가 빠진 노트는 한 번 돌려보낸다(flow)"""
import datetime as dt
import hashlib
import html
import json
import re
import sys

import newsroom
import sources
from common import now_kst, read_json, write_json

DECIDE, ROOT = sources.DECIDE / "biz", sources.ROOT / "_biz"
KIND = {"health": "신약과 임상", "consumer": "신제품과 브랜드"}
OLD = 120  # 이보다 오래 전에 확인한 것은 쓰지 않는다
FRESH, OLDEST = 190, 380
OUTSIDE = ("people", "rival")  # 회사 밖의 눈이 먼저인 항목
MAX_PER_RUN = 3
FIRST = {"health": ("tech", "demand", "boss"), "consumer": ("people", "tech", "sells"), "semi": ("demand", "tech", "rival"), "bigtech": ("sells", "rival", "tech"), "growth": ("boss", "tech", "demand")}  # 이 업종에서 먼저 볼 것
LEAN = {"숫자": ("sells", 2), "최악": ("rival", 3), "새로움": ("tech", 6), "직설": ("demand", 2), "대화": ("people", 5), "근거": ("sells", 4)}  # 글 쓰는 사람의 성향: 먼저 꺼내는 것, 몇 가지나 쓰는가


def parts(s):
    return {"sells": "무엇으로 버는가", "tech": KIND.get(s["desk"], "기술과 제품"), "demand": "수요와 공급 전망", "people": "고객 반응", "rival": "경쟁", "boss": "경영진의 추진력"}


def _flat(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x)))


def dated(raw, at):
    """원문에 그 날짜가 적혀 있는가. 화면에 보이는 글과 숨은 정보(datePublished)를 모두 본다."""
    try:
        d = dt.date.fromisoformat(at if len(at) == 10 else at + "-01")
    except ValueError:
        return False
    x = re.sub(r"(\d) ?(?:st|nd|rd|th)\b", r"\1", (raw + " " + _flat(raw)).lower().replace("sept.", "sep.")).replace(",", " ").replace(".", " ")
    x = re.sub(r"\s+", " ", x)
    y, m, B, b = d.year, d.month, d.strftime("%B").lower(), d.strftime("%b").lower()
    if len(at) == 7:
        return any(s in x for s in (f"{y}-{m:02}", f"{y}/{m:02}", f"{B} {y}", f"{b} {y}", f"{y}년 {m}월"))
    n = d.day
    return any(re.search(r"(?<!\d)" + s + r"(?!\d)", x) for s in (f"{y}[-/ ]0?{m}[-/ ]0?{n}", f"{y}{m:02}{n:02}", f"(?:{B}|{b}) 0?{n} {y}", f"0?{n}[ -](?:{B}|{b})[ -]{y}", f"0?{m}/0?{n}/{y}", f"0?{n}[/ ]0?{m}[/ ]{y}", f"{y}년 {m}월 {n}일"))


def past(at, days):
    return (at if len(at) == 10 else at + "-28") < (now_kst().date() - dt.timedelta(days=days)).isoformat()


def verify(w):
    """(정리한 것, 못 받은 이유). at 이 있으면 그 날짜도 원문에서 찾는다."""
    if not isinstance(w, dict) or not all(str(w.get(k) or "").strip() for k in ("part", "fact", "read", "name", "publisher", "url")):
        return None, "형식이 맞지 않음"
    seen = [str(x).strip() for x in w.get("seen") or [] if len(str(x).strip()) >= 3][:5]
    if len(seen) < 2:
        return None, "원문에서 본 낱말(seen)이 두 개보다 적음"
    try:
        raw = sources._open_public(re.sub(r"^https://clinicaltrials\.gov/study/", "https://clinicaltrials.gov/api/v2/studies/", str(w["url"])))  # 등록처의 화면은 비어 있고 기록은 API 가 준다
        page = _flat(re.sub(r"(?s)<(script|style).*?</\1>", " ", raw))
    except Exception as e:
        return None, f"원문을 열지 못함: {str(e)[:80]}"
    miss = sources.numbers(str(w["fact"])) - sources.numbers(page)
    gone = [x for x in seen if x.lower() not in page.lower()]
    if miss or gone:
        return None, f"원문에 없음: {sorted(miss) + gone}"
    if w.get("at") and not dated(raw, str(w["at"])):
        return None, f"원문에서 날짜 {w['at']} 를 찾지 못함"
    from reports import lint
    if lint(str(w["fact"]) + str(w["read"])):
        return None, f"사규에서 쓰지 않는 표현 {lint(str(w['fact']) + str(w['read']))}"
    extra = sources.numbers(str(w["read"])) - sources.numbers(str(w["fact"]))
    if extra:
        return None, f"read 에 fact 에 없는 숫자 {sorted(extra)}"
    return shape(w), None


def shape(w):
    return {k: str(w.get(k) or "").strip()[:n] for k, n in (("part", 10), ("at", 10), ("fact", 300), ("read", 260), ("name", 80), ("publisher", 60), ("url", 400))}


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
        x, err = (None, "항목 이름이 맞지 않음") if not isinstance(w, dict) or w.get("part") not in parts(s) else (None, "나온 날(at)이 없음") if not re.fullmatch(r"20\d\d-\d\d(-\d\d)?", str(w.get("at"))) else \
            (None, "남의 글을 옮긴 곳이다. 그 글이 근거로 삼은 원문을 찾을 것") if newsroom.grade(s["ticker"], str(w.get("url"))) == "옮김" else (None, "한 해가 지난 것") if past(w["at"], OLDEST) else verify(w)
        if not x and str(err).startswith("원문") and h in seen:  # 여기서는 막혔거나 그사이 숫자가 바뀐 쪽이지만, 조사할 때 같은 검사를 통과했다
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
    """{항목: [확인한 것]} 항목마다 둘까지. 새것이 먼저고, 그다음이 그 항목에 맞는 출처다."""
    since, out = (now_kst().date() - dt.timedelta(days=OLD)).isoformat(), {}
    now_ = {_hash(w) for w in (read_json(DECIDE / f"{s['ticker']}.json") or {}).get("items") or []}  # 담당자가 뺀 것은 더 쓰지 않는다
    for x in (read_json(ROOT / f"{s['ticker']}.json") or {}).get("items", []):
        if x["h"] in now_ and x["on"] >= since and x.get("at") and not past(x["at"], OLDEST):
            out.setdefault(x["part"], []).append({**x, "fact": ko(x["fact"]), "read": ko(x["read"]), "grade": newsroom.grade(s["ticker"], x["url"]), "stale": past(x["at"], FRESH)})
    for k, L in out.items():
        L.sort(key=lambda x: x["at"], reverse=True)
        L.sort(key=lambda x: (x["stale"], (x["grade"] == "원문") == (k in OUTSIDE)))
        out[k] = [x for x in L if not x["stale"]][:2] or L[:1]
    return out


def weak(s):
    """자료가 약한 곳 [까닭]. 담당자가 무엇을 채울지 안다."""
    L, out = load(s), []
    for k, name in parts(s).items():
        X = L.get(k, [])
        if not X:
            out.append(f"{name}: 비었음")
        elif X[0]["stale"]:
            out.append(f"{name}: 반년이 지난 것뿐({X[0]['at']})")
        elif (X[0]["grade"] == "원문") == (k in OUTSIDE):
            out.append(f"{name}: 회사 말뿐이다. 회사 밖의 조사나 보도를 찾을 것" if k in OUTSIDE else f"{name}: 회사나 당국의 원문이 없다")
    return out


def todo(stocks):
    """[(티커, [약한 곳], [아직 읽지 않은 새 발표])] 먼저 조사할 차례. 새로 난 발표가 많고 자료가 약한 종목부터."""
    out = []
    for s in stocks:
        I = (read_json(ROOT / f"{s['ticker']}.json") or {}).get("items", [])
        used, last = {x["url"] for x in I}, max((x["on"] for x in I), default="")
        last = last and (dt.date.fromisoformat(last) - dt.timedelta(days=1)).isoformat()  # 조사한 날 저녁(미국 시간)에 난 발표를 놓치지 않게
        out.append((s["ticker"], weak(s), [x for x in newsroom.load(s["ticker"], last) if x["url"] not in used][:8]))
    return sorted(out, key=lambda x: -2 * len(x[1]) - min(6, len(x[2])))


UNIT = {"million": .01, "백만": .01, "billion": 10, "십억": 10, "trillion": 1e4}  # 억으로
_AMT = re.compile(r"(\d[\d,]*(?:\.\d+)?)(?:\s*(?:to|~|–|-)\s*(\d[\d,]*(?:\.\d+)?))?\s*(million|billion|trillion|백만|십억)", re.I)


def ko(x):
    """원문의 단위(million, billion)를 우리 단위로. 저장한 사실은 원문 표기 그대로 두고 보일 때만 바꾼다."""
    def one(v, u):
        v = float(v.replace(",", "")) * UNIT[u.lower()]
        return f"{v / 1e4:,.2f}".rstrip("0").rstrip(".") + "조" if v >= 1e4 else f"{v:,.1f}".removesuffix(".0") + "억" if v >= 1 else f"{v * 1e4:,.0f}만"
    return re.sub(r"(억|조|만)(달러|유로|위안|엔|파운드|대만)", r"\1 \2", _AMT.sub(lambda m: (one(m[1], m[3]) + "~" + one(m[2], m[3]) if m[2] else one(m[1], m[3])), re.sub(r"([0-9][0-9,.]*) ?(?:basis points?|bps?|베이시스포인트)", lambda m: f"{float(m[1].replace(chr(44), str())) / 100:g}%포인트", x.replace("퍼센트", "%").replace("percentage points", "%포인트"))))


_T = {}


def terms():
    """용어집 {말: (뜻, 제품인가)}. 긴 말이 먼저 걸리게 둔다. 사업 담당이 새 이름을 쓰면 여기에 더한다."""
    if "t" not in _T:
        D = {k: (str(v["d"]), v.get("k") == "제품") for k, v in (read_json(DECIDE / "_terms.json") or {}).items() if isinstance(v, dict) and v.get("d") and len(k) > 1 and not re.search(r"[\d()]", str(v["d"]))}
        _T["t"] = D
        _T["rx"] = re.compile("|".join((r"(?<![A-Za-z0-9가-힣])" + re.escape(k) + (r"(?=[은는이가을를의과와도로에, .]|[^가-힣]|$)" if re.search(r"[가-힣]$", k) else r"(?![A-Za-z0-9])")) for k in sorted(D, key=len, reverse=True))) if D else None
    return _T["t"]


def words(text, skip=()):
    """글에 나오는 용어와 뜻 {말: 뜻}. skip: 설명할 것 없는 말(그 회사 이름)."""
    D = terms()
    return {m: D[m][0] for m in dict.fromkeys(x.group(0) for x in _T["rx"].finditer(text)) if m not in skip} if D else {}


def gloss(text, seen, skip=(), limit=99):
    """처음 나오는 어려운 말 뒤에 뜻을 괄호로 단다. 약이나 칩 이름은 늘 풀고, 업계 말은 limit 개까지. seen 은 이미 푼 뜻이다."""
    D = terms()
    if not D:
        return text
    out, i, depth = [], 0, 0
    while i < len(text):
        m = _T["rx"].match(text, i) if not depth else None
        k = m and m.group(0)
        if k and D[k][0] not in seen and k not in skip and (D[k][1] or limit > 0):
            seen.add(D[k][0])
            limit -= not D[k][1]
            i = m.end()
            if text[i:i + 1] == "(" and ")" in text[i:]:  # 이미 괄호가 있으면 그 안에 잇는다
                j = text.index(")", i)
                out.append(f"{k}{text[i:j]}, {D[k][0]})")
                i = j + 1
            else:
                out.append(f"{k}({D[k][0]})")
            continue
        if k:
            out.append(k)
            i = m.end()
            continue
        depth = max(0, depth + {"(": 1, ")": -1}.get(text[i], 0))
        out.append(text[i])
        i += 1
    return "".join(out)


def point(s):
    """투자 포인트 한 문장. 사업 담당이 아직 쓰지 않았으면 None."""
    return (read_json(ROOT / f"{s['ticker']}.json") or {}).get("thesis")


def rows(s):
    """자료철에 들어가는 항목 [{item, state, note, links}]"""
    L = load(s)
    return [{"item": name, "state": "일부 확인" if L[k][0]["stale"] else "확인", "note": " ".join(f"{x['fact'].rstrip('.')}. {x['read'].rstrip('.')}." for x in L[k]), "links": [{"at": x["at"], "source": x["publisher"], "url": x["url"]} for x in L[k]]} if k in L else
            {"item": name, "state": "확인 못 함", "note": "사업 담당이 아직 원문으로 확인하지 못했다.", "links": []} for k, name in parts(s).items()]


def view(s):
    """종목 화면의 사업 분석. 처음 나오는 말에 뜻을 단다."""
    L, seen, skip = load(s), set(), (s["name"], s.get("en"))
    return [{"part": name, "items": [{**x, "fact": gloss(x["fact"], seen, skip), "read": gloss(x["read"], seen, skip)} for x in L.get(k, [])]} for k, name in parts(s).items()]


def order(s, style):
    """이 작성자가 이 회사를 쓸 때 고르는 항목과 차례. 나머지는 자료(material)로 넘어가 에이전트가 골라 쓴다."""
    lead, n = LEAN[style]
    return list(dict.fromkeys([lead, *FIRST.get(s["desk"], ()), *parts(s)]))[:n]


def section(s, n, style="새로움"):
    """노트의 사업 절과 출처. 확인한 것이 없으면 (None, [])."""
    L, src, out, P = load(s), [], [], parts(s)
    seen, skip, few = set(), (s["name"], s.get("en")), 4 if style in ("숫자", "직설") else 10  # 말수가 적은 사람도 이름은 풀어 준다. 읽는 사람은 업계 사람이 아니다
    for k in order(s, style):
        name = P[k]
        if k in L:
            bits = []
            for x in L[k]:
                src.append({"n": n + len(src), "name": x["publisher"], "what": f"{x['name']} · {x['at']}", "url": x["url"]})
                bits.append((f"({x['at'][:4]}년 {int(x['at'][5:7])}월 자료) " if x["stale"] else "") + gloss(f"{x['fact'].rstrip('.')} [{src[-1]['n']}]. {x['read'].rstrip('.')}.", seen, skip, few - sum(d in seen and not p_ for d, p_ in set(terms().values()))))
            out.append(f"**{name}.** " + " ".join(bits))
    if not out:
        return None, []
    gone = [P[k] for k in order(s, style) if k not in L]
    return "\n\n".join(out) + (f"\n\n{', '.join(gone)}에 관한 것은 아직 원문으로 확인하지 못했다." if gone else ""), src


if __name__ == "__main__":
    from common import COMPANY
    if sys.argv[1:2] == ["todo"]:
        for t, why, new in todo(read_json(COMPANY / "universe.json")["stocks"])[:int(sys.argv[2]) if len(sys.argv) > 2 else 99]:
            print(t, "|", "; ".join(why) or "자료는 충분", "| 아직 읽지 않은 발표:", len(new))
            for x in new:
                print("   ", x["at"], x["who"], x["title"], x["url"] if x["body"] else "(제목만 확인됨. 열리는 원문을 찾을 것)")
        sys.exit()
    st = next((s for s in read_json(COMPANY / "universe.json")["stocks"] if len(sys.argv) > 2 and s["ticker"] == sys.argv[2].upper()), None)
    if not st:
        sys.exit("쓰는 법: python scripts/business.py check <티커> | todo [몇 종목]")
    for name, err in check(st):
        print("못 받음:", name, "|", err)
    d = read_json(DECIDE / f"{st['ticker']}.json") or {}
    good = {(x["part"], x["fact"]): x["on"] for x in (read_json(ROOT / f"{st['ticker']}.json") or {}).get("items", [])}
    write_json(DECIDE / "_ok" / f"{st['ticker']}.json", {_hash(w): good[k] for w in d.get("items") or [] if (k := (w.get("part"), str(w.get("fact")).strip()[:300])) in good})
    print("확인된 항목:", {parts(st)[k]: len(v) for k, v in load(st).items()}, "| 약한 곳:", weak(st) or "없음")
