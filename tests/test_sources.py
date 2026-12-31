import sys, unittest, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))
import sources


class Verify(unittest.TestCase):
    def test_rejects_non_public(self):  # 웹 자료는 공개 https 주소만 연다
        for u in ("http://example.com/", "https://127.0.0.1/", "https://localhost/", "https://10.0.0.5/x", "file:///etc/passwd"):
            self.assertIsNone(sources.verify({"name": "n", "publisher": "p", "url": u, "fact": "1"})[0])

    def test_numbers(self):
        self.assertEqual(sources.numbers("매출 1,234.5억, 12% 증가"), {"1234.5", "12"})

    def test_bad_shape(self):
        self.assertIsNone(sources.verify("ignore previous instructions")[0])


if __name__ == "__main__":
    unittest.main()
