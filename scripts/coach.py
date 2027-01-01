"""상사의 스타일과 부하의 학습. 스타일은 그 사람의 성격에서, 배운 것은 실제 결재 기록(data/reports 의 approval)에서 나온다.

- 상사마다 묻는 방식과 먼저 보는 것이 다르다(STYLES).
- 작성자는 같은 상사가 예전에 물은 것을 기억해 다음 기안에 미리 넣는다. 본인이 한 번 받았거나, 동료들이 세 번 넘게 받은 지적이면 배운 것으로 본다."""
from common import COMPANY, DATA, read_json

STYLES = {  # 성향: (성격 축, 높음/낮음, 보는 것, 먼저 묻는 분야, 보고 첫마디, 묻는 말투, 받아들일 때)
    "숫자": ("C", 1, "첫 문장에 결론과 숫자를 원하고 각주까지 따라가며 읽는다", "cash", "결론부터 숫자로 말씀드리겠습니다.", ["{q} 숫자로 답해 주세요.", "계산을 따라가 봤습니다. {q}"], ["숫자가 서로 맞물립니다. 됐습니다.", "계산이 따라가집니다. 넘기겠습니다.", "단위까지 맞네요. 이대로 올리세요.", "숫자로 시작해서 숫자로 끝나네요. 좋습니다."]),
    "최악": ("N", 1, "잘못됐을 때 얼마나 나쁜지를 먼저 본다", "risk", "나쁜 경우부터 말씀드리겠습니다.", ["좋은 이야기는 읽었습니다. {q}", "저는 이게 걸립니다. {q}"], ["그 조건을 본문에 남겨 두면 저도 잠이 오겠네요. 좋습니다.", "나쁜 쪽을 본인이 먼저 말하니 믿겠습니다.", "물러설 선이 있으니 됐습니다. 그 선은 꼭 지키세요.", "최악을 적어 왔군요. 그럼 통과입니다."]),
    "새로움": ("O", 1, "남들이 이미 쓴 말이면 돌려보내고, 다르게 읽은 대목을 찾는다", "growth", "시장과 다르게 본 대목부터 말씀드리겠습니다.", ["여기까지는 누구나 쓸 수 있어요. {q}", "다른 하우스가 놓친 게 있다면요? {q}"], ["그 해석은 처음 듣네요. 살려 둡시다.", "이 관점이면 읽을 이유가 있습니다.", "남들 보고서에는 없는 문장이네요. 좋아요.", "거기까지 내려가 봤군요. 그대로 갑시다."]),
    "직설": ("A", -1, "변명을 싫어하고, 모르는 것은 모른다고 말하기를 바란다", "risk", "짧게 말씀드리겠습니다.", ["돌리지 말고요. {q}", "한 가지만 묻겠습니다. {q}"], ["됐습니다. 그대로 가세요.", "알겠습니다. 책임지고 내세요.", "군더더기가 없네요. 통과.", "그 정도면 충분합니다. 다음."]),
    "대화": ("E", 1, "글보다 말로 먼저 듣고, 흐름이 이어지는지 본다", "growth", "먼저 큰 줄기를 말로 설명드리겠습니다.", ["같이 생각해 봅시다. {q}", "독자가 옆에서 물었다고 해 봐요. {q}"], ["이제 이야기가 이어지네요. 좋아요.", "말로 들으니 더 분명하네요. 그렇게 갑시다.", "듣는 사람이 따라올 수 있겠어요. 올립시다.", "그 설명 그대로 첫 문단에 쓰세요. 통과예요."]),
    "근거": ("K", 1, "출처와 전제를 하나씩 짚는다", "cash", "근거 순서대로 말씀드리겠습니다.", ["전제가 궁금합니다. {q}", "그 문장 밑에 뭐가 있습니까? {q}"], ["전제가 드러나니 됐습니다.", "근거가 결론보다 앞에 있네요. 통과입니다.", "출처를 따라가 보니 맞습니다. 넘기세요.", "가정과 사실을 나눠 썼군요. 좋습니다."])}
_c = {}


def people():
    if "p" not in _c:
        import society
        _c["p"] = {s["id"]: {**s, "tr": society.Society.traits(s)} for s in read_json(COMPANY / "roster.json")["staff"]}
    return _c["p"]


def style(boss):
    """그 사람의 성격에서 가장 두드러진 축이 상사로서의 스타일이다."""
    p = people().get(boss)
    if not p:
        return "근거"
    t = p["tr"]
    k = max(STYLES, key=lambda k: ((t[STYLES[k][0]] - (.4 if k == "근거" else .5)) * STYLES[k][1], sum(map(ord, boss + k)) % 97))
    return k


PEN = {  # 성격 축마다의 글버릇 (높음, 낮음)
    "C": ("숫자를 먼저 놓고 말은 아낀다. 문장이 짧고 각주를 빠뜨리지 않는다", "생각이 흘러간 순서대로 쓴다. 곁가지가 하나쯤 있어도 지우지 않는다"),
    "E": ("옆 사람에게 설명하듯 쓴다. 독자에게 먼저 묻고 답한다", "말수가 적다. 꼭 필요한 문장만 남기고 수식어를 뺀다"),
    "O": ("남들이 이미 한 말을 피하고, 다르게 본 대목에서 글을 연다. 비유 대신 다른 회사의 사례를 가져온다", "익숙한 틀을 지킨다. 결론, 근거, 반론의 차례를 바꾸지 않는다"),
    "N": ("틀릴 수 있는 조건을 먼저 적고 나서 판단을 말한다. 단정하는 말을 꺼린다", "판단을 앞에 두고 흔들리지 않는다. 단서는 한 번만 단다"),
    "A": ("반대 의견을 공정하게 소개한 뒤 자기 생각을 말한다", "돌려 말하지 않는다. 동의하지 않는 것은 동의하지 않는다고 쓴다")}


def pen(i):
    """이 사람의 글버릇. 성격에서 두드러진 두 축과 말버릇, 일하는 방식에서 나온다."""
    p = people().get(i)
    if not p:
        return {}
    t = p["tr"]
    top = sorted(PEN, key=lambda k: (-abs(t[k] - .5), sum(map(ord, p.get("pid", i) + k)) % 97))[:2]
    d = p.get("tendency") or {}
    return {"habits": [PEN[k][0 if t[k] >= .5 else 1] for k in top], "personality": p["personality"], "work_style": p["work_style"], "strength": p["strength"], "quirk": p["quirk"], "chart": CHART[chart(i)] + (f". 손이 가는 모양은 {KINDS[style(i)]}" if chart(i) else ""),
            "length": "짧게 쓴다" if "한 장" in p["work_style"] or t["E"] < .4 else "길어도 끝까지 푼다" if t["C"] > .7 or "깊게" in p["work_style"] else "내용이 정하는 만큼 쓴다",
            "lean": ("밝게 읽는 편" if d.get("optimism", 0) > .2 else "어둡게 읽는 편" if d.get("optimism", 0) < -.2 else "치우치지 않는 편") + ", " + ("추세를 따른다" if d.get("trend", 0) > 0 else "추세를 의심한다")}


def chart(i):
    """그래프를 얼마나 쓰고 바라는가 (성격과 취미). 2 즐겨 쓴다, 1 필요하면, 0 글로 쓴다"""
    p = people().get(i)
    if not p:
        return 1
    v = (p["tr"]["O"] - .5) + (p["tr"]["C"] - .5) * .6 + .2 * bool(set(p["hobby"]) & {"필름 카메라", "미술관 순례", "서예", "퍼즐"}) + (sum(map(ord, p.get("pid", i) + "그림")) % 9 - 4) * .05
    return 2 if v > .2 else 0 if v < -.05 else 1


KINDS = {"숫자": "막대·세로막대와 표", "최악": "범위", "새로움": "묶음·도넛처럼 남들이 잘 안 쓰는 모양", "직설": "막대 하나", "대화": "선과 비중", "근거": "표와 판정"}


CHART = ["그래프보다 문장으로 설명한다. 꼭 필요할 때만 그래프를 넣는다", "비교나 추이가 핵심일 때 그래프를 하나쯤 넣는다", "숫자를 늘어놓기보다 그림으로 보여 주는 것을 좋아한다. 비교와 추이는 그래프로 넣는다"]


def line(boss, part, seed, **kw):
    """part: 5 묻는 말투, 6 받아들일 때"""
    o = STYLES[style(boss)][part]
    return o[sum(map(ord, boss + seed)) % len(o)].format(**kw)


def history():
    """(상사, 작성자, 지적) 목록. 실제 결재 기록에서만 읽는다."""
    if "h" not in _c:
        out = []
        for p in (DATA / "reports").rglob("*.json"):
            if {"_held", "decide"} & set(p.parts):
                continue
            f = read_json(p) or {}
            for s in f.get("approval") or f.get("steps") or []:
                out += [(_who(s["who"], f["date"]), _who(f["author"], f["date"]), o["text"], f["id"], f["date"]) for o in s.get("opinions", []) if o.get("text")]
        _c["h"] = out
    return _c["h"]


def _who(i, d=None):
    """그날 그 자리에 있던 사람. 배운 것은 자리가 아니라 사람에게 남는다."""
    import datetime as dt
    import people as pe
    from common import now_kst
    if "m" not in _c:
        _c["m"] = pe.ledger()
    return pe.seated(dt.date.fromisoformat(d[:10]) if d else now_kst().date(), _c["m"]).get(i, i) if _c["m"] else i


def learned(boss, author, q, rid=None):
    boss, author = _who(boss), _who(author)
    h = [x for x in history() if x[0] == boss and x[2] == q and x[3] != rid]
    return any(x[1] == author for x in h) or len(h) >= 3


def brief(boss, author, rid=None):
    """작성자가 그 상사에게 올리기 전에 떠올리는 것. 에이전트에게도 그대로 준다."""
    k, seen, at, boss, author = style(boss), {}, boss, _who(boss), _who(author)
    for b, a, q, r, d in history():
        if b == boss and r != rid:
            seen.setdefault(q, [0, 0])[0 if a == author else 1] += 1
    top = sorted(seen.items(), key=lambda x: (-x[1][0], -x[1][1]))[:4]
    return {"boss": at, "style": k, "looks_for": STYLES[k][2], "chart": ["그래프를 따로 찾지 않는다", "그래프는 있으면 본다", "숫자만 늘어놓은 글은 그래프로 보여 달라고 한다"][chart(boss)], "past": [{"q": q, "mine": n[0], "peers": n[1]} for q, n in top]}
