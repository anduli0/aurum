"""회사 판단: 성격과 관계가 실제로 가중에 들어가고, 정해 둔 한도를 넘지 않는지."""
import pathlib
import sys
import unittest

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


if __name__ == "__main__":
    unittest.main()
