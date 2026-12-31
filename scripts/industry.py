"""산업 동향과 섹터 분석. 숫자로 잡히지 않는 것(보도의 어조, 무엇이 화제인지, 규제의 움직임)과 섹터의 상대 위치를 종목팀의 판단에 넣는다.

- 산업 동향 (산업 동향 분석팀): 데스크마다 최근 14일 산업 보도를 모아 어조(긍정·부정)와 주제를 센다. 기사 제목과 본문은 저장하지 않는다.
- 섹터 분석 (섹터 분석팀): 수집한 일봉으로 데스크별 20일·60일 수익률, S&P 500 대비 초과 수익, 50일 평균 위에 있는 종목 수를 계산한다.
- 둘 다 evidence.insights 와 종목 자료철로 들어가, 사업 담당이 읽고 수석에게 넘기며 리포트와 회의에서 쓰인다.
기록: data/raw/industry/<데스크>.json (하루 한 번), 사이트 api/industry.json"""
import datetime as dt
import email.utils
import time

import feeds
import market
from chatter import josa
from common import API, COMPANY, DATA, KST, now_kst, read_json, write_json

ROOT = DATA / "raw" / "industry"
QUERY = {"bigtech": ("big tech platform antitrust OR cloud OR advertising industry", "빅테크·플랫폼"), "semi": ("semiconductor industry", "반도체"), "growth": ("artificial intelligence industry OR electric vehicle industry OR space industry", "신성장(AI·전기차·우주)"),
         "consumer": ("retail industry OR luxury goods industry consumer spending", "소비재·럭셔리"), "health": ("pharmaceutical industry drug pricing OR FDA approval", "헬스케어")}


def collect():
    """하루가 지난 데스크부터 산업 보도를 다시 센다."""
    now, ok = now_kst(), []
    for desk, (q, name) in QUERY.items():
        old = read_json(ROOT / f"{desk}.json")
        if old and old["at"] > (now - dt.timedelta(hours=20)).isoformat(timespec="minutes"):
            continue
        try:
            n = pos = neg = 0
            cnt, src = {}, {}
            for it in feeds._rss(q, "14d").iter("item"):
                title = (it.findtext("title") or "").rsplit(" - ", 1)[0]
                tp, tone = feeds.classify(title)
                n += 1
                pos += tone > 0
                neg += tone < 0
                for t in tp:
                    cnt[t] = cnt.get(t, 0) + 1
                s_ = it.findtext("source") or ""
                src[s_] = src.get(s_, 0) + 1
            top = sorted((t for t in cnt if t != "기타"), key=lambda t: -cnt[t])[:3]
            write_json(ROOT / f"{desk}.json", {"at": now.isoformat(timespec="minutes"), "desk": desk, "name": name, "n": n, "pos": int(pos), "neg": int(neg),
                                               "topics": [{"topic": t, "n": cnt[t], "share": round(cnt[t] / n * 100)} for t in top] if n else [], "outlets": len(src),
                                               "prev": {k: old[k] for k in ("at", "n", "pos", "neg")} if old else None})
            ok.append(desk)
        except Exception:  # 보도를 못 받으면 전 것을 그대로 둔다
            continue
        time.sleep(2)
    return {"ok": ok}


def trend(desk):
    """그 산업의 보도 흐름. 없으면 None. {fact, up, down, flip}"""
    d = read_json(ROOT / f"{desk}.json")
    if not d or d["n"] < 5:
        return None
    net = (d["pos"] - d["neg"]) / d["n"] * 100
    top = d["topics"][0] if d["topics"] else None
    fact = (f"최근 14일 {d['name']} 산업 보도 {d['n']}건 가운데 어조가 밝은 것은 {d['pos']}건, 어두운 것은 {d['neg']}건입니다."
            + (f" 가장 많이 다뤄진 주제는 {josa(top['topic'], '으로', '로')}, 전체의 {top['share']}%입니다." if top else ""))
    mood = "밝은 쪽" if net > 8 else "어두운 쪽" if net < -8 else "어느 쪽으로도 기울지 않은 상태"
    return {"key": "ind", "lens": "growth", "q": f"{d['name']} 산업의 요즘 분위기는 숫자에 아직 안 잡힌 것이 있습니까?", "fact": fact,
            "up": f"산업 보도는 {mood}입니다. 숫자가 따라오기 전에 분위기가 먼저 움직이는 경우가 많아, 이 흐름을 본문에 한 줄 넣겠습니다.",
            "down": f"산업 보도는 {mood}입니다. 다만 보도량은 관심의 크기일 뿐이라, 실적에서 확인되기 전에는 판단을 옮기지 않겠습니다.",
            "flip": f"어두운 보도가 밝은 보도의 두 배를 넘거나({d['neg']}건 → {max(d['pos'] * 2, d['neg'] + 1)}건), {top['topic'] if top else '규제'} 주제의 비중이 절반을 넘으면 산업 쪽 가정을 다시 보겠습니다.",
            "net": net, "at": d["at"]}


def sector(stocks):
    """데스크별 상대 위치 (실제 일봉). [{desk, name, r20, r60, ex20, above, n, rank}] 20일 초과 수익이 큰 순서"""
    spx = feeds.macro("SPX")
    c0 = [x for x in (spx or {}).get("c", []) if x]
    s20 = (c0[-1] / c0[-21] - 1) * 100 if len(c0) > 21 else 0
    by, names = {}, {d["id"]: d["name"] for d in read_json(COMPANY / "universe.json")["desks"]}
    for s in stocks:
        px = market.load(s["ticker"])
        c = (px or {}).get("c") or []
        if len(c) < 61:
            continue
        by.setdefault(s["desk"], []).append(((c[-1] / c[-21] - 1) * 100, (c[-1] / c[-61] - 1) * 100, c[-1] > sum(c[-50:]) / 50))
    out = [{"desk": k, "name": names.get(k, k), "r20": round(sum(x[0] for x in v) / len(v), 1), "r60": round(sum(x[1] for x in v) / len(v), 1), "ex20": round(sum(x[0] for x in v) / len(v) - s20, 1),
            "above": sum(x[2] for x in v), "n": len(v)} for k, v in by.items()]
    out.sort(key=lambda x: -x["ex20"])
    for k, x in enumerate(out):
        x["rank"] = k + 1
    return out


def place(s, stocks):
    """이 종목이 속한 섹터의 위치. {fact, up, down, flip}"""
    R = sector(stocks)
    x = next((r for r in R if r["desk"] == s["desk"]), None)
    if not x or len(R) < 2:
        return None
    fact = f"{x['name']} 섹터는 20거래일 동안 평균 {x['r20']:+.1f}% 움직여 S&P 500보다 {abs(x['ex20']):.1f}%p {'앞섰습니다' if x['ex20'] > 0 else '뒤졌습니다'}. 다섯 섹터 가운데 {x['rank']}번째이고, {x['n']}종목 중 {x['above']}종목이 50일 평균 위에 있습니다."
    return {"key": "sec", "lens": "growth", "q": f"{s['name']}의 움직임은 종목의 이유입니까, 섹터의 이유입니까?", "fact": fact,
            "up": "섹터가 받쳐 주는 흐름이라 종목만의 이유로 과하게 읽지 않겠습니다. 섹터가 꺾이지 않는 한 방향은 유지합니다." if x["ex20"] > 0 else "섹터가 뒤처진 가운데 나온 숫자라, 종목이 버티는 힘을 따로 봐야 합니다.",
            "down": "섹터 전체가 오른 몫을 빼고 나면 종목의 몫은 작습니다. 섹터가 식으면 같이 식을 수 있습니다." if x["ex20"] > 0 else "섹터에서 돈이 빠지는 구간입니다. 종목이 좋아도 한동안은 눌릴 수 있습니다.",
            "flip": f"{x['name']} 섹터의 초과 수익이 {'0 아래로 내려가면' if x['ex20'] > 0 else '0 위로 올라오면'} 이 읽기를 바꾸겠습니다."}


def export(stocks):
    R = sector(stocks)
    T = {d: (lambda t: t and {k: t[k] for k in ("fact", "net", "at")})(trend(d)) for d in QUERY}
    write_json(API / "industry.json", {"at": now_kst().isoformat(timespec="minutes"), "sectors": R, "trends": T})
    return len(R)
