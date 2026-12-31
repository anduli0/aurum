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


if __name__ == "__main__":
    unittest.main()
