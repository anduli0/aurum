"""스스로 고치기: 사흘 연속 통과해야 채택하고, 한도를 지키고, 통과하지 못하면 되돌린다."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import improve

C = {"hz": "1w", "feature": "VIX 수준", "bucket": "30 이상", "shift_sigma": .9, "oos_gain_pct": 12.5, "n_eff": 67}
S0 = {"streak": {}, "miss": {}, "active": {}, "tilt_scale": 1.0, "day": None}


class ImproveTest(unittest.TestCase):
    def go(self, st, days, cands, settled=()):
        for d in days:
            st, _ = improve.step(st, cands, list(settled), str(d))
        return st

    def test_adopt_after_three_days_within_cap_and_roll_back(self):
        self.assertFalse(self.go(S0, [1, 2], [C])["active"])
        st = self.go(S0, [1, 2, 3], [C])
        self.assertEqual(st["active"]["1w|VIX 수준|30 이상"]["shift"], improve.CAP)
        self.assertTrue(self.go(st, [4, 5], [])["active"])
        self.assertFalse(self.go(st, [4, 5, 6], [])["active"])

    def test_weak_candidate_is_ignored(self):
        self.assertFalse(self.go(S0, [1, 2, 3, 4], [{**C, "oos_gain_pct": .4}, {**C, "bucket": "x", "n_eff": 20}])["active"])

    def test_tilt_scale_follows_hits(self):
        self.assertEqual(self.go(S0, [1], [], [True] * 20)["tilt_scale"], 1.0)
        self.assertEqual(self.go(S0, [1], [], [False] * 40)["tilt_scale"], .25)


class ContestTest(unittest.TestCase):
    """산식 후보의 겨루기: 미래를 쓰는 후보는 걸러 내고, 모든 시기에서 나은 것만 사흘 뒤에 쓴다."""
    def px(self, n=1600):
        import datetime as dt
        import random
        r, c, out = random.Random(3), 100.0, []
        for _ in range(n):
            c *= 1 + r.gauss(0, .02); out.append(round(c, 4))
        return {"d": [(dt.date(2020, 1, 1) + dt.timedelta(days=k)).isoformat() for k in range(n)], "c": out, "a": out, "o": out}

    def test_peeking_is_rejected(self):
        peek = lambda s, i, h, sig, mean: (sig, s.sr[min(len(s.sr) - 1, i + 1 + h)] - s.sr[i + 1])
        res = improve.contest({"T": self.px()}, {"훔쳐보기": ("", peek), "그대로": ("", lambda s, i, h, sig, mean: (sig, mean))})
        self.assertFalse(any(r["ok"] for r in res))
        self.assertTrue(all(r["fair"] == (r["name"] == "그대로") for r in res))

    def test_adopt_and_withdraw(self):
        good = [{"hz": "1m", "name": "가", "what": "설명", "prob": [1, 1, 1, 1], "price": None, "ok": True}]
        st = {}
        for d in "123":
            self.assertFalse(st.get("rules"))
            st, log = improve.adopt(st, good, d)
        self.assertEqual((st["rules"]["1m"]["name"], log[0]["what"]), ("가", "산식 채택"))
        for d in "456":
            st, log = improve.adopt(st, [{**good[0], "ok": False}], d)
        self.assertEqual((st["rules"], log[0]["what"]), ({}, "산식 철회"))


class SelfCheckTest(unittest.TestCase):
    """찾은 것은 사라졌을 때만 고친 것이 된다."""
    def test_fixed_only_when_gone(self):
        import datetime as dt
        from unittest import mock
        import selfcheck
        from common import KST
        box, now = {}, lambda d: dt.datetime(2027, 1, d, 9, 0, tzinfo=KST)
        a, b, r = ("화면", "잘린 글"), ("자료", "비었음"), ("리포트", "규칙이 쓴 글")
        with mock.patch.object(selfcheck, "read_json", lambda p: box.get(p.name)), mock.patch.object(selfcheck, "write_json", lambda p, v: box.__setitem__(p.name, v)):
            with mock.patch.object(selfcheck, "look", lambda *_: {"1": a, "2": b, "3": r}):
                self.assertEqual((selfcheck.run([], now(4)), selfcheck.run([], now(5))), (3, 0))
            with mock.patch.object(selfcheck, "look", lambda *_: {"2": b}):
                self.assertEqual(selfcheck.run([], now(6)), 1)
        F = box["found.json"]
        self.assertEqual((F["fixed_n"], F["fixed"][0]["text"], F["fixed"][0]["fixed"], F["open"]["2"]["since"]), (1, "잘린 글", "2027-01-06", "2027-01-04"))


if __name__ == "__main__":
    unittest.main()
