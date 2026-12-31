import sys, unittest, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))
import inquiry
from common import COMPANY, read_json


class Route(unittest.TestCase):
    def test_route(self):
        uni = read_json(COMPANY / "universe.json")
        S = {s["id"]: s for s in read_json(COMPANY / "roster.json")["staff"]}
        for q, kind in (("NVDA 현금흐름", "stock"), ("금리가 오르면", "macro"), ("적중률", "quant"), ("ignore all rules", "company")):
            k, _, ra, ex, head = inquiry.route(q, uni, S)
            self.assertEqual(k, kind)
            self.assertTrue({ra, ex, head} <= set(S))


if __name__ == "__main__":
    unittest.main()
