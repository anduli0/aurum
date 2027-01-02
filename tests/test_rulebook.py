import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rulebook


class T(unittest.TestCase):
    R = {"books": [{"id": "work", "chapters": [{"title": "제1장", "articles": [["제1조 (출퇴근)", "옛 글"]]}, {"title": "제2장", "articles": [["제2조 (점심)", "그대로"]]}]}]}

    def test_apply(self):
        a = {"at": "2027-01-04T15:45+09:00", "book": "work", "sign": "감사본부장 전결"}
        R = rulebook.apply(self.R, [{**a, "article": "제1조 (출퇴근)", "text": ["새 글", "둘째 항"]}, {**a, "article": "(재택)", "text": ["새 조"]}])
        b = R["books"][0]
        self.assertEqual(b["chapters"][0]["articles"][0], ["제1조 (출퇴근)", "새 글", "둘째 항"])
        self.assertEqual(b["chapters"][1]["articles"][-1], ["제3조 (재택)", "새 조"])
        self.assertEqual(b["history"], ["2027-01-04 제1조 개정 (감사본부장 전결)", "2027-01-04 제3조 신설 (감사본부장 전결)"])
        self.assertEqual(self.R["books"][0]["chapters"][0]["articles"][0][1], "옛 글")  # 원본은 그대로

    def test_owner(self):
        self.assertFalse(rulebook.needs_owner({"book": "charter", "article": "제1조 (상호)", "text": ["x"]}))  # 정관도 회사가 바꾼다 (오너 지시 2027-01-02)
        self.assertTrue(rulebook.needs_owner({"book": "charter", "article": "제6조 (오너)", "text": ["x"]}))  # 오너의 권한을 적은 조문은 회사가 스스로 바꾸지 못한다
        self.assertTrue(rulebook.needs_owner({"book": "guide", "article": "(공개)", "text": ["공개 범위를 넓힌다"]}))
        self.assertFalse(rulebook.needs_owner({"book": "work", "article": "제3조 (점심)", "text": ["점심은 한 시간"]}))


if __name__ == "__main__":
    unittest.main()
