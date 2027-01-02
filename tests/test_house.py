"""회사 판단: 성격과 관계가 실제로 가중에 들어가고, 정해 둔 한도를 넘지 않는지."""
import pathlib
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import house


class HouseTest(unittest.TestCase):
    S = {i: {"title": i, "tendency": {"optimism": o}} for i, o in (("a", .8), ("b", -.8), ("c", 0))}

    def run_(self, tilts, rel=None, stress=None, traits=None):
        vs = [{"id": i, "tilt": t} for i, t in tilts.items()]
        return {v["id"]: v for v in house.factors(vs, self.S, traits or {}, stress or {}, rel or {})}

    def test_personality(self):
        v = self.run_({"a": 1, "b": 1, "c": 0})
        self.assertLess(v["a"]["adj"], 1)  # 늘 낙관적인 사람의 상향은 덜어 본다
        self.assertGreater(v["b"]["adj"], 1)
        self.assertEqual(v["c"]["adj"], 0)
        self.assertLess(self.run_({"c": 1}, stress={"c": .9}, traits={"c": {"N": .9}})["c"]["q"], 1)

    def test_relations(self):
        q = lambda b, aff, riv: self.run_({"a": 1, "b": b}, {"a|b": {"aff": aff, "riv": riv}})["a"]["q"]
        self.assertLess(q(1, 70, 4), 1)
        self.assertGreater(q(1, 30, 20), 1)
        self.assertGreater(q(-1, 70, 4), 1)

    def test_limits(self):
        v = self.run_({"a": -2, "b": 2, "c": 2}, stress={"a": 1}, traits={"a": {"N": 1, "E": 0, "C": 0}})
        for x in v.values():
            self.assertTrue(.7 <= x["q"] <= 1.3 and -2 <= x["adj"] <= 2)


class TargetTest(unittest.TestCase):
    """회사의 목표가는 가격 하나다: 기준 예측에 담당자들이 낸 목표가를 얹는다."""
    def issue(self, views):
        import json
        import tempfile
        from unittest import mock
        import improve
        import quant
        row = lambda hz, h, sig: {"key": f"X|{hz}", "hz": hz, "label": hz, "stage": "정기", "as_of": "2027-01-04", "target": h, "base": 100.0, "median": 102.0, "p_up": 55, "sigma": sig}
        L = [row("1m", "2027-02-04", .1), row("6m", "2027-07-02", .2), row("12m", "2028-01-04", .3), row("3y", "2030-01-04", .6)]
        with tempfile.TemporaryDirectory() as d, mock.patch.object(house, "ROOT", pathlib.Path(d)), mock.patch.object(quant, "read_ledger", lambda t: L), mock.patch.object(improve, "state", lambda: {"tilt_scale": 1.0}):
            n = len(house.issue({"ticker": "X", "market": "US"}, views))
            self.assertEqual(len(house.issue({"ticker": "X", "market": "US"}, views)), 0)  # 그날의 목표가는 하루에 한 번 정한다
            return n, house.latest("X")

    def v(self, i, target, w=1, tilt=1):
        return {"id": i, "tilt": tilt, "target": target, "adj": tilt, "w": w, "q": 1, "why": [], "reason": "r", "at": "2027-01-04"}

    def test_one_price(self):
        n, L = self.issue({("X", "12m"): [self.v("a", 130), self.v("b", 120)]})
        self.assertEqual(n, 4)
        self.assertAlmostEqual(L["12m"]["median"], (130 * 120) ** .5, places=1)
        self.assertEqual(L["12m"]["quant"]["median"], 102)
        self.assertGreater(L["12m"]["p_up"], 55)
        self.assertTrue(102 < L["1m"]["median"] < L["6m"]["median"] < L["12m"]["median"] <= L["3y"]["median"])  # 기간 사이에 지그재그가 없다
        B = L["12m"]["bands"]
        self.assertTrue(B["30"][0] < B["10"][0] < B["5"][0] < L["12m"]["median"] < B["5"][1] < B["10"][1] < B["30"][1])

    def test_reasons_add_up_to_the_move(self):
        import agents
        a, b = {**self.v("a", 130), "drivers": {"사업·기술": 20, "수요·공급": 12, "이미 들어간 기대": -4.5}}, self.v("b", 120)
        r = self.issue({("X", "12m"): [a, b]})[1]["12m"]
        self.assertAlmostEqual(sum(r["drivers"].values()), (r["median"] / 102 - 1) * 100, delta=.3)  # 나눈 까닭의 합이 실제로 옮긴 폭이다
        self.assertLess(r["drivers"]["이미 들어간 기대"], 0)
        T = {"X": {"12m": {"base": 100.0, "quant": 100.0}}}
        f = lambda d: agents.view({"ticker": "X", "hz": "12m", "reason": "r", "target": 120, "drivers": d}, T).get("drivers")
        self.assertEqual(f({"사업·기술": 15, "수요·공급": 5, "운": 9}), {"사업·기술": 15, "수요·공급": 5})
        self.assertIsNone(f({"사업·기술": 60}))  # 합이 맞지 않으면 받지 않는다

    def test_price_revised_in_the_approval_line(self):
        import datetime as dt
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as d, mock.patch.object(house, "ROOT", pathlib.Path(d)), mock.patch.object(house, "latest", lambda t: {"12m": {"base": 100, "quant": {"median": 102}}}):
            house.revise({"author": "a", "tickers": ["X"], "id": "n"}, 118, "수요를 낮춰 잡았다", "2027-01-04T07:45+09:00")
            house.revise({"author": "a", "tickers": ["X"], "id": "n"}, 9000, "잘못 쓴 값", "2027-01-04T07:46+09:00")
            self.assertEqual([(v["target"], v["tilt"]) for v in house.revised(dt.date(2027, 1, 5))["2027-01-04"]], [(118, 2)])
            self.assertEqual(house.revised(dt.date(2027, 3, 5)), {})

    def test_price_in_the_text_follows(self):
        import quant
        L = lambda m, p: {"12m": {"base": 100.0, "median": m, "p_up": p, "bands": quant.bands(m, .3), "quant": {"median": 102.0}}}
        old, new = L(120.0, 66), L(112.5, 61)
        x = "엑스: 12개월 목표가 $120.00, 수요가 앞선다\n목표가는 $120.00다. 지금 가격보다 20.0% 높다 [1]. 그때 올라 있을 확률은 66%다. 매출은 66% 늘었다.\n| 12개월 후 | $120.00 | +20.0% | 66% |\n산식은 $102.00다."
        y = house.swap(x, old, new, "USD")
        self.assertNotIn("$120.00", y)
        self.assertIn("목표가는 $112.50다. 지금 가격보다 12.5% 높다 [1]. 그때 올라 있을 확률은 61%다. 매출은 66% 늘었다.", y)
        self.assertIn("| 12개월 후 | $112.50 | +12.5% | 61% |\n산식은 $102.00다.", y)

    def test_limit_and_no_views(self):
        self.assertAlmostEqual(self.issue({("X", "12m"): [self.v("a", 390)]})[1]["12m"]["median"], 102 * 2.718281828 ** .75, places=1)  # 산식에서 2.5 시그마보다 먼 값만 거른다
        n, L = self.issue({})
        self.assertEqual((n, L["12m"]["median"]), (0, 102.0))

    def test_agent_target_is_checked(self):
        import agents
        T = {"X": {"12m": {"base": 100.0, "quant": 102.0}}}
        f = lambda **k: agents.view({"ticker": "X", "hz": "12m", "reason": "이익이 는다", **k}, T)
        self.assertEqual((f(target="$125.5")["target"], f(target=125.5)["tilt"], f(target=98)["tilt"]), (125.5, 2, -1))
        self.assertNotIn("target", f(target=9000, tilt=1))  # 잘못 쓴 가격
        self.assertIsNone(f(target="많이"))
        q = lambda **k: agents.view({"ticker": "X", "hz": "12m", "reason": "변동성이 준다", **k}, T, "quant_2")
        self.assertEqual((q(width=.2)["width"], f(width=.8)), (.7, None))  # 범위의 폭은 퀀트팀만, 한도 안에서

    def test_quant_team_sets_the_width(self):
        w = {"id": "quant_2", "tilt": 0, "width": .8, "adj": 0, "w": 5, "q": 1, "why": [], "reason": "r", "at": "2027-01-04"}
        a, b = self.issue({("X", "12m"): [self.v("a", 130)]})[1]["12m"], self.issue({("X", "12m"): [self.v("a", 130), w]})[1]["12m"]
        self.assertEqual(a["median"], b["median"])  # 폭만 말한 사람은 가격을 옮기지 않는다
        self.assertGreater(b["lo"], a["lo"])

    def test_meeting_only_when_needed(self):
        from unittest import mock
        import target
        S = [{"ticker": "X", "name": "엑스", "currency": "USD", "senior": "a"}]
        with mock.patch.object(house, "latest", lambda t: {"12m": {"quant": {"median": 100}, "sigma": .3}}):
            self.assertEqual(target.agenda({("X", "12m"): [self.v("a", 102)]}, S), [])
            self.assertEqual(target.agenda({("X", "12m"): [self.v("a", 102), self.v("b", 125)]}, S)[0]["calls"][0]["id"], "b")


class PenTest(unittest.TestCase):
    """윗사람 이름의 공지를 누가 쓰나: 성격과 공지의 종류를 따른다."""
    def who(self, E, C, routine=False, free=True):
        from types import SimpleNamespace as N
        import society
        sent = []
        D = N(S={"chairman": {"title": "회장"}, "chair_sec3": {"title": "업무 보고 비서"}}, tr={"chairman": {"E": E, "C": C}}, free=lambda *a: free, dm=lambda *a, **k: sent.append(a))
        return society.pen(D, "chairman", 500, "서한", routine), len(sent)

    def test_pen(self):
        self.assertEqual(self.who(.75, .5), ("회장", 0))
        self.assertEqual(self.who(.5, .75), ("업무 보고 비서 초안, 회장 수정", 1))
        self.assertEqual(self.who(.5, .5), ("업무 보고 비서", 1))
        self.assertEqual(self.who(.75, .75, routine=True), ("업무 보고 비서", 1))
        self.assertEqual(self.who(.5, .5, free=False), ("회장", 0))  # 비서가 자리에 없으면 직접 쓴다


class TalksTest(unittest.TestCase):
    """직원은 자기가 나눈 대화만 이어받는다."""
    def test_own_only(self):
        import datetime as dt
        from unittest import mock
        import agents
        y = dt.date(2027, 1, 4)
        rec = {"events": {"demo": [{"t": "1", "type": "coffee", "actor": "a", "target": "pantry", "with": ["b"], "dlg": [["0", "바둑 두셨어요?"], ["1", "졌어요."]]}]},
               "days": {"messenger": [{"t": "2", "th": "2", "ch": "dm:b|c", "from": "b", "text": "비밀입니다"}, {"t": "3", "th": "2", "ch": "dm:b|c", "from": "c", "text": "네"}]}}
        S = {k: {"title": k.upper()} for k in "abc"}
        with mock.patch.object(agents, "read_json", lambda p: rec[p.parent.name] if p.stem == y.isoformat() else None), mock.patch.object(agents, "pid", lambda i, d=None: i), mock.patch.object(agents.people, "seat_of", lambda w, d=None: w), mock.patch.dict(agents._talk, clear=True):
            got = {i: agents.talks(i, y + dt.timedelta(days=1), S) for i in "abc"}
        self.assertEqual([x["with"] for x in got["a"]], [["B"]])
        self.assertEqual(got["a"][0]["talk"], ["나: 바둑 두셨어요?", "B: 졌어요."])
        self.assertNotIn("비밀", str(got["a"]))
        self.assertEqual(len(got["b"]), 2)


class AgainTest(unittest.TestCase):
    """반려된 보고는 그날 다시 올라간다."""
    def test_rereport(self):
        import society
        d = "2027-01-04"
        E = [{"t": f"{d}T09:17+09:00", "type": "reject", "actor": "cio", "target": "h", "dur": 2}, {"t": f"{d}T11:01+09:00", "type": "coffee", "actor": "h", "with": ["x"], "dur": 10}]
        society.again(E, d, f"{d}T11:00", 11 * 60 + 20)
        self.assertEqual([(e["type"], e["t"][11:16]) for e in E[-2:]], [("report", "11:11"), ("approve", "11:16")])
        n = len(E)
        society.again(E, d, f"{d}T11:20", 11 * 60 + 30)
        self.assertEqual(len(E), n)  # 한 번이면 된다
        late = [{"t": f"{d}T17:30+09:00", "type": "reject", "actor": "cio", "target": "h"}]
        society.again(late, d, f"{d}T17:30")
        self.assertEqual(len(late), 1)


class RefillTest(unittest.TestCase):
    """빠진 한 마디를 원문으로 채운다."""
    def test_refill(self):
        import society
        m = lambda t, w, x: {"t": f"2027-01-01T{t}+09:00", "th": "16:04", "ch": "dm:a|b", "from": w, "to": "a" if w == "b" else "b", "text": x}
        said = [("b", "a", [["me", "첫 안건을 유가로 바꾸면 어떨까요?"], ["you", "이유를 한 문장으로 주십시오."], ["me", "유가가 오늘 가장 큰 움직임이라서입니다."], ["you", "…받아들이겠습니다."], ["me", "고맙습니다, 지사장님."]])]
        base = lambda: [m("16:04", "b", "첫 안건을 유가로 바꾸면 어떨까요?"), m("16:05", "a", "이유를 한 문장으로 주십시오."), m("16:07", "a", "…받아들이겠습니다.")]
        L = society.refill(base(), said, True)
        self.assertEqual([(x["from"], x["t"][11:16]) for x in L], [("b", "16:04"), ("a", "16:05"), ("b", "16:06"), ("a", "16:07")])  # 진행 중인 날의 끝말은 기다린다
        self.assertEqual(len(society.refill(base(), said, False)), 5)
        self.assertEqual(len(society.refill(society.refill(base(), said, False), said, False)), 5)  # 두 번 채우지 않는다


class PartyTest(unittest.TestCase):
    """HR의 행사와 옥상정원."""
    def test_calendar_is_not_crowded(self):
        import party
        D = sorted(party.fixed(2027))
        self.assertTrue(all(d.weekday() < 5 for d in D))
        self.assertGreaterEqual(min((b - a).days for a, b in zip(D, D[1:])), 4)  # 한 주에 하나

    def test_venue_follows_the_weather(self):
        from types import SimpleNamespace as N
        from unittest import mock
        import datetime as dt
        import garden
        import party
        e = {"kind": "mingle", "place": "any", "m": 990}
        at = lambda temp, **w: N(day=dt.date(2027, 5, 20), mk={"wx": {"temp": temp, **w}})
        with mock.patch.object(garden, "opened", lambda *a: True):
            self.assertEqual(party.venue(at(12), e)[0], party.ROOF)
            self.assertEqual(party.venue(at(12, rain=True), e)[0], party.HALL)
            self.assertEqual(party.venue(at(-9), e)[0], party.HALL)
            self.assertEqual(party.venue(at(12), {**e, "place": "hall"})[0], party.HALL)
        with mock.patch.object(garden, "opened", lambda *a: False):
            self.assertEqual(party.venue(at(12), e)[0], party.HALL)

    def test_weather_feels_different(self):
        from types import SimpleNamespace as N
        import datetime as dt
        import garden
        D = N(day=dt.date(2027, 1, 20), mk={"wx": {"temp": -9}}, S={"a": {"personality": ["대담함"], "hobby": ["등산"]}, "b": {"personality": ["차분함"], "hobby": []}})
        self.assertGreater(garden.comfort(D, "a"), garden.comfort(D, "b"))
        D.mk["wx"]["snow"] = True
        self.assertEqual(garden.comfort(D, "b"), 0)


class LearnTest(unittest.TestCase):
    """교육은 사람마다 다르게 남고, 배운 사람은 내기 전에 점검하고, 지적은 다음 교육에서 고쳐진다."""
    def day(self, O=.8, C=.8, stress=.2):
        from types import SimpleNamespace as N
        import datetime as dt
        ids = [f"p{k}" for k in range(12)] + ["hr_2", "hr_0", "brief_2"]
        seen = N(msgs=[], notices=[])
        D = N(S={i: {"title": i, "personality": ["꼼꼼함"]} for i in ids}, A={i: {"stress": stress, "ok": 0, "no": 0, "rep": 50, "mood": .6} for i in ids}, tr={i: {"O": O, "C": C, "A": .5, "E": .5, "N": .5} for i in ids}, ai={}, st={}, wd=2,
              day=dt.date(2027, 1, 6), notices=seen.notices, free=lambda *a: True, add=lambda *a, **k: None, say=lambda *a, **k: None, dm=lambda *a, **k: seen.msgs.append(a))
        return D, ids[:12]

    def test_it_sticks_differently(self):
        import learn
        got = {}
        for name, kw in (("open", {}), ("tired", {"stress": .8}), ("closed", {"O": .25, "C": .3})):
            D, T = self.day(**kw)
            learn.teach(D, "출처 표기와 근거 등급", "brief_2", T, "")
            got[name] = sum(D.A[i]["skill"].get("근거 적기", 0) for i in T)
        self.assertGreater(got["open"], got["closed"])
        self.assertEqual(got["tired"], 0)

    def test_survey_makes_the_next_one_better(self):
        import datetime as dt
        import learn
        D, T = self.day()
        learn.teach(D, "출처 표기와 근거 등급", "brief_2", T, "")
        self.assertEqual(len(D.st["edu"]["ask"][0]["score"]), 12)
        self.assertGreater(learn.ready(D, "p0"), 0)
        D.day = dt.date(2027, 1, 7)
        learn.review(D)
        self.assertGreater(D.st["edu"]["q"]["hr_2"], .5)
        self.assertEqual(D.st["edu"]["ask"], [])
        self.assertIn("5점 만점에", D.notices[0]["title"])

    def test_agent_answer_comes_first(self):
        import learn
        D, T = self.day()
        D.ai = {"p0": {"survey": {"score": 1, "good": "", "fix": "사례가 하나도 없었습니다."}}}
        learn.teach(D, "출처 표기와 근거 등급", "brief_2", T, "")
        x = D.st["edu"]["ask"][0]
        self.assertEqual(x["score"][0], 1)
        self.assertIn(("사례", "사례가 하나도 없었습니다."), x["fix"])


class DutyTest(unittest.TestCase):
    """주말에도 층마다, 지사마다 한 사람은 있다."""
    def test_one_per_place(self):
        from types import SimpleNamespace as N
        import duty
        from common import COMPANY, read_json
        S = {s["id"]: s for s in read_json(COMPANY / "roster.json")["staff"]}
        D = N(S=S, A={i: {"stress": .2} for i in S})
        taken = set()
        a, b = duty.pick(D, "2027-01-09", taken), duty.pick(D, "2027-01-10", taken)
        P = duty.places(S)
        for got in (a, b):
            self.assertEqual(sorted(next(p for p, ids in P.items() if i in ids) for i in got), sorted(P))  # 빠진 곳도 겹친 곳도 없다
            self.assertFalse([i for i in got if S[i]["rank"] in duty.TOP or S[i].get("nights")])
        self.assertFalse(set(a) & set(b))  # 이틀을 서지 않는다
        self.assertFalse({*a, *b} & set(duty.pick(D, "2027-01-16", set())) & {i for i in S if len([j for j in P[next(p for p, ids in P.items() if i in ids)] if S[j]["rank"] not in duty.TOP]) > 6})  # 적게 선 사람부터


class CallTest(unittest.TestCase):
    """쉬는 날 급한 일이 나면 당직이 담당자를 부른다. 일이 실제로 끝나야 끝났다고 답한다."""
    def test_called_once_and_done_only_with_proof(self):
        import datetime as dt
        import business
        import duty
        import newsroom
        import statements
        from common import COMPANY, KST, read_json
        from unittest import mock
        stocks = read_json(COMPANY / "universe.json")["stocks"]
        s = next(x for x in stocks if x["ticker"] == "TSLA")
        box, biz = {}, {"items": [{"h": "a", "on": "2027-01-09", "fact": "옛것"}]}
        real = read_json
        st = {"weekend": {"days": {"2027-01-10": ["comp_1"]}, "why": {"comp_1": "주말 당직 (9F)"}}}
        rd = lambda p: box.get("v") if p == duty.CALLS else st if p.name == "state.json" else biz if p.parent == business.ROOT else real(p)
        news = lambda t, since="": [{"at": "2027-01-09", "title": "Tesla Fourth Quarter 2026 Production, Deliveries", "url": "https://x/1", "who": "테슬라"}, {"at": "2027-01-09", "title": "Tesla opens a cafe", "url": "https://x/2", "who": "테슬라"}] if t == "TSLA" else []
        at = lambda h, d=10: dt.datetime(2027, 1, d, h, 0, tzinfo=KST)
        with mock.patch.object(duty, "read_json", rd), mock.patch.object(duty, "write_json", lambda p, v: box.update(v=v)), mock.patch.object(newsroom, "load", news), mock.patch.object(statements, "load", lambda: {}):
            self.assertEqual(duty.watch(at(8), stocks), 0)        # 당직이 나오기 전
            self.assertEqual(duty.watch(at(13, 11), stocks), 0)   # 평일
            self.assertEqual((duty.watch(at(13), stocks), duty.watch(at(14), stocks)), (1, 0))  # 같은 일로 두 번 부르지 않는다
            c = duty.calls("2027-01-10")[0]
            self.assertEqual((c["who"], c["duty"], "done" in c), (s["team"][2], "comp_1", False))
            biz["items"].insert(0, {"h": "b", "on": "2027-01-10", "fact": "인도량은 1대다"})
            self.assertEqual(duty.watch(at(15), stocks), 1)
            self.assertEqual(duty.calls("2027-01-10")[0]["done"]["fact"], "인도량은 1대다")


class RemarkFitTest(unittest.TestCase):
    """공지의 댓글은 그 팀에 맞는 말이다."""
    def test_queue_talk_only_where_people_queue(self):
        import remarks
        n = {"title": "[인사] 퀀트팀 직원 4명 채용", "comments": [{"text": "퀀트팀에 줄이 좀 짧아지겠네요.", "re": [{"text": "저도 그러기를 바라고 있습니다."}]}]}
        remarks.proper(n)
        self.assertNotIn("줄", n["comments"][0]["text"])
        c = {"title": "[인사] 6F AURUM 카페 2호점 직원 1명 채용", "comments": [{"text": "AURUM 카페 2호점에 줄이 좀 짧아지겠네요."}]}
        remarks.proper(c)
        self.assertIn("줄", c["comments"][0]["text"])
        quant = next(x for x in remarks.TOPIC if __import__("re").search(x[0], "퀀트팀 직원 4명 채용"))
        self.assertFalse([a for v in quant[2].values() for a, _ in v if "줄이" in a or "옆자리" in a])

class SkillTest(unittest.TestCase):
    """누구의 눈이 맞았는지 배운다: 적으면 조금만, 쌓이면 더. 한도는 0.5~1.8배."""
    def test_learning(self):
        import house
        win = [{"id": "a", "driver": "사업·기술", "gain": .5, "in5": 1, "base5": 0, "in20": 1, "base20": 0}]
        lose = [{"id": "b", "driver": "위험", "gain": -.5, "in5": 0, "base5": 1, "in20": 0, "base20": 1}]
        few, many = house.skill(win + lose, "id"), house.skill((win + lose) * 30, "id")
        self.assertTrue(1 < few["a"] < 1.3 and .7 < few["b"] < 1)
        self.assertEqual((many["a"], many["b"]), (1.8, .5))
        self.assertGreater(house.skill(win * 10, "driver")["사업·기술"], 1.4)


class PatientTest(unittest.TestCase):
    def test_retry_busy_not_blocked(self):
        import urllib.error
        import feeds
        n = []
        def busy():
            n.append(1)
            if len(n) < 3:
                raise urllib.error.HTTPError("u", 503, "busy", {}, None)
            return "ok"
        def blocked():
            n.append(1)
            raise urllib.error.HTTPError("u", 403, "no", {}, None)
        with mock.patch.object(feeds.time, "sleep"):
            self.assertEqual((feeds.patient(busy), len(n)), ("ok", 3))
            n.clear()
            self.assertRaises(urllib.error.HTTPError, feeds.patient, blocked)
            self.assertEqual(len(n), 1)  # 막는 곳은 다시 두드리지 않는다



class InterimTest(unittest.TestCase):
    """중간 점검: 만기 전에 그날까지 와 있어야 할 자리와 견준다. 같은 의견은 한 번만, 만기가 지난 것은 빼고."""
    def test_progress(self):
        import datetime as dt
        days = [(dt.date(2027, 1, 1) + dt.timedelta(days=k)).isoformat() for k in range(20)]
        row = {"ticker": "X", "hz": "1m", "as_of": "2027-01-01", "target": "2027-01-29", "base": 100, "baseline": {"median": 101}, "views": [{"id": "a", "target": 120, "at": "1"}, {"id": "b", "target": 90, "at": "1"}, {"id": "c", "target": 101, "at": "1"}]}
        with mock.patch.object(house.market, "load", lambda t: {"d": days, "c": [100 + k / 2 for k in range(20)]}), mock.patch.object(house, "read", lambda t: [row, {**row, "as_of": "2027-01-02"}]):
            got = house.interim([{"ticker": "X"}], 14, dt.date(2027, 1, 20))
            self.assertEqual([(x["id"], x["on"], x["closer"], x["side"]) for x in got], [("a", "2027-01-15", True, True), ("b", "2027-01-15", False, False)])
            self.assertEqual(house.interim([{"ticker": "X"}], 14, dt.date(2027, 1, 14)), [])


if __name__ == "__main__":
    unittest.main()
