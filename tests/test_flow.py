"""보고 절차: 단계를 건너뛰지 않고, 앞 단계의 결과물이 다음 단계의 입력이 되는지."""
import datetime as dt
import pathlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import flow
from common import KST, read_json


class FlowTest(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        flow.ROOT = pathlib.Path(self.t.name)
        flow.FLOW = flow.ROOT / "_flow"
        flow._enrich = lambda f: None  # 실제 명부와 자료철 없이 절차만 본다
        flow._question = lambda f, boss: None
        self.p = [mock.patch.object(flow, "here", lambda i, t: t), mock.patch.object(flow, "now_kst", lambda: dt.datetime(2027, 1, 4, 10, 0, tzinfo=KST))]  # 모두 출근한 월요일
        for p in self.p:
            p.start()

    def tearDown(self):
        for p in self.p:
            p.stop()
        self.t.cleanup()

    def draft(self, body, facts=()):
        flow.start("r1", "notes", "노트", "제목", "aapl_sr", body, [{"n": 1, "url": "u"}], [], [], "head_bigtech", "cio", facts)
        return flow.open_flows()[0]

    def test_steps_run_in_order_and_build_on_each_other(self):
        f = self.draft("가격은 100이다 [1]. 이 종목은 역대급 기회다.\n\n## 출처\n[1] 야후", [["폭을 적었습니까?", "구간 폭은 7%다.", "구간 폭"]])
        seen = []
        while f["stage"] in flow.STEP:
            seen.append(flow.act(f))
            if seen[-1] == "검토":
                self.assertIn("역대급", f["body"])  # 검토는 의견만 낸다. 본문은 작성자가 고친다
                self.assertFalse((flow.ROOT / "notes" / "r1.json").exists())
        self.assertEqual(seen, ["기안", "검토", "수정", "협조", "결재"])
        if (flow.FLOW / "r1.json").exists():  # 결재를 마치면 정규 발행 시각을 기다린다
            self.assertEqual(f["stage"], "발행")
            self.assertIn(f["plan"]["발행"][11:16], ("08:30", "12:30", "16:30"))
            flow.publish(f)
        r = read_json(flow.ROOT / "notes" / "r1.json")
        self.assertNotIn("역대급", r["body"])
        self.assertLess(r["body"].index("구간 폭은 7%다."), r["body"].index("## 출처"))
        self.assertIn("역대급", r["draft"])
        self.assertEqual([s["step"] for s in r["approval"]], seen)

    def test_a_fresh_daily_replaces_the_one_left_waiting(self):
        go = lambda i: flow.start(i, "trends", "발언", "제목", "sns_0", "본문 [1].", [{"n": 1, "url": "u"}], [], [], "reg_0", "cio")
        go("voices-2027-01-02-s4"), go("note-x-2027-01-02"), go("voices-2027-01-04-s4")
        self.assertEqual(sorted(f["id"] for f in flow.open_flows()), ["note-x-2027-01-02", "voices-2027-01-04-s4"])
        self.assertEqual(read_json(flow.ROOT / "_held" / "voices-2027-01-02-s4.json")["stage"], "거둠")

    def test_editions(self):
        at = lambda h, m: dt.datetime(2027, 1, 4, h, m, tzinfo=KST)
        s = lambda *a: (lambda n, x: (n, x.strftime("%d %H:%M")))(*flow.slot(*a))
        self.assertEqual(s(at(6, 20), "아침판"), ("아침판", "04 08:30"))
        self.assertEqual(s(at(6, 20), "낮판"), ("낮판", "04 12:30"))
        self.assertEqual(s(at(8, 0), "아침판"), ("낮판", "04 12:30"))  # 한 시간이 안 남았으면 다음 판
        self.assertEqual(s(at(16, 0), "아침판"), ("아침판", "05 08:30"))

    def test_rule_steps_in_only_at_the_deadline(self):
        f = self.draft("가격은 100이다 [1].")
        out = lambda: dt.datetime.fromisoformat(flow.open_flows()[0]["plan"]["발행"])
        for k in (1, 2):  # 기한을 넘기면 두 번까지 다음 판으로 미루고 담당자를 더 기다린다
            t = out()
            self.assertEqual(flow.advance(t - dt.timedelta(minutes=5)), 0)
            self.assertEqual((len(flow.open_flows()[0]["slipped"]), flow.open_flows()[0]["stage"]), (k, "기안"))
            self.assertGreater(out(), t)
        t = out()
        self.assertEqual(flow.advance(t - dt.timedelta(minutes=40)), 0)
        self.assertGreater(flow.advance(t - dt.timedelta(minutes=5)), 3)
        self.assertEqual(flow.open_flows()[0]["stage"], "발행")
        flow.advance(t)
        self.assertEqual(read_json(flow.ROOT / "notes" / "r1.json")["published_at"][11:16], t.strftime("%H:%M"))

    def test_missing_source_is_held(self):
        f = self.draft("근거는 여기다 [2].")
        while f["stage"] in flow.STEP:
            flow.act(f)
        self.assertEqual(f["stage"], "반려")
        self.assertFalse((flow.ROOT / "notes" / "r1.json").exists())
        self.assertTrue((flow.ROOT / "_held" / "r1.json").exists())

    def test_agent_cannot_invent_numbers(self):
        f = self.draft("가격은 100이다 [1].", [["폭?", "폭은 7%다.", "폭은"]])
        flow.act(f)
        flow.act(f, {"opinions": [{"text": "폭을 적을 것"}], "talk": [["reviewer", "폭이 없네요."]]})
        flow.act(f, {"changes": [{"before": "", "after": "내년에 250까지 간다."}]})
        self.assertNotIn("250", f["body"])

    def test_author_writes_the_draft(self):
        src = "핵심 요약: 가격은 100이다 [1].\n\n## 출처\n[1] 야후"
        mine = "핵심 요약: 지금 가격 100은 구간의 가운데다 [1]. " + "저는 이 자리에서 방향보다 폭을 먼저 봅니다. " * 14
        f = self.draft(src)
        flow.act(f, {"title": "가운데에 선 가격 100", "body": mine})
        self.assertIn("폭을 먼저 봅니다", f["body"])
        self.assertTrue(f["body"].endswith("[1] 야후") and f["title"] == "가운데에 선 가격 100" and f["stage"] == "검토")
        for bad in (mine + "목표는 250이다.", mine.replace("[1]", "[3]"), "짧다"):
            self.tearDown(), self.setUp()
            f = self.draft(src)
            flow.act(f, {"body": bad})
            self.assertEqual(f["body"], src)  # 자료에 없는 숫자·출처, 너무 짧은 글은 받지 않는다

    def test_note_without_financials_goes_back_once(self):
        f = self.draft("근거는 여기다 [1].")
        f["evidence"] = ["매출은 7억 달러다 [2].", {"n": 2, "url": "fin"}]
        seen = []
        while f["stage"] in flow.STEP:
            seen.append(flow.act(f))
        self.assertEqual(seen, ["기안", "검토", "협조", "수정", "협조", "결재"])
        self.assertIn("매출은 7억 달러다", f["body"])
        self.assertIn("fin", [s["url"] for s in f["sources"]])

    def test_old_document_is_rescheduled(self):
        self.draft("가격은 100이다 [1].")
        f = flow.open_flows()[0]
        f["plan"] = {k: "2027-01-04T08:00+09:00" for k in flow.STEP}
        f.pop("late")  # 정규 발행 전에 시작한 옛 문서
        flow.write_json(flow.FLOW / "r1.json", f)
        flow.advance(dt.datetime(2027, 1, 4, 18, 50, tzinfo=KST))
        p = flow.open_flows()[0]["plan"]
        self.assertEqual([p[s][8:16] for s in (*flow.STEP, "발행")], ["05T07:10", "05T07:30", "05T07:45", "05T08:00", "05T08:15", "05T08:30"])  # 퇴근 전에 못 마치면 다음 날 아침에

    def test_repair_request_goes_back_once_and_rejection_stands(self):
        self.draft("가격은 100이고 순위는 23개 가운데 8번째다 [1].")
        (flow.FLOW / "decide").mkdir(exist_ok=True)
        put = lambda k, d: flow.write_json(flow.FLOW / "decide" / f"r1.{k}.json", d)
        new = "가격은 100이다 [1]. 순위는 23개 가운데 8번째다 [1]. " + "지금 값의 뜻을 차분히 적는다. " * 12
        put("기안", {"title": "새 제목", "body": new, "note": "다시 썼다"})
        put("검토", {"opinions": []})
        put("협조", {"result": "보완 요청", "note": "8번째의 원값을 찾지 못했다"})
        while flow.apply():
            pass
        f = flow.open_flows()[0]
        self.assertEqual((f["stage"], flow.key(f), f["steps"][-1]["result"]), ("수정", "수정", "보완 요청"))
        self.assertIn("8번째", f["given"])
        put("수정", {"changes": [{"before": "", "after": "순위는 회사가 계산한 값이다.", "why": "원값을 밝힌다"}]})
        flow.apply()
        f = flow.open_flows()[0]
        self.assertEqual((f["stage"], flow.key(f)), ("협조", "협조2"))
        self.assertEqual(flow.apply(), 0)  # 먼저 쓴 협조 결정을 또 읽지 않는다
        put("협조2", {"result": "반려", "note": "그래도 확인되지 않는다"})
        flow.apply()
        self.assertEqual(flow.open_flows(), [])

    def test_graph_goes_in_when_the_boss_likes_graphs(self):
        import coach
        from unittest import mock
        g = "::막대 연 매출 (억 달러) | 2025.1 1,305 | 2026.1 2,159 | 자료: 재무제표\n매출은 1,305억 달러에서 2,159억 달러로 늘었다."
        f = {"id": "x", "kind": "daily", "author": "a", "reviewer": "b", "facts": [], "series": [g], "body": "결론이다 [1].\n\n## 5. 재무제표에서 확인한 것\n매출이 늘었다 [1].\n\n## 주석\n없음", "steps": [], "tickers": []}
        with mock.patch.object(coach, "chart", lambda i: 2 if i == "b" else 0), mock.patch.object(coach, "style", lambda i: "직설"), mock.patch.object(flow, "_question", lambda *a: None):
            r = flow._review(f, lambda s: [])
        self.assertEqual([o["answer"] for o in r["opinions"]], [g])
        with mock.patch.object(coach, "style", lambda i: "직설"):
            self.assertEqual(flow._graph(f), [g])
        self.assertLess(f["body"].index("매출이 늘었다"), f["body"].index(g))
        self.assertLess(f["body"].index(g), f["body"].index("## 주석"))
        self.assertTrue(flow.nums(g) <= flow._known({"kind": "daily", "facts": [], "series": [g]}))

    def test_plan_fits_working_hours(self):
        at = lambda d, h, m: dt.datetime(2027, 1, d, h, m, tzinfo=KST)
        p = flow.schedule(at(4, 15, 30), at(5, 8, 30))  # 다음 날 나갈 문서는 오늘 퇴근 전에 마친다
        self.assertEqual([p[s][8:16] for s in flow.STEP], ["04T15:50", "04T16:00", "04T16:10", "04T16:20", "04T16:30"])
        p = flow.schedule(at(4, 6, 20), at(4, 8, 30))
        self.assertEqual([p[s][11:16] for s in flow.STEP], ["07:10", "07:30", "07:45", "08:00", "08:15"])
        self.assertTrue(all(p[a] < p[b] for a, b in zip(flow.STEP, flow.STEP[1:])))

    def test_note_written_by_its_author_starts_at_review(self):
        self.draft("가격은 100이다 [1].")
        flow.drafted("r1", "직접 썼다")
        f = flow.open_flows()[0]
        self.assertEqual((f["stage"], f["steps"][0]["by"]), ("검토", "agent"))
        self.assertLess(f["plan"]["기안"], f["plan"]["검토"])


class BusinessTest(unittest.TestCase):
    """리포트는 재무만 보고 쓰지 않는다."""
    def test_note_without_business_goes_back_once(self):
        g = "결론이다 [1].\n\n## 1. 투자 포인트: 새 칩이 수요를 잇는다\n기술과 제품: 새 칩을 낸다 [4].\n\n고객 반응: 다시 산다 [5].\n\n## 3. 값\n싸다 [1].\n\n## 출처\n[4] 가"
        f = lambda body, steps=(): {"kind": "notes", "given": g, "body": body, "steps": list(steps)}
        self.assertIn("새 칩", flow._biz_gap(f("싸다 [1].\n\n## 출처\n[4] 가"))[0]["answer"])
        self.assertIsNone(flow._biz_gap(f("새 칩이 팔린다 [4].")))  # 얼마나 쓸지는 작성자에게 달렸다
        self.assertIsNone(flow._biz_gap(f("싸다 [1].", [{"step": "기안", "by": "agent", "result": "기안", "note": "이번에는 금리가 더 커서 사업은 뺐다"}])))
        self.assertIsNone(flow._biz_gap(f("싸다 [1].", [{"step": "협조", "result": "보완 요청"}])))  # 한 번만 돌려보낸다
        self.assertIsNone(flow._biz_gap({"kind": "notes", "given": "자료가 없다.", "body": "싸다 [1].", "steps": []}))

    def test_weight_follows_the_writer_and_the_company(self):
        import business
        s = lambda d: {"desk": d}
        self.assertEqual(business.order(s("health"), "숫자"), ["sells", "tech"])
        self.assertEqual(business.order(s("health"), "새로움")[:2], ["tech", "demand"])
        self.assertEqual(len(business.order(s("consumer"), "새로움")), 6)
        self.assertNotEqual(business.order(s("semi"), "근거"), business.order(s("consumer"), "근거"))

    def test_hard_words_are_explained_once(self):
        import re
        import business
        D = {"엘리퀴스": ("피가 굳는 것을 막는 약", True), "위약 보정": ("가짜 약과 견준 효과", False), "위약": ("가짜 약", False), "엘렉스피오": ("혈액암 주사", True)}
        rx = re.compile("|".join(r"(?<![A-Za-z0-9가-힣])" + re.escape(k) for k in sorted(D, key=len, reverse=True)))
        with mock.patch.dict(business._T, {"t": D, "rx": rx}, clear=True):
            seen = set()
            self.assertEqual(business.gloss("엘리퀴스는 늘고 위약 보정 효과도 컸다. 엘리퀴스가 이끈다.", seen), "엘리퀴스(피가 굳는 것을 막는 약)는 늘고 위약 보정(가짜 약과 견준 효과) 효과도 컸다. 엘리퀴스가 이끈다.")
            self.assertEqual(business.gloss("엘렉스피오(엘라나타맙)의 시험", seen), "엘렉스피오(엘라나타맙, 혈액암 주사)의 시험")
            self.assertEqual(business.gloss("위약과 엘렉스피오", set(), (), 0), "위약과 엘렉스피오(혈액암 주사)")  # 말수가 적어도 이름은 푼다
            self.assertEqual(flow._bare("엘리퀴스는 늘었다. 엘렉스피오(혈액암 주사)도."), {"엘리퀴스": "피가 굳는 것을 막는 약"})

    def test_units_read_in_korean(self):
        import business
        for a, b in (("매출은 16,583 million 달러다.", "매출은 165.8억 달러다."), ("전망은 62.0 to 64.0 billion 달러다.", "전망은 620억~640억 달러다."), ("391.0십억 달러를 벌었다.", "3,910억 달러를 벌었다."),
                     ("1.2 trillion 달러", "1.2조 달러"), ("0.5 million 유로", "50만 유로"), ("25.4 Billion 달러를 690 basis points 깎았다", "254억 달러를 6.9%포인트 깎았다"), ("57.8백만 대로 줄고 15.0십억에서 늘었다", "5,780만 대로 줄고 150억에서 늘었다"), ("195십억~205십억 달러", "1,950억~2,050억 달러"), ("메모리 16GB를 쓴다.", "메모리 16GB를 쓴다.")):
            self.assertEqual(business.ko(a), b)

    def test_facts_are_checked_against_the_page(self):
        import business
        import sources
        w = {"part": "tech", "fact": "새 칩은 72GB 메모리를 쓴다.", "read": "공급이 먼저 풀려야 한다.", "name": "발표", "publisher": "회사", "url": "https://x", "seen": ["Rubin", "memory"]}
        with mock.patch.object(sources, "_open_public", lambda u: "<p>The Rubin chip has 72 GB of memory.</p>"):
            self.assertEqual(business.verify(w)[0]["fact"], w["fact"])
            self.assertIsNone(business.verify({**w, "fact": "새 칩은 96GB 메모리를 쓴다."})[0])
            self.assertIsNone(business.verify({**w, "seen": ["Rubin", "delay"]})[0])
            self.assertIsNone(business.verify({**w, "read": "매출이 30% 는다."})[0])  # 판단에 숫자를 지어내지 않는다


class NewsroomTest(unittest.TestCase):
    """사업 자료는 회사와 당국이 직접 낸 원문에서 시작하고, 나온 날을 안다."""
    def test_every_stock_has_an_official_channel(self):
        import newsroom
        from common import COMPANY, read_json
        T = {s["ticker"] for s in read_json(COMPANY / "universe.json")["stocks"]}
        self.assertEqual((T - set(newsroom.FEED), T - set(newsroom.HOME)), (set(), set()))

    def test_lists_are_read(self):
        import newsroom
        rss = '<?xml version="1.0" encoding="utf-8"?><rss><channel><item><title>A &amp; B</title><link>https://x/1</link><pubDate>Thu, 17 Dec 2026 16:01:00 -0500</pubDate></item></channel></rss>'
        self.assertEqual(newsroom.read_feed(rss), [("2026-12-17", "A & B", "https://x/1")])
        page = '<p>Dec 5, 2026</p><a href="/news/one-two"><h3>The first long headline</h3></a><p>04 December 2026</p><a class="b" href="/news/three-four">Read more</a><a href="/news/no-date">The third long headline</a>'
        self.assertEqual(newsroom.read_page(page, "https://x/news", r"/news/[a-z-]+"), [("2026-12-05", "The first long headline", "https://x/news/one-two"), ("2026-12-04", "three four", "https://x/news/three-four")])

    def test_grades(self):
        import newsroom
        for u, g in (("https://nvidianews.nvidia.com/a", "원문"), ("https://www.prnewswire.com/a", "원문"), ("https://www.fda.gov/a", "원문"), ("https://finviz.com/a", "옮김"), ("https://notnvidia.com/a", "보도"), ("https://www.cnbc.com/a", "보도")):
            self.assertEqual(newsroom.grade("NVDA", u), g, u)

    def test_dates_are_found_on_the_page(self):
        import business
        for x in ("<time>2026-10-29T16:00Z</time>", "October 29, 2026", "Oct. 29, 2026", "29 October 2026", "29-Oct-2026", "October 29<sup>th</sup>, 2026", "10/29/2026", '<script>{"datePublished":"2026-10-29"}</script>', "2026년 10월 29일"):
            self.assertTrue(business.dated(x, "2026-10-29"), x)
        self.assertFalse(business.dated("October 2, 2026 and 2026-10-2", "2026-10-29"))
        self.assertFalse(business.dated("October 29, 2026", "2026-10-2"))
        self.assertTrue(business.dated("Published in October 2026", "2026-10"))

    def test_check_keeps_only_dated_originals(self):
        import business
        import sources
        from common import now_kst
        d, out = now_kst().date().isoformat(), {}
        w = {"part": "tech", "at": d, "fact": "새 칩은 72GB 메모리를 쓴다.", "read": "공급이 먼저 풀려야 한다.", "name": "발표", "publisher": "회사", "url": "https://nvidia.com/a", "seen": ["Rubin", "memory"]}
        I = [w, {**w, "url": "https://finviz.com/a"}, {k: v for k, v in w.items() if k != "at"}, {**w, "at": "2020-01-02"}]
        with mock.patch.object(business, "read_json", lambda p: {"items": I} if p.parent == business.DECIDE else None), mock.patch.object(business, "write_json", lambda p, x: out.update(x)),                 mock.patch.object(sources, "_open_public", lambda u: f"<time>{d}</time><p>The Rubin chip has 72 GB of memory.</p>"):
            bad = [e for _, e in business.check({"ticker": "NVDA", "desk": "semi", "team": ["a", "b", "c"]})]
        self.assertEqual(([x["url"] for x in out["items"]], len(bad)), ([w["url"]], 3))

    def test_fresh_and_fitting_sources_come_first(self):
        import datetime as dt
        import business
        from common import now_kst
        d = lambda n: (now_kst().date() - dt.timedelta(days=n)).isoformat()
        x = lambda part, at, url: {"part": part, "at": at, "fact": url, "read": "본다", "name": "가", "publisher": "나", "url": url, "on": d(0), "by": "b", "h": url}
        I = [x("sells", d(300), "https://nvidia.com/old"), x("sells", d(5), "https://www.cnbc.com/new"), x("sells", d(40), "https://nvidia.com/q"), x("people", d(3), "https://nvidia.com/love"), x("people", d(50), "https://www.cnbc.com/survey"), x("tech", d(300), "https://nvidia.com/t"), x("rival", d(400), "https://www.cnbc.com/r"), {**x("boss", d(1), "https://nvidia.com/b"), "at": ""}]
        gone = x("people", d(1), "https://www.cnbc.com/withdrawn")
        with mock.patch.object(business, "read_json", lambda p: {"items": I if p.parent == business.DECIDE else [gone, *I]}), mock.patch.object(business, "_hash", lambda w: w["h"]):
            L = business.load({"ticker": "NVDA", "desk": "semi"})
            self.assertEqual([y["url"] for y in L["sells"]], ["https://nvidia.com/q", "https://www.cnbc.com/new"])  # 반년 지난 것은 새것이 있으면 쓰지 않는다
            self.assertEqual(L["people"][0]["url"], "https://www.cnbc.com/survey")  # 고객 반응은 회사 밖의 눈이 먼저
            self.assertTrue(L["tech"][0]["stale"])
            self.assertFalse({"rival", "boss"} & set(L))  # 한 해가 지난 것, 날짜를 모르는 것
            W = " ".join(business.weak({"ticker": "NVDA", "desk": "semi"}))
        self.assertIn("반년이 지난 것뿐", W)
        self.assertIn("경쟁: 비었음", W)


class PictureTest(unittest.TestCase):
    """이용이 풀린 사진만, 찍은 사람과 조건을 밝혀서."""
    def test_only_free_pictures(self):
        import pictures
        good = "::사진 인슐린 펜 | https://thumb.wikimedia.org/wikipedia/commons/thumb/7/79/a.jpg/960px-a.jpg | 자료: M. V, CC BY-SA 4.0, 위키미디어 공용"
        self.assertTrue(pictures.ok(good))
        for bad in (good.replace("thumb.wikimedia.org", "cdn.news.com"), good.replace("CC BY-SA 4.0", "All rights reserved"), good.replace("https", "http"), "::사진 그림 | https://upload.wikimedia.org/a.jpg"):
            self.assertFalse(pictures.ok(bad), bad)
        self.assertEqual(pictures.clean("가\n" + good.replace("thumb.wikimedia.org", "x.com") + "\n나\n" + good), "가\n나\n" + good)
        self.assertEqual(flow.nums("매출 12%\n" + good), {"12"})  # 사진의 주소는 본문의 숫자가 아니다

    def test_caption_must_be_written(self):
        import pictures
        x = {"url": "https://thumb.wikimedia.org/a/960px-a.jpg", "by": "M", "license": "CC0"}
        self.assertFalse(pictures.ok(pictures.line(x)))  # 설명을 쓰지 않고 붙이기만 한 사진은 싣지 않는다
        self.assertTrue(pictures.ok(pictures.line(x, "주사 펜")))

    def test_ease(self):
        import coach
        easy = "약이 몸에 오래 남는다. 그래서 한 달에 한 번만 맞는다."
        self.assertGreater(coach.ease(easy), coach.ease("매출 12억, 이익 3억, 비용 9억, 세금 1억, 부채 30억, 현금 4억이 엇갈리며 나타났다."))


class SectorTest(unittest.TestCase):
    """산업 연구는 과거를 길게 보고, 지금은 새것만 본다."""
    def test_old_cases_are_allowed_only_as_history(self):
        import business
        import sectors
        w = {"part": "past", "at": "2012-05-01", "fact": "옛 약은 부작용으로 거둬들였다.", "read": "이번에도 안전성이 먼저다.", "name": "가", "publisher": "FDA", "url": "https://www.fda.gov/a", "seen": ["a", "b"]}
        out = {}
        with mock.patch.object(sectors, "read_json", lambda p: {"items": [w, {**w, "part": "market"}]} if p.parent == sectors.DECIDE else None), mock.patch.object(sectors, "write_json", lambda p, x: out.update(x)), mock.patch.object(business, "verify", lambda w: (business.shape(w), None)):
            bad = sectors.check("health")
        self.assertEqual(([x["part"] for x in out["items"]], [e for _, e in bad]), (["past"], ["한 해가 지난 것"]))


class RealWorldTest(unittest.TestCase):
    """현실의 한계: 공사하는 방에는 들어가지 못하고, 같은 벽을 두 번 쓰지 못한다."""
    def test_closed_while_building(self):
        import datetime as dt
        import works
        L = [{"room": "s6_pantry", "kind": "방 확장", "from": "2027-01-06", "to": "2027-01-07"}, {"room": "semi_desk", "kind": "방 확장", "from": "2027-01-06", "to": "2027-01-07"}]
        with mock.patch.object(works, "ledger", lambda: L):
            self.assertEqual((works.closed(dt.date(2027, 1, 6)), works.closed(dt.date(2027, 1, 8))), ({"s6_pantry", "semi_desk"}, set()))


class WorksCalendarTest(unittest.TestCase):
    """사내 달력의 공사: 계약하기 전에는 공사 날짜를 미리 적지 않는다."""
    def test_dates_only_after_contract(self):
        import datetime as dt
        import works
        L = [{"name": "6F 탕비실 확장", "kind": "방 확장", "room": "s6_pantry", "op": {"do": "widen"}, "crew": 5, "from": "2027-01-06", "to": "2027-01-07",
              "steps": [{"d": "2027-01-04", "m": 600, "k": "공고"}, {"d": "2027-01-05", "m": 660, "k": "개찰"}, {"d": "2027-01-05", "m": 900, "k": "계약"}, {"d": "2027-01-06", "m": 570, "k": "착공"}, {"d": "2027-01-07", "m": 1000, "k": "준공"}]}]
        see = lambda d, now: [x[1] for x in works.agenda(dt.date(2027, 1, d), now, L)]
        early, late = dt.datetime(2027, 1, 4, 11), dt.datetime(2027, 1, 5, 16)
        self.assertEqual((see(5, early), see(6, early)), (["6F 탕비실 확장 견적 개봉"], []))
        self.assertEqual((see(6, late), see(7, late)), (["공사: 6F 탕비실 확장"], ["6F 탕비실 확장 준공 검사", "공사: 6F 탕비실 확장"]))


class ConstructionSeatTest(unittest.TestCase):
    """공사하는 방: 벽 옆은 옮기고, 나머지는 저마다 정한다. 에이전트가 정한 것이 먼저다."""
    def test_each_decides(self):
        import types
        import works
        S = {f"p{k}": {"room": "x_desk", "seat": ["x_desk", k], "power": k} for k in range(12)}
        rm = {"floors": [{"id": "6F", "rooms": [{"id": "x_desk", "rect": [0, 0, 600, 200], "seats": [{"x": 50 * k} for k in range(12)]}]}]}
        p = {"id": "q", "kind": "방 확장", "room": "x_desk"}
        D = types.SimpleNamespace(S=S, ai={"p0": {"place": "move"}, "p1": {"place": "stay"}}, tr={i: dict(E=.5, A=.5, N=1.0 if i == "p1" else 0.0) for i in S})
        with mock.patch.object(works, "read_json", lambda f: rm):
            go = works.choose(D, p, list(S))
        self.assertEqual(set(go), {"p0", "p9", "p10", "p11"})  # 벽 옆 셋과 스스로 옮기겠다는 한 사람


class OpinionTest(unittest.TestCase):
    """투자의견: 시점마다 낸다. 담당자의 의견이 있으면 무게대로 모으고, 없으면 평소 오르는 만큼을 빼고 본다."""
    def test_call(self):
        import target
        self.assertEqual([target.opinion(x, 252, .3) for x in (12, 6, -1)], ["매수", "중립", "매도"])
        self.assertEqual([target.opinion(x, 252, .3) for x in (20, -9)], ["적극매수", "적극매도"])
        V = lambda *L: [{"call": c, "w": w} for c, w in L]
        self.assertEqual((target.vote(V(("매수", 60), ("중립", 50))), target.vote(V(("매도", 80), ("매수", 30))), target.vote([{"w": 1}])), ("매수", "매도", None))
        self.assertEqual((target.vote(V(("적극매수", 60), ("매수", 40))), target.vote(V(("적극매수", 30), ("매수", 70)))), ("적극매수", "매수"))


class SignerTest(unittest.TestCase):
    """결재선: 간부회의가 바꾼 날부터 따르고, 쓰거나 검토한 사람은 결재하지 않는다."""
    def test_line(self):
        import datetime as dt
        import reform
        R = {"head_semi": {"rank": "과장"}, "nvda_sr": {"rank": "수석 애널리스트"}}
        p = {"kind": "결재선", "name": "노트는 과장 전결", "what": "종목 노트는 과장이 마지막으로 결재한다", "why": "빨리 내려고", "doc": "notes", "approver": "head_semi"}
        self.assertEqual(reform.clean(p, "cio", R)["approver"], "head_semi")
        self.assertIsNone(reform.clean({**p, "approver": "nvda_sr"}, "cio", R))
        self.assertIsNone(reform.clean({**p, "doc": "daily"}, "cio", R))
        with mock.patch.object(reform, "read_json", lambda f: {"notes": {"approver": "vc", "from": "2027-01-06"}}):
            s = lambda d, *who: reform.signer("notes", "cio", dt.date(2027, 1, d), who)
            self.assertEqual((s(5), s(6), s(6, "vc")), ("cio", "vc", "cio"))


class DelayTest(unittest.TestCase):
    """공사의 계획: 늦어지는 것은 예정일이 되어야 알려지고, 그 전에는 달력에 예정대로 보인다."""
    def test_slip_is_told_on_due_day(self):
        import datetime as dt
        import works
        p = {"name": "방", "kind": "가벽 설치", "room": "zz", "op": {"do": "wall"}, "crew": 5, "from": "2027-01-06", "to": "2027-01-08", "due": "2027-01-07", "late": "자재",
             "steps": [{"d": "2027-01-04", "m": 600, "k": "공고"}, {"d": "2027-01-05", "m": 900, "k": "계약"}, {"d": "2027-01-08", "m": 1000, "k": "준공"}]}
        at = lambda d, h: dt.datetime(2027, 1, d, h)
        see = lambda d, now: [x[1] for x in works.agenda(dt.date(2027, 1, d), now, [p])]
        self.assertEqual(see(8, at(6, 10)), ["방: 오늘부터 씁니다"])
        self.assertEqual(see(8, at(7, 16)), ["방 준공 검사", "공사: 방"])
        self.assertEqual((see(11, at(6, 10)), see(11, at(7, 16))), ([], ["방: 오늘부터 씁니다"]))


class TierTest(unittest.TestCase):
    """모델은 직급을 따른다: 수석이 과장이 되면 opus, 내려오면 sonnet."""
    def test_follows_rank(self):
        import agents
        s = {"rank": "애널리스트"}
        got = [agents.tier({**s, "rank": r})[1] for r in ("애널리스트", "수석 애널리스트", "과장", "수석 애널리스트", "회장")]
        self.assertEqual(got, ["haiku", "sonnet", "opus", "sonnet", "fable"])


class TieTest(unittest.TestCase):
    def test_close_and_rival_at_once(self):
        import society
        self.assertEqual([society.tie(*x) for x in ((70, 60), (20, 60), (48, 60), (70, 10), (20, 10))], ["친하지만 겨루는 사이", "껄끄러운 경쟁자", "경쟁 상대", "가까운 사이", "서먹한 사이"])


class StatementTest(unittest.TestCase):
    """발언은 건수가 아니라 내용과 힘, 번지는 곳으로 본다."""
    X = {"at": "2027-01-04", "said": "반도체 관세를 25%로 올리겠다고 했다.", "claim": "관세를 실제로 올리겠다는 말", "aim": "협상 상대를 움직이려는 말로 본다", "power": "결정권", "did": "실행", "scope": "경제 전체", "power_why": "관세는 행정명령으로 정할 수 있다",
         "reach": "수입 원가를 거쳐 서버 가격으로 번진다", "when": "몇 주", "hits": {"NVDA": "down", "없는종목": "up"}, "watch": "시행일이 적힌 문서", "url": "https://x"}

    def test_shape(self):
        import statements
        x, err = statements.shape("가", self.X)
        self.assertEqual((err, x["hits"]), (None, {"NVDA": "down"}))
        self.assertIsNone(statements.shape("가", {**self.X, "power": "대단함"})[0])
        self.assertIsNone(statements.shape("가", {**self.X, "reach": "이익이 40% 준다"})[0])  # 해석에 숫자를 지어내지 않는다

    def test_power_outweighs_noise(self):
        import statements
        x = statements.shape("가", self.X)[0]
        with mock.patch.object(statements, "reaction", lambda x: [("NVDA", -3.0, 1.5, "2027-01-05")] if x["power"] == "결정권" else []):
            self.assertGreater(statements.weight(x), statements.weight({**x, "power": "의견"}))
            self.assertGreater(statements.weight({**x, "hits": {}}), statements.weight({**x, "did": "예고", "scope": "한 회사"}))  # 서명한 관세가 한 회사의 계획보다 무겁다


class WritingTest(unittest.TestCase):
    """글의 버릇을 재고, 작성자와 검토자에게 돌려준다."""
    def test_look_and_learn(self):
        import coach
        a = "매출이 늘어나는 속도보다 재고가 쌓이는 속도가 더 빠르다는 점을 먼저 본다."
        bad = f"{a} 둘째 문장이다.\n\n{a} 마지막이다."
        doc = {"id": "r0", "author": "w", "date": "2027-01-04", "body": bad, "approval": [{"who": "b", "step": "검토", "by": "agent", "opinions": [{"kind": "문장", "text": "두 번 말하지 마세요."}]}]}
        with mock.patch.dict(coach._c, {"d": [doc], "k": {"r0": {coach._key(s) for s in coach._sents(bad)}}}), mock.patch.object(coach, "_who", lambda i, d=None: i):
            x = coach.look(bad)
            self.assertEqual((x["n"][0], x["dup"][0][0]), (1, a))
            self.assertLess(x["score"], coach.look("한 번만 말한다. 그리고 끝낸다.")["score"])
            w = coach.writing("w", "b")
            self.assertEqual(w["author"]["told"], ["두 번 말하지 마세요."])
            self.assertTrue(w["author"]["left"] and w["reviewer"]["left"])  # 쓴 사람의 버릇이고, 넘긴 사람이 놓친 것이다
            self.assertEqual(coach.writing("w", "b", "r0")["author"]["docs"], 0)


class OneAtATime(unittest.TestCase):
    """한 사람은 같은 시각에 두 건을 보지 않는다."""
    @mock.patch.object(flow, "here", lambda i, t: t)
    def test_queue(self):
        import datetime as dt
        import json
        import pathlib
        import tempfile
        from unittest import mock
        import flow
        now = dt.datetime(2027, 1, 4, 10, 1, tzinfo=dt.timezone(dt.timedelta(hours=9)))
        with tempfile.TemporaryDirectory() as d:
            R = pathlib.Path(d)
            (R / "_flow").mkdir()
            with mock.patch.object(flow, "ROOT", R), mock.patch.object(flow, "FLOW", R / "_flow"):
                at = []
                for k in range(10):
                    f = {"id": f"n{k}", "partner": "comp_1", "reviewer": "head", "author": "a", "approver": "cio", "steps": [{"who": "head", "step": "검토", "at": "2027-01-04T09:00+09:00"}]}
                    t = flow.turn(f, "협조", now)
                    f["steps"].append({"who": f["partner"], "step": "협조", "at": t})
                    (R / "_flow" / f"n{k}.json").write_text(json.dumps(f), encoding="utf-8")
                    at.append((f["partner"], t[11:16]))
        self.assertEqual(len(set(at)), 10)  # 같은 사람이 같은 분에 두 건을 보지 않는다
        self.assertEqual(at[0], ("comp_1", "10:01"))
        self.assertGreater(len({w for w, _ in at}), 2)  # 여럿이 나눠 본다


class AtWork(unittest.TestCase):
    """담당자가 사무실에 없으면 문서는 기다린다."""
    def setUp(self):
        import attend
        import coach
        P = {i: {"hours": [404, 1170]} for i in ("cio", "chairman")}
        self.off = {}
        ps = [mock.patch.object(coach, "people", lambda: P), mock.patch.object(attend, "load", lambda d: self.off.get(d.isoformat(), {})),
              mock.patch.object(flow, "read_json", lambda p: {"weekend": {"days": {"2027-01-09": ["cio"]}}})]
        for p in ps:
            p.start()
            self.addCleanup(p.stop)

    def at(self, i, d, h, m):
        return flow.here(i, dt.datetime(2027, 1, d, h, m, tzinfo=KST)).strftime("%d %H:%M")

    def test_waits_for_the_person(self):
        self.assertEqual(self.at("cio", 4, 10, 0), "04 10:00")
        self.assertEqual(self.at("cio", 4, 5, 0), "04 06:54")       # 출근 전
        self.assertEqual(self.at("cio", 4, 20, 0), "05 06:54")      # 퇴근 뒤
        self.assertEqual(self.at("chairman", 9, 8, 22), "11 06:54")  # 쉬는 토요일이면 월요일
        self.assertEqual(self.at("cio", 9, 8, 22), "09 09:15")      # 주말 근무자는 그날 나와서
        self.off["2027-01-04"] = {"cio": {"kind": "연차", "m": 0}, "chairman": {"kind": "오후 반차", "m": 780}}
        self.assertEqual(self.at("cio", 4, 10, 0), "05 06:54")
        self.assertEqual((self.at("chairman", 4, 12, 0), self.at("chairman", 4, 13, 0)), ("04 12:00", "05 06:54"))

    def test_document_waits(self):
        f = {"stage": "결재", "approver": "chairman"}
        t = lambda d, h: dt.datetime(2027, 1, d, h, 22, tzinfo=KST)
        self.assertEqual(flow.away(f, t(9, 8)).strftime("%d %H:%M"), "11 06:54")
        self.assertIsNone(flow.away(f, t(4, 8)))
        self.assertIsNone(flow.away(f, t(4, 6)))  # 곧 나올 사람의 일은 미리 써 둔다
        self.assertEqual(flow.slot(t(9, 8), "아침판")[1].strftime("%d %H:%M"), "11 08:30")


if __name__ == "__main__":
    unittest.main()
