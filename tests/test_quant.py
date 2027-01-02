import datetime as dt
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from common import add_trading_days, is_trading_day, session_kst, target_date  # noqa: E402
from quant import BAND, Series, aggregate, bands, baseline_at, score_row  # noqa: E402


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

    def test_zero_open_does_not_crash(self):
        px = synth(300)
        px["o"][-1] = 0.0  # 제공처의 덜 끝난 봉
        s = Series(px)
        self.assertEqual(s.o[-1], px["c"][-2])
        self.assertIsNotNone(baseline_at(s, len(px["d"]) - 1, "1m", 21))

    def test_missing_input_is_not_filled(self):
        s = Series(synth(n=1))
        self.assertIsNone(baseline_at(s, 0, "1m", 21))

    def test_score_row(self):
        f = {"base": 100, "median": 102, "lo": 95, "hi": 110, "p_up": 60, "band": BAND, "sigma": .2}
        r = score_row(f, 104)
        self.assertTrue(r["hit"] and r["in"] and r["in10"])
        self.assertFalse(r["in5"])
        self.assertAlmostEqual(r["err"], 2 / 104)
        self.assertAlmostEqual(r["rw"], 4 / 104)
        self.assertGreater(aggregate([{**r, "hz": "1m"}])["skill"], 0)

    def test_up_freq_uses_only_finished_windows(self):
        px = synth()
        a = Series(px).up_freq(1000, 63)
        cut = {k: v[:1001] for k, v in px.items()}  # 1000일 이후 자료를 지워도 값이 같아야 한다
        self.assertEqual(a, Series(cut).up_freq(1000, 63))

    def test_near_is_a_price_range_around_the_target(self):
        import quant
        f = {"median": 100.0, "sigma": .2, "lo": 90.0, "hi": 111.0}
        N = quant.near(f)
        self.assertEqual((N["20"][:2], N["5"][:2]), ([90.0, 110.0], [97.5, 102.5]))  # 5% 범위는 위아래 2.5%
        self.assertTrue(N["5"][2] < N["10"][2] < N["30"][2])
        self.assertEqual(quant.near({**f, "median": 500.0})["10"][2], N["10"][2])  # 확률은 목표가가 아니라 흔들림에서 나온다
        b = quant.bands(100.0, .2)["30"]
        self.assertAlmostEqual(quant.sigma_of({"lo": b[0], "hi": b[1], "band": 30}), .2, 2)  # 옛 원장도 읽는다

    def test_bands_cover_what_they_say(self):
        s = Series(synth(n=3000, seed=7))
        hit = [baseline_at(s, i, "1w", 5) for i in range(1300, 2990)]
        inside = {b: sum(lo <= s.c[i + 5] <= hi for i, f in zip(range(1300, 2990), hit) for lo, hi in [bands(f["median"], f["sigma"])[b]]) / len(hit) for b in ("30", "10", "5")}
        self.assertTrue(.24 < inside["30"] < .37 and .06 < inside["10"] < .15 and .02 < inside["5"] < .09, inside)

    def test_old_band_rows_not_mixed_into_coverage(self):
        r = {"err": .1, "rw": .1, "hit": True, "in": True, "gap": 1, "say": [50, 80, 90, 99], "pin": .1, "up": True, "p": 60, "hz": "1m"}
        self.assertIsNone(aggregate([{**r, "band": 80}])["cover"])

    def test_headline_classifier(self):
        import feeds
        self.assertEqual(feeds.classify("Fed holds interest rates as inflation cools")[0][0], "금리·연준")
        self.assertLess(feeds.classify("CEO warns of dangerous risk")[1], 0)

    def test_macro_buckets_use_only_prior_days(self):
        import diagnose
        d = [f"2026-01-{i:02d}" for i in range(1, 31)]
        diagnose._macro.update({k: (d, [100.0] * 29 + [200.0]) for k in ("WTI", "VIX", "US10Y", "DXY")})
        try:
            self.assertEqual(diagnose.macro_buckets("2026-01-30")["유가(WTI) 20일 변화"], "0~8%")   # 30일 값(200)은 아직 모른다
            self.assertEqual(diagnose.macro_buckets("2026-01-31")["유가(WTI) 20일 변화"], "8% 이상")
            self.assertIsNone(diagnose.macro_buckets("2026-01-10")["VIX 수준"])                     # 이력이 모자라면 메우지 않는다
        finally:
            diagnose._macro.clear()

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
