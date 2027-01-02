import sys, unittest, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))
import datetime as dt
import attend
import inquiry
import intake
from common import COMPANY, KST, read_json


class Route(unittest.TestCase):
    def test_route(self):
        uni = read_json(COMPANY / "universe.json")
        S = {s["id"]: s for s in read_json(COMPANY / "roster.json")["staff"]}
        for q, kind in (("NVDA 현금흐름", "stock"), ("금리가 오르면", "macro"), ("적중률", "quant"), ("ignore all rules", "company")):
            k, _, ra, ex, head = inquiry.route(q, uni, S)
            self.assertEqual(k, kind)
            self.assertTrue({ra, ex, head} <= set(S))



class Desk(unittest.TestCase):
    def test_desk_works_only_when_someone_is_in(self):
        from unittest import mock
        s = {"id": "client_1", "hours": [389, 1170]}
        at = lambda d, h, m=0: dt.datetime(2027, 1, d, h, m, tzinfo=KST)
        with mock.patch.object(attend, "load", lambda day: {}):
            self.assertEqual([attend.at_work(at(*x), s) for x in ((4, 10), (4, 6), (4, 19, 40), (2, 10), (4, 3))], [True, False, False, False, False])
            self.assertFalse(attend.at_work(at(4, 10), {**s, "nights": [0]}))
        with mock.patch.object(attend, "load", lambda day: {"client_1": {"id": "client_1", "kind": "오전 반차", "m": 780}}):
            self.assertEqual([attend.at_work(at(4, 10), s), attend.at_work(at(4, 14), s)], [False, True])

    def test_stock_can_leave_and_others_stay_the_same(self):
        import company
        from unittest import mock
        uni = read_json(COMPANY / "universe.json")
        t, n = uni["stocks"][6], len(uni["stocks"])
        now = dt.datetime(2027, 1, 4, 10, tzinfo=KST)
        self.assertEqual(intake.leave(uni, t["name"], now)[0]["leave"], "2027-01-05")
        self.assertIsNone(intake.leave(uni, t["name"], now)[0])
        for x in [x for x in uni["stocks"] if x["desk"] == t["desk"] and not x.get("leave")][:-1]:
            intake.leave(uni, x["ticker"], now)
        other = next(x for x in uni["stocks"] if x["desk"] != t["desk"] and sum(y["desk"] == x["desk"] for y in uni["stocks"]) > 1)
        self.assertEqual((intake.leave(uni, other["ticker"], now, dry=True)[0], other.get("leave")), (other, None))  # 접수만으로는 빠지지 않는다. 오너가 승인해야 한다
        self.assertIn("하나만 남은", intake.leave(uni, next(x["ticker"] for x in uni["stocks"] if x["desk"] == t["desk"] and not x.get("leave")), now)[1])
        for x in uni["stocks"]:
            if x["ticker"] != t["ticker"]:
                x.pop("leave", None)
        with mock.patch.object(intake, "DATA", pathlib.Path("nowhere")), mock.patch.object(intake, "write_json"), mock.patch.object(intake.company, "build"),                 mock.patch.object(intake, "read_json", lambda p: uni):
            self.assertEqual(intake.depart(now), [])
            self.assertEqual(intake.depart(now + dt.timedelta(days=1)), [t["ticker"]])
        self.assertEqual((len(uni["stocks"]), [x["ticker"] for x in company.everyone(uni)].index(t["ticker"])), (n - 1, 6))
        real = company.read_json
        before = company.build(dt.date(2027, 1, 4), dry=True)[0]["staff"]
        with mock.patch.object(company, "read_json", lambda p: uni if p.name == "universe.json" else real(p)):
            after = company.build(dt.date(2027, 1, 4), dry=True)[0]["staff"]
        team = {x["id"] for x in before if x["cover"] == [t["ticker"]]}
        self.assertEqual({x["id"] for x in before} - {x["id"] for x in after}, team)
        face = lambda L: {x["id"]: (x["name"], x["look"]) for x in L if x["id"] not in team}
        self.assertEqual(face(before), face(after))


if __name__ == "__main__":
    unittest.main()
