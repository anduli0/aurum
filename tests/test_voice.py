import sys, unittest, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))
import voice


class Polite(unittest.TestCase):
    def test_endings(self):
        for a, b in (("추세를 말하고 싶어졌다.", "추세를 말하고 싶어졌습니다."), ("그게 바로 위험이다.", "그게 바로 위험입니다."), ("재료가 적다.", "재료가 적습니다."), ("표로 확인한다.", "표로 확인합니다."),
                     ("자료를 읽는다. 그리고 간다!", "자료를 읽습니다. 그리고 갑니다!"), ("매출이 먼저 는다.", "매출이 먼저 늡니다."), ("이미 확인했습니다.", "이미 확인했습니다."), ("결론부터.", "결론부터."), ("다음 주에 봅시다.", "다음 주에 봅시다."), ("폭이 크다", "폭이 큽니다"), ("예측을 날마다 냈습니다.", "예측을 날마다 냈습니다."), ("가장 최근 것은 2026-12-22자다.", "가장 최근 것은 2026-12-22자입니다."), ("지금이 그때다.", "지금이 그때입니다."), ("어제보다 크다 싶으면 다시 본다.", "어제보다 크다 싶으면 다시 봅니다.")):
            self.assertEqual(voice.polite(a), b)



class Lets(unittest.TestCase):
    def test_no_plain_speech_at_work(self):
        for a, b in (("출처 표가 찰 때까지 확정은 미루자", "출처 표가 찰 때까지 확정은 미룹시다"), ("12개월은 두자", "12개월은 둡시다"), ("이유를 한 줄 적자", "이유를 한 줄 적읍시다"), ("표부터 맞추자!", "표부터 맞춥시다!"), ("같이 보자.", "같이 봅시다."),
                     ("핵심은 설비 투자", "핵심은 설비 투자"), ("확인은 담당자.", "확인은 담당자."), ("2년 연속 적자", "2년 연속 적자"), ("자료는 관리자", "자료는 관리자"), ("담당은 남자.", "담당은 남자."), ("초보자", "초보자"), ("같이 하자", "같이 합시다"), ("먼저 나누자", "먼저 나눕시다"), ("근거를 먼저 찾자", "근거를 먼저 찾읍시다"), ("한 달은 올리지 말자", "한 달은 올리지 맙시다"), ("노트에 싣자", "노트에 실읍시다"), ("기준을 따르자", "기준을 따릅시다"), ("반증 조건을 같이 적자", "반증 조건을 같이 적읍시다")):
            self.assertEqual(voice.polite(a), b)
        for a, b in (("그건 아닌데…", "그건 아닌데요…"), ("어제도 그랬지.", "어제도 그랬죠."), ("가운데", "가운데"), ("받긴 했는데… 표가 셋입니다.", "받긴 했는데… 표가 셋입니다."), ("천 조각을요. 나는 포기했어요.", "천 조각을요. 저는 포기했어요."), ("어, 뭐였지.", "어, 뭐였지."), ("맞는 말이더라.", "맞는 말이더라고요."), ("확인했지만", "확인했지만요"), ("먼저 봐야지.", "먼저 봐야죠.")):
            self.assertEqual(voice.polite(a, True), b)

    def test_board_comments_answer_the_post(self):
        import remarks
        p = {"title": "새해 첫 글씨", "body": "'끈기'를 썼는데 먹이 번져 '끈적'이 됐습니다.", "comments": ["좋은 의견이에요."]}
        L = remarks.board(p, "2027-01-01")
        self.assertTrue(L and all("끈" in c["text"] for c in L))
        import random
        seen = {remarks.face("재밌네요ㅋㅋㅋㅋ", k, random.Random(n), True) for k in remarks.LAUGH for n in range(30)} | {remarks.face("반갑습니다.", k, random.Random(n), True) for k in remarks.LAUGH for n in range(30)}
        self.assertGreater(len(seen), 12)  # 웃음과 기호는 한 가지가 아니다
        self.assertEqual(remarks.face("오늘은 일찍 들어가세요.", "따뜻", random.Random(1), False), "오늘은 일찍 들어가세요.")  # 무거운 글에는 붙이지 않는다
        self.assertEqual(remarks.board({"title": "xyz", "body": "abc", "comments": ["ㅎㅎ 공감", "HR입니다. 확인하겠습니다."]}, "2027-01-01"), ["HR입니다. 확인하겠습니다."])
        self.assertEqual(remarks.board({**p, "said": ["먹 냄새가 여기까지 납니다ㅋㅋㅋ"]}, "2027-01-01")[0]["text"], "먹 냄새가 여기까지 납니다ㅋㅋㅋ")
        for _, v in remarks.BOARD:
            self.assertTrue({k for k, *_ in v} <= set(remarks.TEMPER))


class Growth(unittest.TestCase):
    def test_hedges_fade_with_experience(self):
        new = {"id": "a", "joined": "2026-12-31", "personality": ["조용함", "꼼꼼함", "똑부러짐"], "power_parts": {"평판": 47}}
        shy = {**new, "personality": ["수줍음", "섬세함", "차분함"]}
        L = [f"혹시... {k}번 자료 보셨어요?" for k in range(200)]
        left = lambda s, day: sum(voice.poise(s, x, day).startswith("혹시...") for x in L)
        self.assertEqual(left(new, "2026-12-31"), 200)
        self.assertGreater(left(new, "2027-02-15"), left(new, "2027-06-30"))
        self.assertEqual(left(new, "2029-01-01"), 0)
        self.assertGreater(left(shy, "2029-01-01"), 30)  # 수줍은 사람은 끝까지 조금 남는다
        self.assertEqual(voice.poise(new, "넵! 감사합니다. 혹시... 빠진 건 없었나요?", "2029-01-01"), "넵! 감사합니다. 빠진 건 없었나요?")
        self.assertEqual(voice.ease({"id": "x"}, "2027-01-01"), 0)


class SmallTalk(unittest.TestCase):
    def test_every_variation_reads_clean(self):
        import datetime as dt
        import random
        import chatter
        import threads
        L = [x[1] for x in threads.THREADS] + threads.VENT + threads.MENTOR + threads.NEWBIE + [threads.back(None)[1], threads.order("갈비탕", "규동", chatter.josa), threads.order("규동", "규동", chatter.josa)]
        L += [[(k % 2, x) for k, x in enumerate(v)] for D in (threads.HOBBY, threads.MORE_HOBBY) for v in D.values()]
        for month in range(1, 13):
            for wd in range(5):
                for m in range(0, 1440, 45):
                    for wx in ({"temp": -12, "prev": -5, "snow": True}, {"temp": 27, "prev": 20, "rain": True}):
                        L += [x[1] for x in threads.timely_threads({"day": dt.date(2027, month, 28 if wd else 3), "wx": wx, "menu": ["갈비탕", "규동", "포케 볼"]}, m, wd)] if m % 90 == 0 else []
        r = random.Random(1)
        for th in {str(x): x for x in L}.values():
            for _ in range(12):
                for _, x in chatter.vary(r, th):
                    self.assertNotRegex(x, r"[{}|=]|[?!]\.|\.\.(?!\.)|  ")
                    self.assertLessEqual(len(x), 44, x)
                    self.assertRegex(x, r"[.?!…]$")

    def test_people_do_not_repeat_themselves(self):
        import collections
        import datetime as dt
        import random
        import chatter
        S = {i: {"rel": {"mentor": None}, "hobby": ["등산", "체스"], "dept": "x"} for i in "abcdef"}
        A, r, n = {i: {"stress": .3} for i in S}, random.Random(3), collections.Counter()
        for d in range(4, 9):
            used = set()
            for m in (605, 700, 800, 930, 1000):
                g = r.sample(sorted(S), 2)
                x = chatter.personal(r, S, A, g, used, m, d - 4, {"day": dt.date(2027, 1, d), "menu": ["갈비탕", "규동", "포케 볼"]})
                for i in g:
                    n[i, x["lines"][0][1]] += 1
        self.assertEqual(max(n.values()), 1, n.most_common(1))


if __name__ == "__main__":
    unittest.main()
