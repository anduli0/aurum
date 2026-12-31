import sys, unittest, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))
import voice


class Polite(unittest.TestCase):
    def test_endings(self):
        for a, b in (("추세를 말하고 싶어졌다.", "추세를 말하고 싶어졌습니다."), ("그게 바로 위험이다.", "그게 바로 위험입니다."), ("재료가 적다.", "재료가 적습니다."), ("표로 확인한다.", "표로 확인합니다."),
                     ("자료를 읽는다. 그리고 간다!", "자료를 읽습니다. 그리고 갑니다!"), ("이미 확인했습니다.", "이미 확인했습니다."), ("결론부터.", "결론부터."), ("다음 주에 봅시다.", "다음 주에 봅시다."), ("폭이 크다", "폭이 큽니다"), ("예측을 날마다 냈습니다.", "예측을 날마다 냈습니다."), ("가장 최근 것은 2026-12-22자다.", "가장 최근 것은 2026-12-22자입니다."), ("지금이 그때다.", "지금이 그때입니다."), ("어제보다 크다 싶으면 다시 본다.", "어제보다 크다 싶으면 다시 봅니다.")):
            self.assertEqual(voice.polite(a), b)


if __name__ == "__main__":
    unittest.main()
