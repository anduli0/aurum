"""사람과 자리: 자리를 옮기면 기분·평판·관계가 사람을 따라가고, 한 자리에는 한 사람만 앉는다."""
import datetime as dt
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import people

D = dt.date
M = [{"pid": "a", "kind": "이동", "from": "a", "to": "b", "date": "2027-01-11"}, {"pid": "b", "kind": "이동", "from": "b", "to": "a", "date": "2027-01-11"},
     {"pid": "a", "kind": "계약 종료", "from": "b", "date": "2027-02-01"}, {"pid": "c", "kind": "승진", "from": "c", "to": "b", "date": "2027-02-01"}, {"pid": "c-new", "kind": "채용", "to": "c", "date": "2027-02-01"}]


class TestPeople(unittest.TestCase):
    def test_seated(self):
        self.assertEqual(people.seated(D(2027, 1, 10), M), {})
        self.assertEqual(people.seated(D(2027, 1, 11), M), {"a": "b", "b": "a"})
        self.assertEqual(people.seated(D(2027, 2, 1), M), {"a": "b", "b": "c", "c": "c-new"})
        self.assertEqual([people.seat_of("a", D(2027, 1, d), M) for d in (1, 20)] + [people.seat_of("a", D(2027, 2, 2), M)], ["a", "b", None])

    def test_sound(self):
        self.assertTrue(people.sound(M, list("abcd")))
        self.assertFalse(people.sound(M[:1], list("abcd")))  # a만 옮기면 한 자리에 두 사람
        self.assertFalse(people.sound(M[:3], list("abcd")))  # 떠난 사람이 자리에 남는다

    def test_state_follows_the_person(self):
        st = {"agents": {"a": {"rep": 1}, "b": {"rep": 2}, "c": {"rep": 3}, "d": {"rep": 4}}, "rel": {"a|d": {"aff": 9}, "b|c": {"aff": 5}}, "bonus": {"a": 7},
              "wishes": [{"by": "a"}, {"by": "c"}], "awards": [{"winners": [{"id": "a"}, {"id": "d"}]}]}
        with mock.patch.object(people, "ledger", lambda: M), mock.patch.object(people, "read_json", lambda *a: {"a": {"name": "에이"}}):
            people.reseat(st, D(2027, 1, 11))
            self.assertEqual((st["agents"]["a"]["rep"], st["agents"]["b"]["rep"]), (2, 1))
            self.assertEqual(st["rel"], {"b|d": {"aff": 9}, "a|c": {"aff": 5}})
            self.assertEqual((st["bonus"], st["wishes"]), ({"b": 7}, [{"by": "b"}, {"by": "c"}]))
            again = repr(st)
            self.assertEqual(repr(people.reseat(st, D(2027, 1, 12))), again)  # 두 번 옮기지 않는다
            people.reseat(st, D(2027, 2, 1))  # a는 떠나고 c가 그 자리로, c 자리는 새 사람
        self.assertEqual(st["agents"], {"a": {"rep": 2}, "b": {"rep": 3}, "d": {"rep": 4}})
        self.assertEqual(st["rel"], {"a|b": {"aff": 5}})
        self.assertEqual(st["awards"][0]["winners"], [{"id": None, "left": "에이"}, {"id": "d"}])

    def test_past(self):
        P = {i: {"name": i, "look": {}} for i in ("a", "b", "c", "c-new")}
        old = [(x["id"], x["until"], x["person"]["pid"]) for x in people.past(P, D(2027, 2, 1), M)]
        self.assertEqual(old, [("b", "2027-01-11", "b"), ("a", "2027-01-11", "a"), ("b", "2027-02-01", "a"), ("c", "2027-02-01", "c")])


class Schedule(unittest.TestCase):
    def test_cap(self):
        import needs
        H = [{"id": f"a{k}", "by": f"b{k}", "room": f"r{k}", "date": "2027-01-04"} for k in range(3)]
        new = [{"id": "n0", "by": "b0", "room": "r0", "date": "2027-01-04", "at": 600, "start": "2027-01-05"}, {"id": "n1", "by": "x", "room": "y", "date": "2027-01-04", "at": 600, "start": "2027-01-05"}]
        needs.schedule(H, new)
        self.assertEqual((new[0]["date"], new[0]["start"]), ("2027-01-04", "2027-01-05"))  # 이미 잡힌 건에 붙는 사람은 그날
        self.assertEqual((new[1]["date"], new[1]["start"], new[1]["at"]), ("2027-01-05", "2027-01-06", 570))  # 넷째 건은 다음 근무일


class TaskForce(unittest.TestCase):
    def test_decide(self):
        import tf
        S = {k: {"dept": d, "title": k} for k, d in (("a", "거시"), ("b", "거시"), ("c", "Quant"), ("d", "HR"))}
        self.assertFalse(tf.decide("a", {"members": ["b"]}, S, [])[0])  # 한 부서 일
        self.assertTrue(tf.decide("a", {"members": ["b", "c"]}, S, [])[0])
        run = [{"lead": "c", "members": ["d"]}]
        self.assertFalse(tf.decide("a", {"members": ["b", "c"]}, S, run)[0])  # 이미 다른 TF에 있는 사람
        self.assertFalse(tf.decide("a", {"members": ["b", "d"]}, S, [{"lead": "x", "members": []}] * 2)[0])  # 도는 TF가 이미 둘


class Remarks(unittest.TestCase):
    def test_comments_fit_the_notice(self):
        import remarks
        S = {"hr_1": {"title": "성과평가 담당", "rank": "매니저", "personality": ["차분함"]}, **{f"p{k}": {"title": f"직원{k}", "rank": "애널리스트", "personality": [p]} for k, p in enumerate(("다정함", "꼼꼼함", "유머러스", "직설적", "과묵함"))}}
        said = [c["text"] for d in range(9) for c in remarks.write({"title": "[인사] 분기 성과 평가", "body": "", "cat": "인사"}, S, f"2027-01-0{d + 1}")]
        self.assertTrue(said and not any("환영" in x or "자리 안내" in x for x in said))
        self.assertEqual(remarks.write({"title": "엘리베이터 점검", "body": "", "cat": "시설"}, S, "2027-01-01"), [])  # 맞는 말이 없으면 달지 않는다
        menu = [c["text"] for d in range(9) for c in remarks.write({"title": "[식당] 오늘 점심", "body": "A 한식 비빔밥 / B 일품 돈가스 / C 샐러드", "cat": "식당"}, S, f"2027-01-0{d + 1}")]
        self.assertTrue(any("비빔밥" in x for x in menu))


class Whole(unittest.TestCase):
    def test_clip_ends_at_a_sentence(self):
        import agents
        long = "재무 담당님, 아침에 여쭌 달러 지수 건, 환율 몫과 수요 몫을 나눈 표가 나왔나요?"
        self.assertEqual(agents.clip(long, 48), long)
        self.assertTrue(agents.clip("한 문장이 끝났습니다. " * 12, 48).endswith("."))

    def test_same_thing_once(self):
        import society
        L = [{"t": "15:26", "cat": "갈등", "who": ["a", "b"], "text": "x"}, {"t": "16:26", "cat": "갈등", "who": ["b", "a"], "text": "y"}, {"t": "17:00", "cat": "보고", "who": ["a"], "text": "z"}]
        self.assertEqual([x["t"] for x in society.once("log", L)], ["15:26", "17:00"])


class OwnVoice(unittest.TestCase):
    def test_speaker_is_not_third_person(self):
        import council
        S = {"a": {"title": "파리 지사 운영 매니저"}, "b": {"title": "파리 지사장"}}
        e = [{"type": "meeting", "actor": "b", "with": ["a"], "dlg": [["0", "저라면 파리 지사 운영 매니저의 판단까지 쓰면 모호해집니다."], ["A", "파리 지사 운영 매니저는 표를 올려 주세요."], ["0", "부장님, 파리 지사 운영 매니저는 못 합니다."]]}]
        council.own_voice(e, S)
        self.assertEqual([d[1] for d in e[0]["dlg"]], ["저라면 제 판단까지 쓰면 모호해집니다.", "파리 지사 운영 매니저는 표를 올려 주세요.", "부장님, 저는 못 합니다."])


class MeetingTitle(unittest.TestCase):
    def test_title_and_content_match(self):
        import society
        uni = {"stocks": [{"name": "크로거", "desk": "c"}, {"name": "케링", "desk": "c"}], "desks": [{"id": "c", "name": "소비재·럭셔리"}]}
        mt = lambda title, *say: {"type": "meeting", "title": title, "text": "", "dlg": [["A", x] for x in say]}
        E = [mt("크로거 심층 분석", "케링은 한 단계 낮추고 나머지는 기준대로 둡시다.", "크로거는 그대로 두시죠.", "크로거 거래량은 늘었습니다.", "정하겠습니다. 첫째, 케링은 한 단계 낮추고 나머지는 . 둘째, 크로거는 그대로 두시죠."),
             mt("크로거 심층 분석", "결론부터 짧게.", "반대 의견도 적어 둡시다."),
             mt("케링 심층 분석", "케링은 낮춥시다.", "케링 현금은 늘었습니다.", "정하겠습니다. 첫째, 케링은 낮춥시다.")]
        society.heal(E, uni)
        self.assertEqual([e["title"] for e in E], ["소비재·럭셔리과 의견 회의", "크로거 심층 분석", "케링 심층 분석"])
        self.assertEqual(E[0]["dlg"][-1][1], "정하겠습니다. 첫째, 케링은 한 단계 낮추고 나머지는 기준대로 둡시다. 둘째, 크로거는 그대로 두시죠.")
        self.assertEqual((E[1]["dlg"], len(E[2]["dlg"])), ([], 3))
        self.assertEqual(society.heal(E, uni), 0)


class Polite(unittest.TestCase):
    def test_polite(self):
        import council
        for a, b in (("확정은 미루자", "확정은 미루시죠."), ("표에 넣자.", "표에 넣으시죠."), ("하나로 만들자", "하나로 만드시죠."), ("의견을 유지한다", "의견을 유지합니다."),
                     ("지금이 고점이다", "지금이 고점입니다."), ("근거를 넣는다", "근거를 넣습니다."), ("유지하겠습니다.", "유지하겠습니다."), ("0.12%p 움직였다.", "0.12%p 움직였습니다."), ("가장 낮은 종목은 스페이스X 52%다.", "가장 낮은 종목은 스페이스X 52%입니다."), ("하단은 52%.", "하단은 52%입니다.")):
            self.assertEqual(council.polite(a), b)


class PolicyTest(unittest.TestCase):
    """몇 명을 내보낼지는 HR이 주마다 정하지만, 혼자 정하지는 않는다."""
    def D(self, ai=None, mood=.6):
        import datetime as dt
        from types import SimpleNamespace as N
        return N(A={str(k): {"mood": mood, "stress": .2, "ok": 1, "no": 5, "rep": 30} for k in range(100)}, S={"hr_0": {"tendency": {"risk": .7}}}, ai={"hr_0": {"staffing": ai}} if ai else {}, st={}, day=dt.date(2027, 1, 8))

    def test_width(self):
        import hr
        self.assertEqual(hr.policy(self.D())["leave"], 1)
        self.assertGreater(hr.policy(self.D(), 6)["leave"], 2)
        self.assertLess(hr.policy(self.D(mood=.3), 6)["leave"], hr.policy(self.D(), 6)["leave"])
        self.assertLess(hr.policy(self.D(), 6, 5)["leave"], hr.policy(self.D(), 6)["leave"])
        self.assertEqual(hr.policy(self.D({"leave": 99, "swap": 1, "cut": [], "why": "x"}))["leave"], hr.TOP_LEAVE)  # 에이전트가 정해도 한도는 있다
        self.assertEqual(hr.policy(self.D({"leave": 0, "swap": 0, "cut": [], "why": "x"}), 6)["leave"], 0)  # 아무도 내보내지 않을 수도 있다

    def test_the_lead_is_asked(self):
        import hr
        from types import SimpleNamespace as N
        S = {i: {"room": "r", "rel": {"mentor": "b"}, "dept": "RA", "desk": None} for i in ("a", "b")}
        P = lambda no, aff, stress: N(S=S, A={"a": {"ok": 2, "no": no, "stress": stress}, "b": {"ok": 9, "no": 0, "stress": stress}}, st={"rel": {"a|b": {"aff": aff, "riv": 0}}})
        self.assertFalse(hr.consult(P(3, 80, .2), "a", "x")["ok"])
        self.assertFalse(hr.consult(P(4, 50, .8), "a", "x")["ok"])
        self.assertTrue(hr.consult(P(9, 80, .8), "a", "x")["ok"])


class WorksTest(unittest.TestCase):
    """공사는 외부 업체가 하고, 끝나야 건물이 바뀐다."""
    def test_bids_and_steps(self):
        import datetime as dt
        import works
        S = {"f": {"dept": "건물관리", "personality": ["꼼꼼함"], "title": "본부장"}}
        x = {"kind": "방 확장", "room": "s6_pantry", "name": "확장", "why": "좁다.", "who": "f", "via": "점검", "op": {"do": "widen", "room": "s6_pantry", "w": 360}}
        p = works.open_(x, dt.date(2027, 1, 8), 610, S, [])
        self.assertEqual((p["method"], len(p["bids"]), p["firm"]), ("지명경쟁입찰", 3, p["bids"][0]["firm"]))
        self.assertEqual([s["k"] for s in p["steps"]], ["요청", "현장", "공고", "개찰", "계약", "착공", "준공"])
        D = [dt.date.fromisoformat(s["d"]) for s in p["steps"]]
        self.assertEqual(D, sorted(D))
        self.assertFalse([d for d in D if d.weekday() >= 5])
        big = works.open_({**x, "kind": "층 증축", "room": "n", "op": {"do": "floor", "floor": "14F", "name": "n", "desc": "", "rooms": []}}, dt.date(2027, 1, 8), 610, S, [])
        self.assertEqual((big["method"], big["steps"][2]["k"], dt.date.fromisoformat(big["steps"][2]["d"]).weekday()), ("공개경쟁입찰", "의결", 0))  # 층을 올리는 일은 월요일 간부회의를 거친다

    def test_past_score_decides_the_next(self):
        import works
        L = [{"firm": f[1], "score": 95 if k == 0 else 56, "room": "x", "op": {"do": "none"}, "done": "x"} for k, f in enumerate(f for f in works.FIRMS if f[0] == "실내")]
        got = [works.bidding("방 확장", f"t{k}", {"꼼꼼함"}, L, 4)[0][0]["firm"] for k in range(12)]
        self.assertGreater(got.count(L[0]["firm"]), 8)

    def test_plan_is_checked_before_building(self):
        import works
        ok = {"do": "widen", "room": "s6_pantry", "w": 360}
        self.assertTrue(works.fits(ok, {}))
        self.assertFalse(works.fits({**ok, "w": 1200}, {}))
        X = works.applied({}, {"do": "room", "floor": "7F", "row": "top", "room": "m7_pantry_2", "name": "탕비실 2", "type": "pantry", "w": 150})
        self.assertFalse(works.fits({"do": "room", "floor": "7F", "row": "top", "room": "m7_pantry_2", "name": "탕비실 2", "type": "pantry", "w": 150}, X))  # 같은 방을 두 번 내지 않는다


class ReformTest(unittest.TestCase):
    def test_core_cannot_be_changed(self):
        import reform
        R = {"a": {"room": "r"}, "b": {"room": "r"}, "c": {"room": "r"}}
        p = {"kind": "제도", "name": "재택", "what": "한 주에 하루는 집에서 일한다", "why": "집중이 필요하다"}
        self.assertTrue(reform.clean(p, "a", R))
        for w in ("예측 원장을 고친다", "면책 문구를 뺀다", "공개 범위를 넓힌다", "유료 자료를 산다"):
            self.assertIsNone(reform.clean({**p, "what": w}, "a", R))
        self.assertIsNone(reform.clean({**p, "kind": "팀 신설", "roles": ["팀장"]}, "a", R))


if __name__ == "__main__":
    unittest.main()
