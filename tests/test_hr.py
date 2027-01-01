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


class Polite(unittest.TestCase):
    def test_polite(self):
        import council
        for a, b in (("확정은 미루자", "확정은 미루시죠."), ("표에 넣자.", "표에 넣으시죠."), ("하나로 만들자", "하나로 만드시죠."), ("의견을 유지한다", "의견을 유지합니다."),
                     ("지금이 고점이다", "지금이 고점입니다."), ("근거를 넣는다", "근거를 넣습니다."), ("유지하겠습니다.", "유지하겠습니다.")):
            self.assertEqual(council.polite(a), b)


if __name__ == "__main__":
    unittest.main()
