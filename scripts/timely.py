"""때에 맞는 말. 시각이나 요일이 정해진 이야기(점심, 아침, 퇴근, 주말)는 그때에만 나온다.

fits(말, 분, 요일): 그 시각에 해도 되는 말인가.  audit(): 지난 기록에서 때가 안 맞는 말을 찾는다 (python scripts/timely.py)"""
import re

# (찾는 말, 시작 분, 끝 분, 되는 요일 또는 None, 무슨 규칙인지)
RULES = [
    (r"점심 (같이|약속|어때|하실)|구내식당 같이|13층 식당 같이", 10 * 60, 13 * 60 + 30, None, "점심 약속은 점심 전"),
    (r"점심(도)? (거르|못)|점심 (뭐 )?(드셨|먹었)|구내식당 오늘.*(괜찮|맛있)|오늘 메뉴 (괜찮|좋)", 11 * 60 + 30, 16 * 60, None, "점심 먹은 이야기는 점심 뒤"),
    (r"요즘 점심|점심에 뭐|점심 메뉴|점심 뭐 드세요", 10 * 60 + 30, 15 * 60, None, "점심 이야기는 점심 무렵"),
    (r"좋은 아침|굿모닝|오늘 지하철 엄청 붐볐", 0, 11 * 60, None, "아침 인사와 출근길 이야기는 오전"),
    (r"오늘 저녁 (시간|어때)|퇴근하고 (저녁|한잔)|저녁 같이|(술|맥주|저녁에) 한잔|한잔 살게|칼퇴", 15 * 60, 24 * 60, None, "저녁 약속은 오후 늦게"),
    (r"내일 봬요|안녕히 가세요|수고하셨습니다", 16 * 60 + 30, 24 * 60, None, "작별 인사는 퇴근 무렵"),
    (r"주말(은|에)? ?(잘 )?(보내셨|쉬셨|뭐 하셨|뭐 했)|주말에 .*(셨어요\?|했어요\?|다면서요\?)", 0, 24 * 60, (0,), "지난 주말 이야기는 월요일"),
    (r"이번 주말|주말 계획", 0, 24 * 60, (3, 4, 5), "다가오는 주말 이야기는 목·금요일"),
    (r"월요일이라|불금|금요일이라", 0, 24 * 60, (0, 4), "요일 이야기는 그 요일에"),
]
# 때가 안 맞을 때 바꿔 말하는 법 (뜻은 같고 때를 타지 않는 말)
REWRITE = [("주말 잘 보내셨어요?", "요즘 어떻게 지내세요?"), ("주말에 테니스 치셨어요?", "요즘도 테니스 치세요?"), ("주말에 뭐 구우셨어요?", "요즘은 뭐 구우세요?"), ("주말에 요리하셨어요?", "요즘도 요리하세요?"),
           ("주말에 라운딩 나가셨어요?", "요즘도 라운딩 나가세요?"), ("주말에 본가 다녀오셨다면서요?", "얼마 전에 본가 다녀오셨다면서요?"), ("이번 주말에도 산 가세요?", "요즘도 산 가세요?"), ("이번 주말 산 가세요?", "요즘도 산 가세요?"), ("이번 주말에 뭐 하세요?", "쉬는 날엔 뭐 하세요?"),
           ("주말에 뭐 하셨어요?", "쉬는 날엔 뭐 하세요?"), ("오늘 지하철 엄청 붐볐죠?", "요즘 지하철 엄청 붐비죠?"), ("구내식당 오늘 메뉴 괜찮네요.", "구내식당 요즘 메뉴 괜찮네요."), ("점심 뭐 드세요?", "요즘 뭐 드세요?"), ("요즘 점심에 뭐 드세요?", "요즘 식사는 뭐로 하세요?")]
RX = [(re.compile(p), a, b, wd, why) for p, a, b, wd, why in RULES]


def why_not(text, m, wd):
    """그 시각(분)·요일에 맞지 않으면 이유를, 맞으면 None."""
    for rx, a, b, days, why in RX:
        if rx.search(text) and (not a <= m % 1440 < b or (days is not None and wd not in days)):
            return why
    return None


def adapt(text, m, wd):
    """그 시각에 맞는 말로. 그대로 되면 그대로, 바꿔 말할 수 있으면 바꾼 말, 안 되면 None."""
    if why_not(text, m, wd) is None:
        return text
    for a, b in REWRITE:
        if a in text and why_not(text.replace(a, b), m, wd) is None:
            return text.replace(a, b)
    return None


def fits(text, m, wd):
    return why_not(text, m, wd) is None


def best_minute(texts, wd, lo, hi):
    """이 말들을 모두 할 수 있는 시각 범위 [lo, hi) 안의 구간. 없으면 None."""
    for rx, a, b, days, _ in RX:
        if any(rx.search(t) for t in texts):
            if days is not None and wd not in days:
                return None
            lo, hi = max(lo, a), min(hi, b)
    return (lo, hi) if lo < hi - 5 else None


def audit(days=8):
    import datetime as dt
    import json
    from common import DATA
    bad = []
    for p in sorted((DATA / "events").glob("*.json"))[-days:]:
        wd = dt.date.fromisoformat(p.stem).weekday()
        for e in json.loads(p.read_text(encoding="utf-8"))["demo"]:
            m = int(e["t"][11:13]) * 60 + int(e["t"][14:16])
            off = 0
            if str(e.get("target", ""))[:3].isalpha() and "_" in str(e.get("target", "")) and len(str(e.get("target")).split("_")[0]) == 3 and e["actor"].startswith("office_"):
                continue  # 해외 지사는 현지 시각으로 따로 본다
            for _, x in e.get("dlg") or [[0, e.get("text") or ""]]:
                w = why_not(x, m + off, wd)
                if w:
                    bad.append((p.stem, e["t"][11:16], e["type"], x, w))
    for p in sorted((DATA / "society" / "days").glob("*.json"))[-days:]:
        wd = dt.date.fromisoformat(p.stem).weekday()
        for x in json.loads(p.read_text(encoding="utf-8")).get("messenger", []):
            w = why_not(x["text"], int(x["t"][11:13]) * 60 + int(x["t"][14:16]), wd)
            if w:
                bad.append((p.stem, x["t"][11:16], "메신저", x["text"], w))
    return bad


if __name__ == "__main__":
    import sys
    from collections import Counter
    sys.stdout.reconfigure(encoding="utf-8")
    assert not fits("점심 약속 있어요?", 17 * 60, 2) and fits("점심 약속 있어요?", 11 * 60, 2) and not fits("주말 잘 보내셨어요?", 600, 3) and fits("주말 잘 보내셨어요?", 600, 0)
    B = audit()
    print("때가 안 맞는 말", len(B), Counter(b[4] for b in B).most_common())
    seen = set()
    for b in B:
        if b[3] not in seen and len(seen) < 40:
            seen.add(b[3])
            print(" ", *b)
