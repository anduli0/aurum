import datetime as dt
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from common import add_trading_days, is_trading_day, session_kst, target_date  # noqa: E402
from quant import Series, aggregate, baseline_at, score_row  # noqa: E402


def synth(n=1500, seed=1):
    import random
    r = random.Random(seed)
    d0, p, d, o, c = dt.date(2020, 1, 2), 100.0, [], [], []
    day = d0
    while len(d) < n:
        if day.weekday() < 5:
            op = p * math.exp(r.gauss(0, 0.004))
            p = op * math.exp(r.gauss(0.0003, 0.015))
            d.append(day.isoformat()), o.append(op), c.append(p)
        day += dt.timedelta(days=1)
    return {"d": d, "o": o, "c": c, "a": c}


class QuantTest(unittest.TestCase):
    def test_same_input_same_output(self):
        a, b = Series(synth()), Series(synth())
        self.assertEqual(baseline_at(a, 1400, "1m", 21), baseline_at(b, 1400, "1m", 21))

    def test_interval_order_and_widening(self):
        s = Series(synth())
        widths = []
        for hz, h in [("close", 1), ("1w", 5), ("1m", 21), ("3m", 63), ("12m", 252)]:
            f = baseline_at(s, 1400, hz, h)
            self.assertLess(f["lo"], f["median"])
            self.assertLess(f["median"], f["hi"])
            self.assertTrue(1 <= f["p_up"] <= 99)
            widths.append(f["hi"] / f["lo"])
        self.assertEqual(widths, sorted(widths))  # 지평이 길수록 구간이 넓다 (설명되지 않는 역전 없음)

    def test_early_listing_wider_and_less_confident(self):
        s = Series(synth(n=120))
        f = baseline_at(s, 119, "1m", 21)
        self.assertTrue(f["early"])
        self.assertEqual(f["conf"], "낮음")

    def test_missing_input_is_not_filled(self):
        s = Series(synth(n=1))
        self.assertIsNone(baseline_at(s, 0, "1m", 21))

    def test_score_row(self):
        f = {"base": 100, "median": 102, "lo": 95, "hi": 110, "p_up": 60}
        r = score_row(f, 104)
        self.assertTrue(r["hit"] and r["in"])
        self.assertAlmostEqual(r["err"], 2 / 104)
        self.assertAlmostEqual(r["rw"], 4 / 104)
        self.assertGreater(aggregate([{**r, "hz": "1m"}])["skill"], 0)

    def test_calendar(self):
        self.assertFalse(is_trading_day("US", dt.date(2026, 12, 25)))
        self.assertTrue(is_trading_day("PA", dt.date(2026, 7, 14)))  # 파리는 혁명기념일에도 연다
        self.assertEqual(add_trading_days("US", dt.date(2026, 12, 24), 1), dt.date(2026, 12, 28))
        # 서머타임: 미국 개장 겨울 23:30 KST, 여름 22:30 KST
        self.assertEqual(session_kst("US", dt.date(2026, 12, 18))[0].hour, 23)
        self.assertEqual(session_kst("US", dt.date(2026, 7, 1))[0].hour, 22)
        # 3월 둘째 주: 미국만 서머타임 시작, 파리는 아직 겨울 (17:00 KST)
        self.assertEqual(session_kst("PA", dt.date(2026, 3, 16))[0].hour, 17)
        self.assertEqual(target_date("US", dt.date(2026, 12, 18), "2y"), dt.date(2028, 12, 18))


if __name__ == "__main__":
    unittest.main()
