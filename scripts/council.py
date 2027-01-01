"""회의 대본. 참석자는 자기 담당의 실제 자료로 판단, 이유, 틀렸다고 볼 조건을 말하고, 반론과 답을 거쳐 결정과 할 일로 끝난다.
수치는 모두 수집 시세, 예측 원장, 소급 성적, 사내 상태에서 읽는다. 에이전트가 판단과 이유를 직접 쓴 사람은 그 말을 그대로 쓴다."""
import re
import math

import evidence
import feeds
import market
import quant
from chatter import josa
from common import API, DATA, read_json, rng

NAME = {"US10Y": "미국 10년 금리", "DXY": "달러지수", "SPX": "S&P 500", "VIX": "VIX", "SOX": "반도체지수", "WTI": "WTI 유가", "BRENT": "브렌트유", "GAS": "천연가스", "GOLD": "금 가격", "SILVER": "은 가격", "BTC": "비트코인", "ETH": "이더리움", "SOL": "솔라나", "KRW": "원/달러 환율"}
MOVE = {"US10Y": .15, "VIX": 15, "BTC": 10, "ETH": 12, "SOL": 15, "SILVER": 6}  # 20거래일 변화가 이만큼이면 '움직였다'고 본다 (금리는 %p, 나머지는 %)
MACRO = {"거시 Risk": "VIX", "FED": "US10Y", "외환": "DXY", "지수": "SPX", "선물": "VIX", "섹터·산업": "SOX", "주식·밸류에이션": "SPX", "부동산": "US10Y", "배당": "US10Y", "펀드": "SPX", "인수·합병": "US10Y", "지표통계": "US10Y"}
CITY = {"LON": "BRENT", "SIN": "BRENT", "PAR": "DXY", "NYC": "SPX", "FRA": "DXY", "HCM": "KRW", "SHA": "SOX", "TYO": "SOX", "HKG": "SPX", "MUM": "GOLD", "DXB": "WTI", "MOW": "GAS", "SFO": "SOX"}
LAB = {"0": "track", "1": "SOX", "2": "US10Y", "3": "SPX", "4": "gate", "5": "DXY", "6": "voice", "7": "VIX", "8": "track"}
MEAN = {  # 오르면 / 내리면 / 그대로면 우리 종목에 무엇을 뜻하는지
    "US10Y": ("먼 미래 이익을 보고 사는 성장주에는 부담입니다", "성장주 할인율 부담이 덜어집니다", "할인율 쪽에서 새로 반영할 것이 없습니다"),
    "DXY": ("해외 매출이 큰 빅테크의 환산 이익이 줄어드는 쪽입니다", "해외 매출의 환산 이익에는 유리합니다", "환산 이익을 다시 계산할 정도는 아닙니다"),
    "SPX": ("종목이 오른 이유와 시장이 오른 이유를 나눠 써야 합니다", "종목 탓으로 읽히지 않게 시장 몫을 먼저 빼야 합니다", "종목별 차이가 그대로 종목의 이유입니다"),
    "VIX": ("한 달 구간이 좁아 보일 수 있습니다", "구간이 필요 이상으로 넓을 수 있습니다", "지금 구간 폭을 믿어도 되는 환경입니다"),
    "SOX": ("반도체 종목이 한 방향으로 묶여 움직였다는 뜻입니다", "반도체 종목은 개별 이유보다 업종 이유가 큽니다", "반도체는 종목별로 따로 봐도 됩니다"),
    "WTI": ("유통과 소비재의 비용 가정을 다시 봐야 합니다", "운송비가 큰 유통주에는 숨통이 트입니다", "비용 가정을 바꿀 이유가 없습니다"),
    "BRENT": ("유럽 소비재의 비용 쪽을 확인해야 합니다", "유럽 쪽 비용 부담이 줄어듭니다", "유럽 비용 가정은 그대로 둬도 됩니다"),
    "GAS": ("데이터센터 전력비가 화제가 될 수 있습니다", "전력비 걱정은 한 걸음 물러납니다", "전력비 이야기는 꺼낼 때가 아닙니다"),
    "GOLD": ("안전자산으로 돈이 옮겨 갔는지 봐야 합니다", "불안 심리가 가라앉는 쪽입니다", "불안 심리의 신호로 읽을 수준이 아닙니다"),
    "SILVER": ("산업 수요와 안전자산 수요가 함께 붙었는지 나눠 봐야 합니다", "산업용 수요가 식는 쪽일 수 있습니다", "따로 반영할 움직임은 아닙니다"),
    "BTC": ("위험을 지려는 돈이 늘었다는 신호입니다. 신성장주와 같이 움직이는지 확인합니다", "위험자산에서 돈이 빠지는 신호일 수 있습니다. 신성장주로 번지는지 봅니다", "위험 선호가 달라졌다고 볼 정도는 아닙니다"),
    "ETH": ("비트코인을 넘어 알트코인까지 돈이 번지는지 봐야 합니다", "알트코인에서 먼저 돈이 빠지고 있습니다. 위험 회피가 시작됐는지 봅니다", "코인 안에서 돈이 옮겨 간 흔적은 없습니다"),
    "SOL": ("투기 수요가 붙는 구간입니다. 과열 신호로 따로 적어 둡니다", "투기 수요가 식고 있습니다", "투기 수요의 변화로 읽을 수준이 아닙니다"),
    "KRW": ("원화로 보는 독자의 수익률이 달라집니다", "원화 환산 수익이 줄어듭니다", "원화 독자에게 따로 알릴 정도는 아닙니다")}
_cache = {}


def _once(k, fn):
    if k not in _cache:
        _cache[k] = fn()
    return _cache[k]


def _series(k):
    d = _once(("m", k), lambda: feeds.macro(k))
    c = [x for x in (d or {}).get("c", []) if x]
    if len(c) < 22:
        return None
    rate = k == "US10Y"
    ch = (c[-1] - c[-21]) if rate else (c[-1] / c[-21] - 1) * 100
    f = lambda v: f"{v:.2f}%" if rate else f"{v:,.0f}" if v >= 1000 else f"{v:,.2f}"
    return {"last": f(c[-1]), "ch": ch, "chs": f"{ch:+.2f}%p" if rate else f"{ch:+.1f}%", "hi": f(max(c[-21:])), "lo": f(min(c[-21:])), "big": abs(ch) >= MOVE.get(k, 4)}


def macro(k):
    s = _series(k)
    if not s:
        return None
    n, up = NAME[k], s["ch"] > 0
    calm = [f"{n} 때문에 결론을 바꿀 일은 없다고 봅니다.", f"{josa(n, '은', '는')} 이번 글에서 한 줄이면 충분하다는 의견입니다.", f"{n}보다 종목 자체의 이유를 앞세워야 합니다.", f"{josa(n, '은', '는')} 지켜보되 본문은 그대로 두자는 쪽입니다."]
    loud = [f"{n} 변화를 첫 문단에 넣어야 합니다.", f"{josa(n, '을', '를')} 빼고는 오늘 판단을 설명할 수 없다고 봅니다."]
    m = MEAN[k][0 if up else 1] if s["big"] else MEAN[k][2]
    return {"key": k, "mat": s["big"], "subj": n, "pos": loud if s["big"] else calm, "why": f"{josa(n, '은', '는')} 20거래일 동안 {s['chs']} 움직여 지금 {s['last']}입니다. {m}.",
            "flip": f"{josa(n, '이', '가')} {josa(s['hi'], '을', '를')} 넘거나 {s['lo']} 아래로 내려가면 제가 이 안건을 회의에 다시 올리겠습니다.", "dec": f"{josa(n, '은', '는')} {'본문 첫 문단에' if s['big'] else '한 줄로만 언급'}", "do": f"{n} 20일 범위({s['lo']}~{s['hi']}) 이탈 확인"}


def stock(D, t, role="sr"):
    px, L = _once(("p", t), lambda: market.load(t)), _once(("l", t), lambda: {r["hz"]: r for r in quant.read_ledger(t)})
    if not px or len(px["c"]) < 70 or "1m" not in L or "12m" not in L:
        return None
    s = next(x for x in D.soc.stocks if x["ticker"] == t)
    nm, c, m, y = s["name"], px["c"], L["1m"], L["12m"]
    p = lambda v: ("€" if s["currency"] == "EUR" else "$") + f"{v:,.2f}"
    d1, lo = (c[-1] / c[-2] - 1) * 100, (m["lo"] / m["base"] - 1) * 100
    hi = (m["hi"] / m["base"] - 1) * 100
    if role == "fin":
        dd = (c[-1] / max(c[-252:]) - 1) * 100
        r = [math.log(b / a) for a, b in zip(c[-61:], c[-60:])]
        vol = (sum(x * x for x in r) / len(r)) ** .5 * 252 ** .5 * 100
        low = dd < -25 or vol > 50
        return {"key": t + "f", "mat": low, "subj": f"{nm}의 확신 수준", "pos": f"{nm}의 확신을 한 단계 낮추자는 의견입니다." if low else f"{nm}의 확신은 지금 수준이 맞다고 봅니다.",
                "why": f"{nm} 주가는 1년 고점보다 {abs(dd):.0f}% 아래에 있고, 최근 석 달 주가 변동성이 연 {vol:.0f}%입니다.", "flip": f"{nm}의 주가 변동성이 연 {vol * (.8 if low else 1.3):.0f}%{' 아래로 내려오면 되돌리겠습니다' if low else '를 넘으면 낮추겠습니다'}.",
                "dec": f"{nm} 확신 {'한 단계 하향' if low else '유지'}", "do": f"{nm} 변동성 재계산"}
    if role == "biz":
        sp = _once(("m", "SPX"), lambda: feeds.macro("SPX"))
        q = [x for x in (sp or {}).get("c", []) if x]
        if len(q) < 64:
            return None
        rel = (c[-1] / c[-64] - q[-1] / q[-64]) * 100
        return {"key": t + "b", "mat": abs(rel) > 5, "subj": f"{josa(nm, '과', '와')} 지수의 차이", "pos": f"{josa(nm, '이', '가')} 지수보다 {'강했다' if rel > 0 else '약했다'}는 사실을 앞에 써야 합니다." if abs(rel) > 5 else f"{josa(nm, '은', '는')} 지수와 따로 설명할 이유가 없습니다.",
                "why": f"{nm}의 석 달 수익률은 S&P 500과 {rel:+.0f}%p 차이가 났습니다.", "flip": f"다음 한 달에 {nm}과 지수의 수익률 차이가 {abs(rel) / 2:.0f}%p 안으로 줄면 그 문장을 빼겠습니다." if abs(rel) > 5 else f"{nm}과 지수의 수익률 차이가 5%p를 넘으면 따로 쓰겠습니다.",
                "dec": f"{nm} 지수 대비 성과를 {'첫 문단에' if abs(rel) > 5 else '주석에'}", "do": f"{nm} 상대 성과 표 작성"}
    ok = lo < d1 < hi
    return {"key": t, "subj": f"{nm} 판단", "pos": (f"{josa(nm, '이', '가')} 하루 {d1:+.1f}% 움직였지만 판단을 바꿀 일은 아니라고 봅니다." if ok else f"{nm}의 구간을 다시 내야 한다고 봅니다.") if abs(d1) >= 2 else [f"{nm}의 12개월 상승 확률 {y['p_up']}%를 유지하자는 의견입니다.", f"{josa(nm, '은', '는')} 숫자는 두고 설명을 고쳐야 합니다. 지금 {y['p_up']}%가 확신처럼 읽힙니다.", f"{josa(nm, '은', '는')} 12개월 {y['p_up']}%보다 한 달 구간을 앞에 써야 한다고 봅니다."],
            "why": f"{nm}의 한 달 예측 구간은 현재가 대비 {lo:+.0f}%에서 {hi:+.0f}%인데, 어제 주가 등락 {d1:+.1f}%는 {'아직 그 안입니다' if ok else '하루 만에 그 구간을 벗어났습니다'}." if abs(d1) >= 2 else f"{nm}의 1개월 상승 확률은 {m['p_up']}%로 동전 던지기에 가깝습니다. 어제 주가 등락은 {d1:+.1f}%, 한 달 예측 구간은 현재가 대비 {lo:+.0f}%에서 {hi:+.0f}%입니다.",
            "flip": f"{nm} 종가가 한 달 구간 하단인 {p(m['lo'])} 아래로 내려가면 제 판단부터 접겠습니다.", "dec": f"{nm} {'판단 유지' if ok else '구간 재산출'}", "do": f"{nm} 종가 {p(m['lo'])} 이탈 시 볼 항목 정리"}


def track():
    t = _once("track", lambda: read_json(API / "track" / "summary.json") or {})
    hz = {h.get("hz"): h for h in (t.get("backtest") or {}).get("by_hz", [])} if isinstance((t.get("backtest") or {}).get("by_hz"), list) else (t.get("backtest") or {}).get("by_hz") or {}
    o = (t.get("backtest") or {}).get("overall") or {}
    if not o.get("hit"):
        return None
    w, y = hz.get("1w", {}).get("hit"), hz.get("12m", {}).get("hit")
    return {"key": "track", "subj": "짧은 기간 예측의 쓰임", "pos": "짧은 기간 예측은 참고로만 쓰자는 의견입니다.", "why": f"소급 채점에서 방향을 맞힌 비율이 {'1주 예측 ' + str(w) + '%, 12개월 예측 ' + str(y) + '%' if w and y else '전체 ' + str(o['hit']) + '%'}입니다. 게다가 긴 기간은 겹친 표본이 많습니다.",
            "flip": "실제 원장의 1주 성적이 석 달 연속 55%를 넘으면 생각을 바꾸겠습니다.", "dec": "짧은 기간 수치는 참고로 표시", "do": "기간별 적중률 표 갱신"}


def voice():
    v = _once("voice", lambda: feeds.voices()[0]) or {}
    p = max(v.get("people", []), key=lambda x: x.get("n", 0), default=None)
    if not p or not p.get("n"):
        return None
    t = (p.get("topics") or [{}])[0]
    return {"key": "voice", "subj": f"{p['name']} 관련 보도", "pos": f"{p['name']} 관련 보도를 맨 앞에 두자는 의견입니다.",
            "why": f"모은 보도 {p['n']}건으로 가장 많고" + (f", 그중 {t['share']}%가 {t['topic']} 이야기입니다." if t.get("share") else " 다른 사람보다 앞섭니다.") + " 발언 원문이 아니라 보도라 근거 등급은 C입니다.",
            "flip": "원문을 확인하면 등급을 올리고, 하루 뒤 보도가 끊기면 뒤로 빼겠습니다.", "dec": f"{p['name']} 보도는 등급 C로 게재", "do": "발언 원문 확인"}


def gate():
    held, flows = len(list((DATA / "reports" / "_held").glob("*.json"))), len(list((DATA / "reports" / "_flow").glob("*.json")))
    return {"key": "gate", "subj": "결재 전 확인", "pos": "출처 확인이 끝난 문서만 내보내자는 원칙을 지켜야 합니다." if flows else "발행을 막을 문제는 없다고 봅니다.", "why": f"결재선에 {flows}건이 올라와 있고, 출처 문제로 보류된 문서는 {held}건입니다.",
            "flip": "각주 하나라도 출처가 비면 그 문서는 제가 세우겠습니다.", "dec": "출처 확인 전 발행 금지", "do": "남은 문서 각주 대조"}


def care(D, skip=0):
    ids = sorted((i for i in D.A if i in D.S and not D.S[i].get("branch")), key=lambda i: -D.A[i]["stress"])[skip:skip + 1]
    if not ids:
        return None
    i, a = ids[0], D.A[ids[0]]
    return {"key": "care" + str(skip), "subj": f"{D.S[i]['title']}의 업무량", "pos": f"이번 주는 {D.S[i]['title']}의 업무를 줄여야 합니다.", "why": f"{D.S[i]['title']}의 스트레스 지수가 100점 만점에 {a['stress'] * 100:.0f}점이고 이달 보고 반려가 {a.get('no', 0)}번 있었습니다.",
            "flip": "다음 주에 스트레스 지수가 40점 아래로 내려오면 원래대로 돌리겠습니다.", "dec": f"{D.S[i]['title']} 심층 분석 한 건 덜기", "do": "대신 맡을 사람 찾기"}


def _day(t):
    c = (_once(("p", t), lambda: market.load(t)) or {}).get("c") or []
    return abs(c[-1] / c[-2] - 1) if len(c) > 1 else 0


def insight(D, i, t, key=None):
    """담당 종목의 재무·주가에서 이 사람이 꺼낸 판단. 같은 사실도 성향에 따라 다르게 읽고, 날마다 다른 것을 꺼낸다."""
    s = next(x for x in D.soc.stocks if x["ticker"] == t)
    xs = _once(("i", t), lambda: evidence.insights(s))
    k = D.day.toordinal() % max(1, len(xs))
    x = next((x for x in xs if x["key"] == key), None) if key else evidence.pick(xs[k:] + xs[:k], D.S[i])
    if not x:
        return None
    up = evidence.lean(D.S[i])
    name = {"ind": "산업 동향", "sec": "섹터 위치", "price": "실적과 주가의 차이", "cash": "이익의 질", "margin": "이익률", "invest": "투자", "debt": "빚과 현금", "tail": "최악의 경우", "customer": "소비자 반응"}[x["key"]]
    return {"key": t + ":" + x["key"], "mat": True, "ticker": t, "stance": 0 if x["key"] == "tail" else 1 if up else -1, "subj": f"{s['name']}의 {name}", "pos": x["up"] if up else x["down"], "why": f"{s['name']}, {x['fact']}", "flip": x["flip"],
            "dec": f"{s['name']} {name}에 관한 판단 기록", "do": f"{s['name']} {name} 다시 계산"}


def dot(s):
    """말끝에 마침표가 없으면 찍는다."""
    s = (s or "").strip()
    return s + "." if s and s[-1] not in ".?!…" else s


def polite(s):
    """회의에서 소리 내어 하는 말은 존댓말이다. 글말 끝(~하자, ~한다, ~이다)을 말하는 꼴로 바꾼다."""
    s = s.strip().rstrip(".")
    if s.endswith("다") and len(s) > 1 and not "가" <= s[-2] <= "힣":  # 52%다
        return s[:-1] + "입니다."
    if s and s[-1] in "0123456789%)":  # 말로 하면서 숫자에서 끊지 않는다
        return s + "입니다."
    if len(s) < 2 or not "가" <= s[-2] <= "힣":
        return s + "."
    b, c = s[-2], (ord(s[-2]) - 0xAC00) % 28
    if s.endswith("자"):
        return s[:-2] + (b + "시죠." if c == 0 else chr(ord(b) - 8) + "시죠." if c == 8 else b + "으시죠.")
    if s.endswith("이다"):
        return s[:-2] + "입니다."
    if s.endswith("는다"):
        return s[:-2] + "습니다."
    if s.endswith("다") and c == 4:  # 한다, 본다: ㄴ 받침을 ㅂ 으로
        return s[:-2] + chr(ord(b) + 13) + "니다."
    if s.endswith("다") and c == 20:  # 움직였다, 했다, 있다
        return s[:-1] + "습니다."
    return s + "."


THINGS = (("10년물", "미 10년물 금리"), ("달러 지수", "달러 지수"), ("환율", "환율"), ("WTI", "WTI 유가"), ("브렌트", "유가"), ("유가", "유가"), ("금리", "금리"), ("VIX", "변동성 지수"), ("변동성", "변동성"), ("관세", "관세"), ("수출통제", "수출통제"), ("규제", "규제"),
          ("매물대", "매물대"), ("확신", "확신 수준"), ("구간", "예상 구간"), ("출처", "출처 확인"), ("반려", "반려 사유"), ("채용", "채용"), ("교육", "교육"), ("일정", "일정"), ("보도", "보도"), ("표본", "표본"), ("실적", "실적"))


def subject(D, i, ai):
    """에이전트가 안건 이름을 적지 않았을 때: 그 사람이 한 말에서 무엇에 관한 것인지 찾는다. 사람 이름으로 안건을 부르지 않는다."""
    for text in (ai.get("meeting_line") or "", ai.get("meeting_why") or ""):
        s = next((x["name"] for x in D.soc.stocks if x["name"] in text), "")
        k = next((n for w, n in THINGS if w in text), "")
        if s or k:
            return f"{s} {k}".strip() if s and k else f"{s} 판단" if s else k
    return f"{D.S[i]['title']}의 판단"


def own(title, text):
    """자기가 자기를 직함으로 부르지 않는다: 'OO 담당의 판단' → '제 판단'."""
    for a, b in (("의 ", "제 "), ("은 ", "저는 "), ("는 ", "저는 "), ("이 ", "제가 "), ("가 ", "제가 "), ("을 ", "저를 "), ("를 ", "저를 ")):
        text = re.sub("(?<![가-힣])" + re.escape(title) + a, b, text)
    return text


def own_voice(events, S):
    """대본마다 말하는 사람을 찾아 자기를 부르는 말을 고친다 (이미 나간 대본도)."""
    T = {s["title"] for s in S.values()}
    longer = {a: [b for b in T if b.endswith(" " + a)] for a in T}  # "교육 담당"이 "HR 교육 담당"의 뒷부분인 경우
    for e in events:
        W = ([e["actor"]] if e["type"] in ("coffee", "lunch", "dinner", "rest") else []) + (e.get("with_") or e.get("with") or [])  # 모임의 대본은 청한 사람이 0번이다
        for d in e.get("dlg") or []:
            i = e["actor"] if d[0] == "A" else e.get("target") if d[0] == "B" else W[int(d[0])] if str(d[0]).isdigit() and int(d[0]) < len(W) else None
            if i in S and S[i]["title"] in d[1] and not any(x in d[1] for x in longer.get(S[i]["title"], ())):
                d[1] = own(S[i]["title"], d[1])


def judge(D, i, used, focus=None, want=None):
    """이 사람이 회의에서 낼 판단. 에이전트가 판단과 이유를 썼으면 그것을 쓴다. 안건 이름은 meeting_topic (topic 은 커피챗 주제라 쓰지 않는다)."""
    s, ai = D.S[i], D.ai.get(i, {})
    fit = True
    if focus:  # 한 종목을 파는 회의: 에이전트의 판단이 그 종목 이야기일 때만 쓴다 (다른 종목 판단을 들고 오지 않는다)
        nm = next((x["name"] for x in D.soc.stocks if x["ticker"] == focus), focus)
        say = f"{ai.get('meeting_topic') or ''} {ai.get('meeting_line') or ''}"
        fit = nm in say and not any(x["name"] in say for x in D.soc.stocks if x["ticker"] != focus)
    if fit and ai.get("meeting_why") and ai.get("meeting_line") and "ai" + i not in used and not want:
        return {"key": "ai" + i, "subj": ai.get("meeting_topic") or subject(D, i, ai), "pos": polite(ai["meeting_line"]), "why": dot(ai["meeting_why"]), "flip": dot(ai.get("meeting_flip")) or "반대 자료가 나오면 바로 말씀드리겠습니다.", "dec": polite(ai["meeting_line"]).rstrip("."), "do": "근거 자료 정리"}
    if want and ":" in want:  # 맡은 업무 지시
        c = insight(D, i, *want.split(":"))
        if c:
            return c
    cand = []
    if focus:  # 한 종목을 파는 회의에서는 모두 그 종목을 서로 다른 각도로 본다
        first = "fin" if "_fin" in i else "biz" if "_biz" in i else "sr"
        cand = [insight(D, i, focus)] + [stock(D, focus, k) for k in (first, "sr", "biz", "fin")] + [macro("SOX" if next((x["desk"] for x in D.soc.stocks if x["ticker"] == focus), "") == "semi" else "US10Y")]
    elif s["dept"] == "HR":
        cand = [care(D, k) for k in range(4)]
    elif s.get("branch"):
        cand = [macro(CITY.get(s["branch"], "SPX")), macro("SPX"), macro("DXY"), macro("US10Y"), macro("VIX"), macro("GOLD")]
    elif i.endswith("_chart") and s.get("cover"):  # 종목팀의 차트 분석 담당: 자기 종목의 차트와 거래량
        import technical
        st_ = next(z for z in D.soc.stocks if z["ticker"] == s["cover"][0])
        cand = [{"key": x["key"] + st_["ticker"], "mat": x["mat"], "subj": x["subj"], "pos": x["up"] if evidence.lean(s) else x["down"], "why": x["fact"], "flip": x["flip"]} for x in _once(("ta", st_["ticker"]), lambda: technical.ta(st_))] + [stock(D, s["cover"][0], "fin")]
    elif s.get("cover"):
        role = "fin" if "_fin" in i else "biz" if "_biz" in i else "sr"
        cand = [insight(D, i, s["cover"][0]), stock(D, s["cover"][0], role), *(insight(D, i, s["cover"][0], x["key"]) for x in _once(("i", s["cover"][0]), lambda: evidence.insights(next(z for z in D.soc.stocks if z["ticker"] == s["cover"][0])))), stock(D, s["cover"][0]), stock(D, s["cover"][0], "fin"), stock(D, s["cover"][0], "biz")]
    elif i.startswith("head_") and i != "head_macro":
        ts = sorted((x["ticker"] for x in D.soc.stocks if x["desk"] == i[5:]), key=lambda t: -_day(t))
        k = ("sr", "biz", "fin")[sum(map(ord, i)) % 3]  # 과장마다 보는 각도가 다르다
        cand = [insight(D, i, t) for t in ts[:3]] + [stock(D, t, k) for t in ts] + [stock(D, t) for t in ts]
    elif i.startswith("macro_"):
        cand = [macro(MACRO.get(s["title"].split(" 담당")[0].split(" 리서치")[0], "SPX")), *(macro(k) for k in ("GOLD", "KRW", "SOX", "VIX"))]
    elif i.startswith(("industry_desk", "sector_desk")):  # 산업 동향·섹터 분석팀: 맡은 섹터의 실제 흐름
        import industry
        desks = ["bigtech", "semi", "growth", "consumer", "health"]
        k0 = next((k for k, n in enumerate(("빅테크", "반도체", "신성장", "소비재", "헬스케어")) if n in s["title"]), sum(map(ord, i + D.day.isoformat())) % 5)
        order = desks[k0:] + desks[:k0]
        if i.startswith("industry_desk"):
            cand = [x and {"key": "ind" + d, "mat": abs(x["net"]) > 8, "subj": f"{industry.QUERY[d][1]} 산업 동향", "pos": x["up"], "why": x["fact"], "flip": x["flip"]} for d in order for x in [industry.trend(d)]]
        else:
            cand = [x and {"key": "sec" + st_["desk"], "mat": True, "subj": f"{st_['desk_name'] if 'desk_name' in st_ else st_['desk']} 섹터 위치", "pos": x["up"], "why": x["fact"], "flip": x["flip"]}
                    for d in order for st_ in [next((y for y in D.soc.stocks if y["desk"] == d), None)] if st_ for x in [industry.place(st_, D.soc.stocks)]]
    elif i.startswith("alt_desk"):  # 금·가상자산 분석팀: 맡은 자산부터
        first = "GOLD" if "금" in s["title"] and "가상" not in s["title"] else "BTC" if "비트코인" in s["title"] else "ETH" if "알트" in s["title"] else "SOL" if "온체인" in s["title"] else ("GOLD", "BTC")[sum(map(ord, D.day.isoformat())) % 2]
        cand = [macro(k) for k in dict.fromkeys([first, "BTC", "GOLD", "ETH", "SILVER", "SOL"])]
    elif i.startswith("oil_"):
        cand = [macro(k) for k in ("WTI", "BRENT", "GAS")]
    elif i.startswith("lab_") and i[4:5] in LAB:
        k = LAB[i[4:5]]
        cand = [{"track": track, "voice": voice, "gate": gate}.get(k, lambda: macro(k))(), *(macro(x) for x in ("SPX", "US10Y", "GOLD", "KRW"))]
    elif i.startswith(("quant", "valid", "stress", "qh")):
        cand = [track(), gate()]
        if i.startswith("quant"):  # 퀀트: 맡은 방법(닮은 국면, 규칙 매매, 순위)으로 그날 크게 움직인 종목을 실제로 계산한다
            import technical
            ts = sorted(D.soc.stocks, key=lambda x: -_day(x["ticker"]))[:4]
            ts = ts[sum(map(ord, i)) % 4:] + ts[:sum(map(ord, i)) % 4]  # 사람마다 다른 종목부터 본다
            want = "q_alike" if any(k in s["title"] for k in ("머신러닝", "인공지능")) else "q_rule" if "알고리즘" in s["title"] else "q_rank" if "계량" in s["title"] else None
            tq = [{"key": x["key"] + st_["ticker"], "mat": x["mat"], "subj": x["subj"], "pos": x["up"] if sum(map(ord, i)) % 2 else x["down"], "why": x["fact"], "flip": x["flip"]}
                  for st_ in ts for x in _once(("tq", st_["ticker"]), lambda: technical.quantx(st_, D.soc.stocks)) if want is None or x["key"] == want]
            cand = tq + cand if want else cand + tq
    elif i.startswith("ta_"):
        import technical
        ts = sorted(D.soc.stocks, key=lambda x: -_day(x["ticker"]))[:4]
        ts = ts[sum(map(ord, i)) % 4:] + ts[:sum(map(ord, i)) % 4]
        want = "ta_shelf" if "매물대" in s["title"] else "ta_vol" if "거래량" in s["title"] else "ta_trend" if any(k in s["title"] for k in ("차트", "추세")) else "ta_rsi" if any(k in s["title"] for k in ("모멘텀", "지표")) else None
        cand = [{"key": x["key"] + st_["ticker"], "mat": x["mat"], "subj": x["subj"], "pos": x["up"] if sum(map(ord, i)) % 2 else x["down"], "why": x["fact"], "flip": x["flip"]}
                for st_ in ts for x in _once(("ta", st_["ticker"]), lambda: technical.ta(st_)) if want is None or x["key"] == want] + [stock(D, st_["ticker"], "fin") for st_ in ts[:3]]
    elif i.startswith("sns_"):
        cand = [voice(), macro("VIX")]
    elif i.startswith(("comp", "audit")):
        cand = [gate()]
    elif i in ("cio", "vc", "scout_0"):
        ts = sorted((x["ticker"] for x in D.soc.stocks), key=lambda t: -_day(t))[:4]
        cand = [stock(D, t) for t in ts]
    cand += [macro(k) for k in ("US10Y", "VIX", "SPX", "DXY", "GOLD")]
    x = (want and next((c for c in cand if c and c["key"] == want), None)) or next((c for c in cand if c and c["key"] not in used), None)
    return x and {"dec": f"{x['subj']}에 관한 판단 기록", "do": f"{x['subj']} 다음 주에 다시 확인", **x}  # 차트·퀀트·산업·섹터 쪽 판단에는 결정과 할 일이 따로 없다


def script(D, e):
    """회의 하나의 대본과 회의록. 돌려주는 것: (dlg, 회의록) 또는 None."""
    W = [i for i in (e.get("with_") or e.get("with") or []) if i in D.S]
    chair, S = e["actor"], D.S
    if chair not in S or len(W) < 2:
        return None
    r = rng("council", D.day.isoformat(), e["t"][11:16], e.get("title", ""), chair)
    code = {i: str(k) for k, i in enumerate(e.get("with_") or e.get("with") or [])} | {chair: "A"}
    boss = {"회장", "부회장"}
    talkers = sorted((i for i in W if S[i]["rank"] not in boss | {"리서치 어시스턴트", "비서"}), key=lambda i: -S[i]["power"])[:4] or W[:3]
    used, said, J = set(), set(), []
    focus = next((x["ticker"] for x in D.soc.stocks if x["name"] in e.get("title", "") and x["senior"] == chair or f"{x['name']} 긴급" in e.get("title", "")), None)
    for i in talkers + ([chair] if S[chair]["rank"] == "C-Level" and any(S[x]["rank"] in boss for x in W) else []):
        j = judge(D, i, used, focus)
        if j:
            used.add(j["key"])
            if isinstance(j["pos"], list):  # 같은 회의에서 같은 말틀이 되풀이되지 않게 고른다
                name = j["subj"].split(" 판단")[0]
                shape = lambda x: x.replace(name, "")[3:14]
                j = {**j, "pos": next((p for p in r.sample(j["pos"], len(j["pos"])) if shape(p) not in said), j["pos"][0])}
                said.add(shape(j["pos"]))
            J.append((i, j))
    if len(J) < 2:
        return None
    if J[-1][0] == chair:  # 임원 보고 회의는 주재자가 먼저 판단을 낸다
        J.insert(0, J.pop())
    J = J[:4]
    (a, ja), (b, jb) = J[0], J[1]
    L = [[code[chair], r.choice([f"시작하겠습니다. 오늘 정할 것은 {josa(ja['subj'], '과', '와')} {jb['subj']}입니다. 판단과 이유를 같이 말해 주세요.",
                                 f"안건은 둘입니다. {ja['subj']}, 그리고 {jb['subj']}. 끝날 때 결정과 담당자까지 정하겠습니다."])]]
    lead = ["", f"저는 {jb['subj']} 이야기를 하겠습니다. ", "하나 더 있습니다. ", "마지막으로 짚겠습니다. "]
    for k, (i, j) in enumerate(J):
        L.append([code[i], (lead[k] if j["key"][:2] != "ai" else "") + j["pos"]])
        L.append([code[i], j["why"]])
        if k == 0:
            q = next((x for x in W if S[x]["rank"] in boss), chair if i != chair else W[0])
            L.append([code[q], r.choice(["그 판단이 틀렸다면 무엇이 먼저 보입니까?", "반대로 볼 조건을 숫자로 말해 주세요.", "언제 그 의견을 접겠습니까?"])])
            L.append([code[i], j["flip"]])
    rest = J[1:]
    c, jc = next((x for x in rest if x[1].get("mat")), rest[-1])  # 이견은 자기가 중요하다고 본 사람이 낸다
    if c != a and jc.get("mat"):
        L.append([code[c], r.choice([f"이견이 있습니다. {josa(ja['subj'], '과', '와')} {josa(jc['subj'], '을', '를')} 따로 쓰면 독자는 둘 중 무엇이 이유인지 모릅니다.", f"{ja['subj']}에는 동의합니다. 다만 {josa(jc['subj'], '을', '를')} 빼고 결론을 내면 독자가 이유를 묻게 됩니다."])])
        L.append([code[a], r.choice(["받아들이겠습니다. 두 가지를 나란히 놓고, 조건도 같이 적겠습니다.", "맞는 지적입니다. 제 판단은 두되 그 이유를 바로 다음 문장에 붙이겠습니다."])])
    elif c != a:
        L.append([code[c], r.choice([f"저라면 {josa(jc['subj'], '은', '는')} 뺍니다. 넣을수록 {josa(ja['subj'], '이', '가')} 흐려집니다.", f"{ja['subj']} 하나로 가시죠. {jc['subj']}까지 쓰면 무엇이 결론인지 모호해집니다."])])
        L.append([code[a], r.choice(["동의합니다. 표에만 남기고 본문에서는 빼겠습니다.", "그게 낫겠습니다. 대신 제가 말한 조건은 꼭 남기겠습니다."])])
    due = "오늘 오후 세 시" if int(e["t"][11:13]) < 13 else "내일 아침 보고 전"
    L.append([code[chair], f"정하겠습니다. 첫째, {ja['dec']}. 둘째, {jc['dec'] if c != a else jb['dec']}."])
    L.append([code[chair], f"{josa(S[a]['title'], '은', '는')} {ja['do']}, {josa(S[c if c != a else b]['title'], '은', '는')} {(jc if c != a else jb)['do']}. 기한은 {due}입니다."])
    L.append([code[a], r.choice(["네, 그렇게 하겠습니다.", f"{due}까지 올리겠습니다.", "확인했습니다. 바로 시작하겠습니다."])])
    T = lambda i: S[i]["title"]
    M = [f"안건: {ja['subj']}, {jb['subj']}."] + [f"{T(i)}의 판단: {j['pos']} 근거: {j['why']}" for i, j in J] + [f"틀렸다고 볼 조건: {ja['flip']}"]
    if c != a:
        M.append(f"이견: {T(c)}: {L[-5][1] if L[-5][0] == code[c] else L[-4][1]} → {T(a)}: {L[-4][1] if L[-5][0] == code[c] else L[-3][1]}")
    M += [f"결정: {ja['dec']}. {(jc if c != a else jb)['dec']}.", f"할 일: {T(a)} {ja['do']}, {T(c if c != a else b)} {(jc if c != a else jb)['do']} (기한 {due}).", "회의 결론은 토론의 기록이다. 예측 수치는 종목팀 의견을 모은 회사 판단으로만 바뀐다."]
    return L, M, [{"who": x, "do": y["do"], "key": y["key"], "due": due} for x, y in ((a, ja), (c if c != a else b, jc if c != a else jb))]


def apply(D, events, meetings):
    """대본이 없는 회의마다 판단이 오가는 대본을 붙인다. v=2 는 이미 새 대본이 붙은 회의."""
    _cache.clear()
    for e in events:
        if e["type"] != "meeting" or e.get("v") == 2 or e.get("kind") in ("면접", "심의") or e.get("title") in ("HR·연구소 조직 협의", "종목 노트 결재 회의", "신종목 후보 실무자 검토"):
            continue
        x = script(D, e)
        if not x:
            continue
        e["dlg"], e["v"], e["text"] = x[0], 2, x[0][0][1]
        rec = next((m for m in meetings if m["title"] == e.get("title") and m["chair"] == e["actor"]), None)
        if rec:
            rec["minutes"], rec["orders"] = x[1], x[2]  # 맡은 일은 업무 지시가 되어 그 사람의 다음 산출물로 끝난다
        else:
            e["minutes"] = x[1]
