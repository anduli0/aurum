"""스스로 찾고 고치기 (2027-01-02 오너 지시: 말하지 않아도 되게 한다).

- 찾기: 화면(tests/ui_check.mjs 가 크롬으로 직접 열어 본 결과), 수집(못 읽은 공식 발표실), 운영(실패한 단계), 자료(비었거나 오래된 사업 자료), 리포트(규칙이 대신 쓴 글)
- 고치기: 예약 실행의 에이전트가 python scripts/selfcheck.py todo 를 보고 고친다 (.claude/commands/agents-day.md 11번).
  화면 코드는 fix/ 가지에만 올리고, 관문(.github/workflows/fix.yml)이 모든 점검을 다시 통과시킨 것만 합친다
- 고쳤다고 적는 것은 다음 점검에서 정말 사라졌을 때뿐이다
기록: data/improve/found.json {"open": {표지: {kind, text, since}}, "fixed": [...]}"""
import datetime as dt
import sys

from common import API, COMPANY, DATA, now_kst, read_json, write_json

ROOT = DATA / "improve"
HOW = {"화면": "site/js, site/css 를 고쳐 fix/ 가지로 올린다", "자료": "사업 자료철(절차서 9번)", "수집": "scripts/newsroom.py 의 주소가 바뀌었는지 본다. 코드는 고치지 않고 대신 열리는 공식 주소를 보고에 적는다", "운영": "여러 번 이어지면 보고에 적는다", "리포트": "다음 판부터 기한 안에 에이전트가 쓴다(절차서 6번)"}


PAGE = {"": "빌딩", "stocks": "종목 목록", "stock": "종목", "report": "리포트", "reports": "리포트 목록", "company": "사내", "track": "성적표", "rules": "사규", "about": "소개", "org": "조직도", "world": "지구본", "status": "상태", "guide": "안내", "floor": "층"}


def page(view):
    """'#/track 종목별' → '성적표 종목별'"""
    a, _, tab = view.removeprefix("#/").partition(" ")
    return f"{PAGE.get(a.split('?')[0].split('/')[0], a)}{' ' + tab if tab else ''}"


def look(stocks, now):
    """지금 눈에 띄는 것 {표지: (갈래, 글)}"""
    import business
    import newsroom
    out = {}
    for x in (read_json(ROOT / "ui.json") or {}).get("found", []):
        out["화면|" + x["key"]] = ("화면", f"{x['dev']}에서 본 {page(x['view'])} 화면에 {x['kind']}: {x['text']}")
    for s in stocks:
        for m in (read_json(newsroom.ROOT / f"{s['ticker']}.json") or {}).get("miss", []):
            if m.get("n", 1) >= 2:  # 한 번 막힌 것은 다음에 열리기도 한다
                out[f"수집|{s['ticker']}|{m['url']}"] = ("수집", f"{s['name']}의 공식 발표 목록을 {m['n']}번 잇달아 읽지 못했다 ({m['error']})")
        for w in business.weak(s):
            out[f"자료|{s['ticker']}|{w.split(':')[0]}"] = ("자료", f"{s['name']} {w}")
    since, runs = (now - dt.timedelta(hours=6)).strftime("%Y%m%d-%H%M%S"), {}
    for p in sorted((DATA / "runs").glob("*.json"))[-16:]:
        for x in read_json(p) or [] if p.stem >= since else ():
            runs.setdefault(x["step"], []).append(x["ok"])
    for k, v in runs.items():
        if len(v) > 1 and not any(v[-2:]):  # 한 번 삐끗한 것은 세지 않는다
            out[f"운영|{k}"] = ("운영", f"'{k}' 단계가 잇달아 실패했다")
    day = (now.date() - dt.timedelta(days=3)).isoformat()
    for d in ("daily", "notes", "trends", "quant", "industry"):
        for p in (DATA / "reports" / d).glob("*.json"):
            r = read_json(p) or {}
            if r.get("date", "") >= day and next((a.get("by") for a in r.get("approval", []) if a["step"] == "기안"), None) == "rule":
                out[f"리포트|{r['id']}"] = ("리포트", f"규칙이 대신 쓴 글이 나갔다: {r['title'][:50]}")
    return out


def run(stocks, now=None):
    """찾은 것을 쌓고, 사라진 것을 고친 것으로 옮긴다. 돌려주는 것: 새로 찾은 수 + 고친 수"""
    now, old = now or now_kst(), read_json(ROOT / "found.json") or {"open": {}, "fixed": [], "fixed_n": 0}
    got, day = look(stocks, now), now.date().isoformat()
    gone = [k for k in old["open"] if k not in got]
    done = [{**old["open"][k], "fixed": day} for k in gone if old["open"][k]["kind"] != "리포트"]  # 지난 글은 고친 것이 아니라 지나간 것이다
    new = {k: {"kind": a, "text": b, "since": old["open"].get(k, {}).get("since", day)} for k, (a, b) in got.items()}
    F = {"open": new, "fixed": (done + old["fixed"])[:40], "fixed_n": old["fixed_n"] + len(done)}
    if F != old:
        write_json(ROOT / "found.json", F)
    ui = read_json(ROOT / "ui.json") or {}
    order = list(HOW)
    write_json(API / "selfcheck.json", {"ui_at": ui.get("at"), "views": ui.get("views"), "open": sorted(new.values(), key=lambda x: (order.index(x["kind"]), x["since"])), "fixed": F["fixed"][:20], "fixed_n": F["fixed_n"]})
    return len([k for k in new if k not in old["open"]]) + len(done)


if __name__ == "__main__":
    F = read_json(ROOT / "found.json") or {"open": {}}
    if sys.argv[1:] == ["todo"]:
        for k in HOW:
            L = [x for x in F["open"].values() if x["kind"] == k]
            if L:
                print(f"[{k}] {len(L)}건. {HOW[k]}")
                for x in L[:12]:
                    print("  -", x["text"], f"({x['since']}부터)")
        if not F["open"]:
            print("고칠 것 없음")
    else:
        print("바뀐 것", run(read_json(COMPANY / "universe.json")["stocks"]), "건")
