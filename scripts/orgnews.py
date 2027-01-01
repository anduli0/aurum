"""인사 소식. 조직도는 명부에서 그려지므로 저절로 바뀌고, 인사 소식은 HR의 조직·배치 담당이 그날 바뀐 것을 기록에서 모아 올린다.

재료는 모두 실제 기록이다: 채용(company/hires.json), 인사 이동·승진·계약 종료(people.ledger), 임시 조직(data/society/tf.json), 사규 개정(rulebook).
창립 때의 소식은 company/culture.json 에 적힌 그대로 아래에 남는다."""
import people
from common import COMPANY, DATA, read_json

WRITER = "hr_3"  # 조직·배치 담당


def items(today):
    """오늘까지의 소식. 새것부터. today: 'YYYY-MM-DD'"""
    out, by = [], {}
    for h in read_json(COMPANY / "hires.json") or []:
        by.setdefault(h["date"], []).append(h)
    for d, L in by.items():
        where = list(dict.fromkeys("종목팀 차트 분석" if h["id"].endswith("_chart") else h["where"] for h in L))
        out.append({"date": d, "title": f"채용 {len(L)}명 ({len(where)}건)", "text": f"{', '.join(where[:6])}{' 등' if len(where) > 6 else ''}. 서류 심사와 두 차례 면접을 거쳤고 입사는 {min(h['start'] for h in L)}부터다."})
    for m in people.ledger():
        who = f"{m['from_title']} → {m['to_title']}" if m.get("from_title") and m.get("to_title") else m.get("to_title") or m.get("from_title") or m.get("title") or ""
        out.append({"date": m.get("decided") or m["date"], "title": f"{m['kind']}: {who}", "text": (m.get("why") or "").rstrip(".") + "." + (f" 시행은 {m['date']}." if m.get("date") else "")})
    for t in read_json(DATA / "society" / "tf.json") or []:
        out.append({"date": t["decided"], "title": f"{t['name']} TF 구성", "text": f"{t['start']}부터 {t['end']}까지. 맡을 일: {t['task']}"})
        out.append({"date": t["end"], "title": f"{t['name']} TF 해산", "text": "기한을 채워 해산했다. 구성원은 원래 업무로 돌아갔다."})
    import rulebook
    R = rulebook.apply(read_json(COMPANY / "rules.json"), read_json(rulebook.LEDGER) or [])
    for b in R["books"]:
        for h in b.get("history", []):
            out.append({"date": h[:10], "title": f"{b['name']} 개정", "text": h[11:] + ". 소관은 컴플라이언스이고 조문은 정관·내규 화면에 있다."})
    out = [{**x, "by": WRITER} for x in out if x["date"] <= today]
    return sorted(out, key=lambda x: x["date"], reverse=True) + (read_json(COMPANY / "culture.json") or {}).get("hr_news", [])


def step(D):
    """그날 바뀐 것이 있으면 조직·배치 담당이 저녁에 조직도와 인사 소식을 고쳐 올린다."""
    iso = D.day.isoformat()
    new = [x for x in items(iso) if x["date"] == iso and x.get("by")]
    if not new or WRITER not in D.S or "hr_0" not in D.S:
        return
    m = 17 * 60 + 20
    D.memo(m - 15, "hr_0", WRITER, "조직도·인사 소식 갱신", f"오늘 바뀐 {len(new)}건을 조직도와 인사 소식에 올려 주세요. " + ", ".join(x["title"] for x in new[:4]) + ("." if len(new) <= 4 else " 등."), cc=[i for i in ("admin_0",) if i in D.S], att=[("조직도와 인사 소식", "#/org")])
    D.add(m, "work_start", WRITER, None, "오늘 바뀐 인사를 조직도와 인사 소식에 올립니다.", dur=12, tag="조직도 갱신")
    D.say(m + 12, "인사", f"[HR] {D.S[WRITER]['title']}이 조직도와 인사 소식에 오늘 바뀐 {len(new)}건을 올렸다.", [WRITER, "hr_0"], ref="#/org")
