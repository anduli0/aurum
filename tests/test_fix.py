"""스스로 고친 잘못이 다시 생기지 않게 잡는 검사. 고칠 때마다 하나씩 더한다 (agents-day.md 11번)."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class FixTest(unittest.TestCase):
    def test_floor_label_not_styled_as_list(self):
        """2027-01-02: 목표가 목록의 .fl 모양이 층 안내의 이름표에도 먹어 글자가 칸에서 밀렸다"""
        css = (ROOT / "site/css/app.css").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"(?:^|\})\s*\.fl\s*\{", css, re.M))


if __name__ == "__main__":
    unittest.main()
