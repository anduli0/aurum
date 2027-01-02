"""옥상정원. 건물관리본부가 설계하고, 외부 조경 업체가 지어(works.py) 연다. 연 뒤에는 날씨와 성격에 따라 쉬고, 바람을 쐬고, 커피를 들고 올라간다.

- 공사는 건물관리본부장이 처음 출근한 날 시작해 근무일마다 한 단계씩 나아간다 (STEPS). 화면은 그 시각의 단계를 그린다.
- 정원의 꽃과 이름은 본부장의 성격이 정한다 (STYLE).
- 올라갈지는 에이전트가 정한 것(결정의 roof)이 먼저고, 없으면 성격과 취미를 따른다. 끝까지 안 가는 사람도 있다."""
import datetime as dt

import needs
from common import COMPANY, read_json, rng, write_json

STEPS = [("설계", 16, "옥상정원 설계안을 확정했습니다."), ("바닥", 17, "방수를 마치고 나무 데크를 깔았습니다."), ("식재", 17, "흙을 올리고 나무와 꽃을 심고 연못에 물을 댔습니다."), ("마감", 17, "벤치와 탁자를 놓고 줄전구를 달았습니다."), ("개소", 11, "옥상정원을 열었습니다.")]
STYLE = {"숲": ("바람의 숲", "자작나무와 들꽃을 섞어 심어 숲길처럼 걷게 합니다.", {"호기심 많음", "엉뚱함", "자유분방", "섬세함", "낙천적"}),
         "뜰": ("고요한 뜰", "소나무와 이끼, 얕은 연못으로 조용히 앉아 있을 자리를 먼저 냅니다.", {"차분함", "과묵함", "수줍음", "신중함", "원칙주의", "냉철함", "모범생"}),
         "꽃": ("햇살 정원", "수국과 장미를 둘러 심고 여럿이 앉을 탁자를 넉넉히 둡니다.", {"사교적", "다정함", "수다쟁이", "열정적", "유머러스", "카리스마"})}
WARM = [-1, 2, 8, 15, 20, 25, 27, 28, 24, 17, 9, 1]  # 서울의 달마다 낮 기온 (그날의 날씨 자료가 없을 때만 쓴다)
OUT = {"러닝", "새벽 러닝", "마라톤", "등산", "식물 키우기", "필름 카메라", "테니스", "골프", "요트"}


def team(S):
    return [i for i in S if S[i]["dept"] == "건물관리"]


def style(S):
    lead = next(iter(team(S)), None)
    P = set(S[lead]["personality"]) if lead else set()
    return max(STYLE, key=lambda k: (len(P & STYLE[k][2]), k == "숲"))


def plan():
    """공사 일정 [(날짜, 시, 이름, 한 일)]. 첫날은 건물관리본부장이 처음 출근하는 날이다."""
    h = next((h for h in needs.load() if h["id"] == "facility_desk_f0"), None)
    if not h:
        return []
    d, out = dt.date.fromisoformat(h["start"]), []
    for k, (name, hour, did) in enumerate(STEPS):
        out.append((needs.workday(d, k), hour, name, did))
    return out


def opened(day, m=1439):
    P = plan()
    return bool(P) and (day, m) >= (P[-1][0], P[-1][1] * 60)


def outdoors(D):
    """(낮 기온 어림, 밤사이 눈비가 왔나). 새벽 기온에서 낮은 여덟 도쯤 오른다."""
    w = D.mk.get("wx")
    return (w["temp"] + 8, bool(w.get("snow") or w.get("rain"))) if w else (WARM[D.day.month - 1], False)


def comfort(D, i):
    """0~1: 오늘 날씨가 이 사람에게 밖에 나가 있기 좋은 정도. 추위를 반기는 사람, 비와 눈을 보러 나가는 사람, 더위를 못 참는 사람이 있다."""
    (t, wet), P, h = outdoors(D), set(D.S[i]["personality"]), sum(map(ord, i)) % 5
    hardy = bool(P & {"대담함", "뚝심", "끈질김"} or set(D.S[i].get("hobby") or []) & {"마라톤", "등산", "새벽 러닝", "러닝"})
    if wet:  # 눈비가 온 날: 대개 쉬고, 엉뚱하거나 감성적인 몇 사람만 잠깐 본다
        return .35 if P & {"엉뚱함", "섬세함", "낙천적", "자유분방"} and t > -8 else 0
    t += (6 if hardy else 0) if t < 12 else (-3 if hardy else 3 if h == 0 else 0)  # h == 0: 더위를 많이 탄다
    return 0 if t < -7 else .12 if t < 0 else .3 if t < 6 else .6 if t < 12 else 1 if t <= 27 else .45 if t <= 31 else .15


def likes(D, i):
    """0~1: 이 사람이 옥상을 찾는 정도. 스스로 정한 것이 있으면 그것을 따른다."""
    a = D.ai.get(i, {})
    if a.get("roof") is not None:
        return .95 if a["roof"] else 0
    s, t = D.S[i], D.tr[i]
    v = .12 + .5 * max(0, t["O"] - .4) + .25 * t["E"] + (.3 if set(s.get("hobby") or []) & OUT else 0) - .25 * max(0, t["C"] - .6)
    return 0 if t["O"] <= .5 and sum(map(ord, i)) % 4 == 0 else min(.9, max(0, v))  # 밖에 나가는 것을 즐기지 않는 사람도 있다


def goes(D, g, m):
    """이 사람(들)이 지금 옥상으로 갈까."""
    return opened(D.day, m) and rng("roof", D.day.isoformat(), g[0], m).random() < 1.3 * sum(likes(D, i) * comfort(D, i) for i in g) / len(g)


def build(D):
    """공사 날의 장면: 본부장이 이끌고 설계, 바닥, 식재, 마감을 하루 한 단계씩 한다."""
    k = next((k for k, x in enumerate(plan()) if x[0] == D.day), None)
    T = team(D.S)
    if k is None or not T:
        return
    S, lead, (_, hour, name, did) = D.S, T[0], plan()[k]
    nm, idea, _ = STYLE[style(S)]
    if k == 0 and "hr_0" in S:
        D.memo(10 * 60 + 20, "hr_0", lead, "옥상정원 조성", "오너 지시입니다. 옥상에 직원들이 쉴 정원을 만듭니다. 설계와 감독을 건물관리본부에 맡기겠습니다. 공사는 외부 업체를 쓰셔도 됩니다. 이번 주 금요일에 열 수 있을까요?")
        D.memo(10 * 60 + 42, lead, "hr_0", "Re: 옥상정원 조성", "맡겠습니다. 우리에게는 장비와 인부가 없으니 오늘 조경 업체 세 곳의 견적을 받겠습니다. 내일부터 하루에 한 공정씩 올리고, 현장은 저희가 지키겠습니다.")
    talk = [["A", f"이름은 '{nm}'으로 하겠습니다. {idea}"], ["0", "앉는 자리는 햇볕 드는 쪽으로 몰겠습니다."], ["A", "잔디 마당은 비워 둡시다. 행사 날에는 거기에 무대를 놓으면 됩니다."], ["1", "옥상 하중과 배수부터 재 보겠습니다."]] if k == 0 else \
           [["A", ["", "배수구부터 막히지 않게 봅시다.", "큰 나무는 기둥 위쪽에만 심겠습니다.", "전선은 데크 밑으로 숨깁시다.", "문 열기 전에 난간을 한 번 더 흔들어 봅시다."][k]], ["0", ["", "물 흘려 보니 잘 빠집니다.", "바람막이도 같이 세웠습니다.", "불 켜 보겠습니다. 다 들어옵니다!", "이상 없습니다. 열어도 됩니다."][k]]]
    for L, dur in (((650, 665, 680, 560), 50), ((840, 860, 880, 900, 920), 60)) if k < 4 else (((580, 590, 600), 40),):  # 입사 인사나 교육이 겹치면 비는 시간으로 옮긴다
        m = next((m for m in L if D.free(lead, m, m + dur)), L[0])
        crew = [i for i in T if D.free(i, m, m + dur)]
        if crew and crew[0] == lead:
            D.add(m, "work_start", lead, "roof_garden", talk[0][1], dur=dur, tag=f"옥상정원 {name}" + (" 감독" if 0 < k < 4 else ""))
            for i in crew[1:]:
                D.add(m, "work_start", i, "roof_garden", ["도면을 현장에 맞춰 봅니다.", "치수를 다시 잽니다."][crew.index(i) % 2] if k == 0 else ["인부들 안전모부터 확인합니다.", "도면과 다른 곳이 없는지 봅니다."][crew.index(i) % 2] if k < 4 else did.replace("했습니다", "하는 중입니다"), dur=dur, tag=f"옥상정원 {name}")
    D.say(hour * 60, "인사", f"[건물관리] 옥상정원 {name}: {did}", T)
    if k == 0:
        rest = ", ".join(f"{d.month}월 {d.day}일 {n}" for d, _, n, _ in plan()[1:])
        D.notices.append({"t": f"{D.day.isoformat()}T{hour:02d}:00+09:00", "cat": "공간", "title": f"[건물관리] 옥상정원 '{nm}' 설계안", "body": f"{idea} 벽도 복도도 없이 한눈에 트인 정원 하나로 만듭니다. 행사가 있는 날에만 잔디 마당에 무대와 소품을 놓습니다. {rest} 순서로 진행합니다. 공사는 외부 조경 업체가 하고 건물관리본부가 감독합니다. 공사하는 동안에는 올라오지 말아 주세요."})
    if k == 4:
        D.notices.append({"t": f"{D.day.isoformat()}T{hour:02d}:00+09:00", "cat": "공간", "title": f"[건물관리] 옥상정원 '{nm}' 열었습니다", "body": "엘리베이터 RF에서 내리면 됩니다. 커피를 들고 올라와도 좋습니다. 눈이나 비가 온 날은 바닥이 미끄러우니 쉬어 갑니다.", "pin": (D.day + dt.timedelta(days=4)).isoformat()})


def export(api):
    S = {s["id"]: s for s in (read_json(COMPANY / "roster.json") or {"staff": []})["staff"]}
    known = bool(team(S))  # 본부장이 오기 전에는 이름이 정해지지 않았다
    write_json(api / "org" / "garden.json", {"style": style(S) if known else None, "name": STYLE[style(S)][0] if known else None, "steps": [{"at": f"{d.isoformat()}T{h:02d}:00", "name": n, "did": did} for d, h, n, did in plan()]})
