"""야간 업무. 미국 정규장은 한국 시각 밤에 열리므로 야간조와 미국 야간 데스크가 지킨다.

저녁(개장 전): 종목마다 어제 종가와 1개월 예측 구간을 놓고 점검 → 짧은 회의 → 개장 확인
새벽(장중·마감): 생각을 바꿀 조건 점검 → 마감 종가 정리 → 낮 팀에 인수인계 쪽지, CIO에게 요약
숫자는 모두 수집한 일봉과 예측 원장에서 읽는다. 그날 종가가 아직 들어오지 않은 종목은 적지 않는다. 휴장일에는 아무 일도 만들지 않는다."""
import datetime as dt

import evidence
import market
import quant
from chatter import josa
from common import is_trading_day, session_kst


def crew(S, stocks, wd):
    """그 요일 밤의 근무자와 맡은 미국 종목. 종목팀 당번은 자기 종목, 빈 종목은 야간 데스크가 나눠 맡는다."""
    on = [i for i, s in S.items() if wd in s.get("nights", [])]
    us = {s["ticker"]: s for s in stocks if s["market"] == "US"}
    own = {i: [us[t] for t in S[i]["cover"] if t in us] for i in on}
    left = [s for t, s in us.items() if not any(s in x for x in own.values())]
    desk = [i for i in on if S[i]["room"] == "night_desk"]
    for k, s in enumerate(left if desk else []):
        own[desk[k % len(desk)]].append(s)
    return {i: x for i, x in own.items() if x}, desk


def usd(v):
    return f"${v:,.2f}"


def close_line(s, session):
    """마감 정리 한 줄 (등락률, 1개월 구간 안인지). 그 거래일의 종가가 없으면 None."""
    px = market.load(s["ticker"])
    if not px or len(px["c"]) < 22 or px["d"][-1] != session.isoformat():
        return None
    c = px["c"]
    chg = (c[-1] / c[-2] - 1) * 100
    avg = sum(abs(c[k] / c[k - 1] - 1) for k in range(-21, -1)) / 20 * 100
    L = next((r for r in reversed(quant.read_ledger(s["ticker"])) if r["hz"] == "1m"), None)
    out = bool(L) and not L["lo"] <= c[-1] <= L["hi"]
    band = "" if not L else f" 1개월 절반 확률 범위 {usd(L['lo'])}~{usd(L['hi'])}{'를 벗어났습니다' if out else ' 안입니다'}."
    big = avg > 0 and abs(chg) >= 2 * avg
    return {"s": s, "chg": chg, "out": out, "big": big, "text": f"{s['name']} 종가 {usd(c[-1])} ({chg:+.1f}%).{band}" + (f" 최근 20일 평균 움직임의 {abs(chg) / avg:.1f}배입니다." if big else "")}


def run(D):
    S, stocks = D.S, D.soc.stocks
    arrive = lambda i, m: max(m, S[i].get("hours", [500])[0] + 8)
    # 새벽: 어젯밤 연 장의 뒷부분
    y = D.day - dt.timedelta(days=1)
    if is_trading_day("US", y):
        own, desk = crew(S, stocks, D.wd - 1)
        end = session_kst("US", y)[1]
        end = end.hour * 60 + end.minute
        rows = []
        for k, (i, ss) in enumerate(own.items()):
            for n, s in enumerate(ss[:2]):
                xs = evidence.insights(s)
                if xs:
                    D.add(60 + n * 100 + k * 3, "work_start", i, None, f"{s['name']}, 생각을 바꿀 조건을 장중 흐름에 대 봅니다. {xs[(k + n) % len(xs)]['flip']}", dur=30, ref=f"#/stock/{s['ticker']}", tag="장중 점검")
            D.add(end + 4 + k % 4, "work_start", i, None, "마감 종가를 원장의 구간과 맞춰 봅니다.", dur=22, tag="마감 정리")
            got = [x for x in (close_line(s, y) for s in ss) if x]
            rows += got
            for x in got:
                to = x["s"]["senior"]
                D.memo(end + 28 + k % 6, i, to, f"야간 인수인계: {x['s']['name']}", x["text"] + (" 아침 보고에서 먼저 다뤄 주십시오." if x["out"] or x["big"] else " 밤사이 따로 손댈 것은 없었습니다."), cc=[f"head_{x['s']['desk']}"] if x["out"] or x["big"] else [], att=[(f"{x['s']['name']} 예측과 시세", f"#/stock/{x['s']['ticker']}")])
                if x["out"] or x["big"]:
                    D.memo(arrive(to, end + 40), to, i, f"Re: 야간 인수인계: {x['s']['name']}", "받았습니다. 아침 보고 첫 항목으로 올리겠습니다. 들어가서 쉬세요.")
        if rows:
            lead = max(desk or own, key=lambda i: S[i]["power"])
            top, flag = max(rows, key=lambda x: abs(x["chg"])), [x["s"]["name"] for x in rows if x["out"] or x["big"]]
            up = sum(x["chg"] > 0 for x in rows)
            body = f"미국 {len(rows)}종목 가운데 {up}개가 올랐고 {sum(x['chg'] < 0 for x in rows)}개가 내렸습니다. 가장 크게 움직인 것은 {top['s']['name']}({top['chg']:+.1f}%)입니다. " + (f"아침에 먼저 볼 종목: {', '.join(flag)}." if flag else "구간을 벗어난 종목은 없습니다.")
            memo = D.memo(end + 40, lead, "cio", "야간 마감 요약", body, cc=["ce", "qh"], att=[("종목별 예측표", "#/stocks")])
            D.memo(arrive("cio", end + 50), "cio", lead, "Re: 야간 마감 요약", "확인했습니다. 과장들 요약 보고 받을 때 이 순서로 묻겠습니다." if flag else "확인했습니다. 밤새 수고했습니다.")
            for h in dict.fromkeys(f"head_{x['s']['desk']}" for x in rows if x["out"] or x["big"]):  # 해당 과장에게 그대로 전달한다
                D.memo(arrive("cio", end + 50) + 3, "cio", h, "Fw: 야간 마감 요약", "요약 보고 때 이 건부터 듣겠습니다.", fw=memo)
            D.say(end + 41, "업무", f"[야간 마감] {josa(S[lead]['title'], '이', '가')} 정리했다. {body}", [lead, "cio"])
    # 저녁: 오늘 밤 여는 장
    if is_trading_day("US", D.day):
        own, desk = crew(S, stocks, D.wd)
        if not own:
            return
        for k, (i, ss) in enumerate(own.items()):
            s = ss[0]
            px, L = market.load(s["ticker"]), next((r for r in reversed(quant.read_ledger(s["ticker"])) if r["hz"] == "1m"), None)
            if px and L:
                D.add(22 * 60 + 2 + k % 4, "work_start", i, None, f"{s['name']} 개장 전 점검. 지난 종가 {usd(px['c'][-1])}, {usd(L['lo'])} 아래나 {usd(L['hi'])} 위로 가면 바로 알립니다.", dur=8, ref=f"#/stock/{s['ticker']}", tag="개장 전 점검")
        ids = sorted(own, key=lambda i: -S[i]["power"])[:8]
        o = session_kst("US", D.day)[0]
        o = o.hour * 60 + o.minute
        if len(ids) > 2:
            D.add(22 * 60 + 15, "meeting", ids[0], "f3_meeting", "오늘 밤 볼 것부터 나눕시다.", dur=12, with_=ids[1:], title="미국 개장 전 야간 회의", kind="정기",
                  dlg=[["A", "오늘 밤 볼 것부터 나눕시다."]] + [[str(n), f"{own[i][0]['name']}, 제가 봅니다. 구간을 벗어나면 바로 말씀드리겠습니다."] for n, i in enumerate(ids[1:4])] + [["A", "좋습니다. 개장 30분은 자리를 비우지 맙시다."]])
        for k, i in enumerate(own):
            D.add(max(o, 22 * 60 + 30) + 1 + k % 3, "work_start", i, None, f"{own[i][0]['name']} 개장 흐름을 지켜봅니다.", dur=26, tag="개장 확인")
