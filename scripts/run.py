"""한 번의 실행: 수집 → 기준 예측(원장 추가) → 채점 → 백테스트 → 퀀트 일보 → 이벤트 기록 → 운영 상태 → 사이트 내보내기.

사용: python scripts/run.py           (수집 포함)
      python scripts/run.py --offline (이미 받은 시세로만)
"""
import datetime as dt
import re
import json
import shutil
import sys

import events
import feeds
import market
import quant
import reports
import diagnose
import society
import voice
from common import API, COMPANY, DATA, DISCLAIMER, HORIZONS, KST, now_kst, read_json, todays_session, write_json

WD = "월화수목금토일"


def share(r):
    """리포트를 메신저로 보냈을 때 제목과 첫머리가 카드로 펼쳐지는 쪽지. 열면 그 리포트로 간다."""
    import html
    q, gist = html.escape, re.sub(r" ?\[\d+\]|[*#`]", "", (r["body"].splitlines() or [""])[0].removeprefix("핵심 요약:")).strip()
    p = API / "share" / f"{r['id']}.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{q(r["title"])} | AURUM</title>
<meta property="og:type" content="article"><meta property="og:site_name" content="AURUM">
<meta property="og:title" content="{q(r["title"])}">
<meta property="og:description" content="{q(r["kind_name"])} · {q(gist[:110])} (AI가 만든 추정이며 투자 권유가 아닙니다)">
<meta property="og:image" content="https://anduli0.github.io/aurum/img/report-card.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<script>location.replace('../../#/report/{r["id"]}');</script></head>
<body><p><a href="../../#/report/{r["id"]}">{q(r["title"])}</a></p></body></html>
""", encoding="utf-8", newline="\n")


def kst(t):
    return t.strftime("%H:%M")


def main(offline=False):
    t0 = now_kst()
    uni = read_json(COMPANY / "universe.json")
    if not (COMPANY / "roster.json").exists():
        import company
        company.build()
        uni = read_json(COMPANY / "universe.json")
    if not offline:
        import intake
        if intake.process(t0):  # 오너의 종목 분석 지시 (1F 창구)
            uni = read_json(COMPANY / "universe.json")
        import inquiry
        try:
            inquiry.process(t0)  # 오너의 질의: 맞는 부서가 바로 회신한다
        except Exception as e:
            print("질의 처리 실패", str(e)[:200])
        import rulebook
        rulebook.answers(t0)  # 오너 서한의 승인·반려
        uni = read_json(COMPANY / "universe.json")  # 승인한 종목 삭제가 있으면 바뀐다
    import needs
    __import__("garden").naming(t0)  # 옥상정원 이름: 공모를 열지, 무엇이 뽑혔는지
    needs.sync(t0)  # 비어 있는 자리, 직원이 낸 요청을 살피고 채용을 명부에 반영한다
    stocks, gone = uni["stocks"], [s for s in uni.get("removed", []) if market.load(s["ticker"])]  # gone: 분석 대상에서 뺀 종목. 새 예측은 없고 낸 예측의 채점만 잇는다
    log, real = [], []
    last = max((p.stem for p in (DATA / "runs").glob("*.json")), default="")
    # 5분마다 도는 실행의 시작·끝을 모두 적으면 하루 수천 건이 된다. 25분에 한 번만 기록하고, 실패와 발행은 늘 기록한다
    quiet = bool(last) and t0.strftime("%Y%m%d-%H%M%S") < (dt.datetime.strptime(last, "%Y%m%d-%H%M%S") + dt.timedelta(minutes=25)).strftime("%Y%m%d-%H%M%S")

    def step(name, actor, room, fn, only=False):
        """only: 실제로 처리한 일이 있을 때만 일지에 적는다."""
        s = now_kst()
        try:
            res = fn()
            ok = True
        except Exception as e:  # 실패는 실패로 기록하고 다음 단계로
            res, ok = str(e)[:200], False
        e_ = now_kst()
        log.append({"step": name, "start": s.isoformat(timespec="seconds"), "end": e_.isoformat(timespec="seconds"), "ok": ok,
                    "detail": res if not ok else None})
        if ok and (quiet or only and not res):
            return res
        real.append(events.ev(s.isoformat(timespec="minutes"), "work_start", actor, room, f"{name} 시작합니다.",
                              run_t=s.isoformat(timespec="seconds"), dur=3))
        real.append(events.ev(e_.isoformat(timespec="minutes"), "work_done" if ok else "alert", actor, room,
                              f"{name} 끝났습니다." if ok else f"{name}: 상대 서버가 혼잡해 이번에는 받지 못했습니다. 앞서 받은 자료를 쓰고 곧 다시 받겠습니다." if re.search(r"429|50\d|timed out|혼잡", res) else f"{name} 실패했습니다.", run_t=e_.isoformat(timespec="seconds")))
        return res if ok else None

    col, extra = None, {}
    if not offline:
        col = step("시세 수집", "admin_1", "server_room", market.collect)
        mac = step("유가·거시 시세 수집", "oil_1", "oil_desk", feeds.collect_macro)
        voi = step("주요 인사 보도 수집", "sns_3", "sns_desk", feeds.collect_voices)
        import evidence
        step("재무제표·종목 보도 수집", stocks[0]["team"][1], f"{stocks[0]['desk']}_desk", lambda: evidence.collect(stocks))
        import industry
        step("산업 보도 흐름 집계", stocks[0]["team"][2], f"{stocks[0]['desk']}_desk", industry.collect)
        import sources
        import newsroom
        step("회사 공식 발표 확인", stocks[0]["team"][2], f"{stocks[0]['desk']}_desk", lambda: len(newsroom.collect(stocks)["ok"]), only=True)
        import statements
        import duty
        step("발언 원문 대조", "sns_0", "sns_desk", lambda: len(statements.check()), only=True)
        import business
        step("사업 자료 원문 대조", stocks[0]["team"][2], f"{stocks[0]['desk']}_desk", lambda: business.collect(stocks), only=True)
        import sectors
        step("산업 연구 원문 대조", "industry_desk_f0", "industry_desk", sectors.collect, only=True)
        step("주말 비상 호출 확인", "admin_0", "server_room", lambda: duty.watch(t0, stocks), only=True)
        step("담당자별 자료 조사", stocks[0]["team"][2], f"{stocks[0]['desk']}_desk", lambda: sources.collect(stocks))
        step("날씨 수집", "admin_1", "server_room", feeds.collect_weather)
        import watchers
        wat = step("오너 관측소 신호 수집", "macro_0" if any(s["id"] == "macro_0" for s in read_json(COMPANY / "roster.json")["staff"]) else "admin_1", "server_room", watchers.collect)
        extra = {"macro": mac, "voices": voi, "watchers": wat}
    published, notes = {}, {}

    def do_forecast():
        for s in stocks:
            if market.load(s["ticker"]) is None:
                notes[s["ticker"]] = {"all": "시세 없음, 산출 불가"}
                continue
            rows, n, _ = quant.forecast_stock(s, t0)
            published[s["ticker"]], notes[s["ticker"]] = rows, n
        return sum(len(v) for v in published.values())

    n_rows = step("기준 예측 산출", "quant_0", "quant_room", do_forecast)
    import business
    import house
    hits = []

    def do_house():  # 종목팀 의견을 파워로 가중해 회사 판단을 낸다. 의견이 없는 날은 0건
        v = house.collect(t0.date())
        n = sum(len(house.issue(s, v, t0)) for s in stocks if market.load(s["ticker"]))
        hits.extend(x["hit"] for x in house.settle(stocks + gone))
        return n

    n_house = step("회사 목표가 집계", "quant_0", "quant_room", do_house, only=True)
    if n_house:
        real.append(events.ev(now_kst().isoformat(timespec="minutes"), "forecast_publish", "quant_0", "quant_room",
                              f"종목팀 의견을 모아 회사 목표가 {n_house}건을 원장에 기록했습니다.", run_t=now_kst().isoformat(timespec="seconds")))
    if n_rows:
        real.append(events.ev(now_kst().isoformat(timespec="minutes"), "forecast_publish", "quant_0", "quant_room",
                              f"기준 예측 {n_rows}건 원장에 기록했습니다.", run_t=now_kst().isoformat(timespec="seconds")))

    scores, bt = {}, {}

    def do_score():
        for s in stocks:
            if market.load(s["ticker"]):
                scores[s["ticker"]] = quant.score_ledger(s)
                bt[s["ticker"]] = quant.backtest(s)
        for s in gone:
            scores[s["ticker"]] = quant.score_ledger(s)
        return sum(len(v) for v in scores.values())

    step("만기 예측 채점·백테스트", "quant_1", "quant_room", do_score)
    report = step("퀀트 일보 작성", "quant_2", "quant_room", lambda: quant_report(t0, stocks, bt))
    desks = {d["id"]: d for d in uni["desks"]}
    made = step("예측 리포트 작성", "quant_2", "quant_room", lambda: reports.write_all([s for s in stocks if market.load(s["ticker"])], desks, bt, t0.date()))
    made = (made or []) + (step("연구 노트 접수", "lab_deputy", "library", lambda: reports.research_notes(t0.date())) or [])
    import sectors
    made += step("산업 리포트 자료 준비", "industry_desk_f0", "industry_desk", lambda: sectors.write_all(stocks, t0.date()), only=True) or []
    drafts = len(made) + bool(report)
    if drafts:
        real.append(events.ev(now_kst().isoformat(timespec="minutes"), "work_done", "admin_2", "library",
                              f"리포트 {drafts}건의 자료를 작성자들에게 넘겼습니다.", run_t=now_kst().isoformat(timespec="seconds"), ref="#/company?tab=sign"))
    import flow
    before = {f["id"] for f in flow.open_flows()}
    step("보고 절차 진행 (검토·수정·협조·결재)", "comp_1", "compliance", flow.advance, only=True)
    out = [i for i in before if i not in {f["id"] for f in flow.open_flows()} and not (DATA / "reports" / "_held" / f"{i}.json").exists()]
    if out:
        real.append(events.ev(now_kst().isoformat(timespec="minutes"), "report_publish", "admin_2", "library",
                              f"결재가 끝난 리포트 {len(out)}건을 라이브러리에 꽂았습니다.", run_t=now_kst().isoformat(timespec="seconds"), ref="#/reports"))
    today = t0.date()
    step("예측 오차 진단 (모델 검증팀)", "valid_1", "valid_desk", lambda: len(diagnose.run(stocks)["groups"]))
    import coach
    step("리포트 글 점검", "quant_2", "quant_room", coach.progress, only=quiet)
    import improve
    import selfcheck
    step("자체 점검 (화면·자료·수집·리포트)", "admin_2", "ops_desk", lambda: selfcheck.run(stocks), only=True)
    if step("자체 개선 점검 (보정 채택·철회)", "valid_0", "valid_desk", lambda: improve.run(hits)):
        real.append(events.ev(now_kst().isoformat(timespec="minutes"), "work_done", "valid_0", "valid_desk", "검증을 통과한 개선을 다음 예측부터 반영합니다.", run_t=now_kst().isoformat(timespec="seconds")))
    import stress
    step("스트레스 시나리오 산출", "stress_1", "stress_desk", lambda: stress.run(stocks))
    step("이벤트 기록·사이트 내보내기", "admin_2", "ops_desk", lambda: export(t0, uni, scores, bt, notes, log, col, real))
    pers = step("개인 리포트 작성", "head_bigtech", "bigtech_head", lambda: reports.write_personal(stocks, today))
    if pers:
        real.append(events.ev(now_kst().isoformat(timespec="minutes"), "report_publish", "admin_2", "library",
                              f"개인 리포트 {len(pers)}건을 라이브러리에 꽂았습니다.", run_t=now_kst().isoformat(timespec="seconds"), ref="#/reports"))
        export_reports()
    # 내보내기 단계의 끝 기록까지 담도록 이벤트와 상태를 한 번 더 쓴다
    events.write_day(today, real)
    society.export(API, read_json(COMPANY / "roster.json"), stocks)
    import records
    rec_ = step("기록 정리 (기록연구팀)", "records_2", "records_desk", records.run)
    if rec_ and not quiet:
        real.append(events.ev(now_kst().isoformat(timespec="minutes"), "work_done", "records_2", "records_desk",
                              f"기록 정리: 임시 자료 {rec_['removed']}건 삭제, 겹친 기록 {rec_['slimmed']}건 정리. {(rec_['bytes_before'] - rec_['bytes_after']) / 1024:.0f}KB 줄였습니다.",
                              run_t=now_kst().isoformat(timespec="seconds")))
        events.write_day(today, real)
        write_json(API / "records.json", rec_)
    write_status(t0, stocks, log, col, notes, extra)
    copy_events()
    if not quiet or any(not l["ok"] for l in log):
        write_json(DATA / "runs" / f"{t0.strftime('%Y%m%d-%H%M%S')}.json", log)
    import intake
    intake.depart(t0)  # 빼기로 한 날이 된 종목을 내보낸다 (어제의 마감이 끝난 뒤)
    return log


def fmt_price(v, cur):
    return f"{'€' if cur == 'EUR' else '$'}{v:,.2f}"


def quant_report(t0, stocks, bt):
    """퀀트 기준 예측 일보. 스크립트가 원장 수치로 쓴다 (AI 없음, 결재는 3단계 가동 전)."""
    day = t0.date()
    rid = f"quant-{day.isoformat()}"
    rows = []
    for s in stocks:
        led = quant.read_ledger(s["ticker"])
        last = {r["hz"]: r for r in led}
        if "12m" in last and "1m" in last:
            rows.append((s, last["12m"], last["1m"]))
    if not rows:
        raise RuntimeError("원장이 비어 있음")
    rows.sort(key=lambda x: -x[1]["p_up"])
    top, bot = rows[0], rows[-1]
    vol = sorted(rows, key=lambda x: -x[2]["sigma"])
    allbt = [r for v in bt.values() for r in v]
    agg = {hz: quant.aggregate([r for r in allbt if r["hz"] == hz]) for hz, _ in quant.BT_HZ}
    hz_name = dict((h[0], h[1]) for h in HORIZONS)
    lose = [hz_name[h] for h, a in agg.items() if a.get("skill") is not None and a["skill"] < 0]
    win = [hz_name[h] for h, a in agg.items() if a.get("skill") is not None and a["skill"] > 0]
    ga = lambda w: w + ("이" if "가" <= w[-1] <= "힣" and (ord(w[-1]) - 0xAC00) % 28 else "가")
    title = f"1년 뒤 지금보다 올라 있을 확률, {ga(top[0]['name'])} {top[1]['p_up']}%로 가장 높고 {ga(bot[0]['name'])} {bot[1]['p_up']}%로 가장 낮다"
    us_open = todays_session("US", t0)
    body = f"""핵심 요약: 오늘 기준 예측에서 12개월 상승 확률이 가장 높은 종목은 {top[0]['name']}({top[0]['ticker']}) {top[1]['p_up']}%, 가장 낮은 종목은 {bot[0]['name']}({bot[0]['ticker']}) {bot[1]['p_up']}%다 [1]. 이 차이는 두 가지에서 나온다. 하나는 그 종목이 과거 12개월 단위로 실제로 오른 빈도이고, 다른 하나는 변동성의 크기다. 종목팀의 의견은 들어가지 않은 값이며, 의견을 얹은 회사 목표가는 종목 노트와 데일리에 싣는다.

## 1. 크게 흔들려 맞히기 어려운 종목은 {vol[0][0]['name']}, {vol[1][0]['name']}, {vol[2][0]['name']} 순이다
{vol[0][0]['name']}의 1개월 목표가는 {fmt_price(vol[0][2]['median'], vol[0][0]['currency'])}이고, 실제 가격이 그 ±10%인 {fmt_price(quant.near(vol[0][2])['20'][0], vol[0][0]['currency'])}~{fmt_price(quant.near(vol[0][2])['20'][1], vol[0][0]['currency'])} 안에서 끝날 확률은 {quant.near(vol[0][2])['20'][2]}%다 [1]. 이에 이 종목들은 같은 크기의 가격 변화가 생겨도 예측 변경으로 이어지는 문턱이 높다. 다만 상장 초기 종목은 이력이 짧아 특례로 흔들림을 1.5배 크게 잡은 값이므로, 변동성 자체가 그만큼 크다고 단정할 수 없다.

## 2. 소급 산출 기준으로 기준선을 이긴 기간은 {', '.join(win) or '없다'}
과거 약 500거래일 동안 매일 그날까지의 자료만으로 기준 예측을 냈다고 가정하고 채점했다 [1]. 기준선(어제 종가 그대로)보다 오차가 컸던 기간은 {', '.join(lose) or '없다'}다. 물론 이것은 애널리스트 조정이 없는 기준 예측의 성적이며, 단기 기간에서 기준선과 거의 같은 값이 나오는 것은 설계상 당연하다. 본 분석의 판단은 기준 예측이 "의견 없는 상태"의 출발점으로 제 역할을 하고 있다는 것이다.

## 3. 오늘 시가·종가
{('미국 정규장은 오늘 휴장이다. 이에 미국 종목의 오늘 시가·종가 예측은 내지 않았다.' if us_open is None else '미국 20종목의 오늘 시가·종가 예측을 원장에 기록했다. 개장 15분 전 이후에 기록된 것은 지각으로 표시하고 채점에서 뺀다.')}

## 주석
- 목표가 ±10%: 목표가보다 10% 싼 값부터 10% 비싼 값까지. 그 안에서 끝날 확률은 그 종목이 평소 얼마나 흔들리는지로 셈한다. 다른 폭도 같다.
- EWMA 변동성: 최근 수익률에 큰 가중을 두는 변동성 추정(감쇠 0.94).
- 스킬 점수: 1 − (AURUM 오차 ÷ 기준선 오차). 0보다 크면 기준선보다 낫다.

## 출처
[1] Yahoo Finance, 종목별 일봉(종가·시가·수정종가), https://finance.yahoo.com/quote/NVDA/history 외 22종목. 수집 시각 {t0:%Y-%m-%d} {kst(t0)} KST.
"""
    return reports.publish(rid, "quant", "퀀트 일보", title, "quant_2", body, [{"n": 1, "name": "Yahoo Finance", "what": "종목별 일봉", "url": "https://finance.yahoo.com/quote/NVDA/history"}],
                           [top[0]["ticker"], bot[0]["ticker"], vol[0][0]["ticker"]],
                           [{"ticker": x[0]["ticker"], "hz": "12m", "median": x[1]["median"], "p_up": x[1]["p_up"]} for x in (top, bot)], "qh", reviewer="quant_0",
                           facts=[["소급 산출을 실제 성적으로 오해하지 않게 적었습니까?", "소급 산출은 같은 산식으로 과거를 다시 계산한 값이며, 실제 원장의 성적은 만기가 온 예측만으로 따로 센다.", "만기가 온 예측만으로"]])


def export(t0, uni, scores, bt, notes, log, col, real):
    import business
    import house
    stocks = uni["stocks"]
    roster = read_json(COMPANY / "roster.json")
    by = {s["id"]: s for s in roster["staff"]}
    desks = {d["id"]: d for d in uni["desks"]}
    hz_name = dict((h[0], h[1]) for h in HORIZONS)
    quotes, cards = [], []
    for s in stocks:
        px = market.load(s["ticker"])
        if not px:
            continue
        price, prev = (px["quote"]["price"], px["c"][-1]) if px.get("partial") else (px["c"][-1], px["c"][-2] if len(px["c"]) > 1 else px["c"][-1])
        quotes.append({"ticker": s["ticker"], "name": s["name"], "price": price, "chg": round((price / prev - 1) * 100, 2),
                       "currency": s["currency"], "date": px["d"][-1], "time": px["quote"]["time"]})
        led = quant.read_ledger(s["ticker"])
        latest = house.latest(s["ticker"])
        sc = {x["key"]: x for x in scores.get(s["ticker"], [])}
        today = t0.date()
        hz_out = []
        for hz, label, _, years in HORIZONS:
            f, label = latest.get(hz), {"open": "시가 예측", "close": "종가 예측"}.get(hz, label)  # 이미 나온 값과 헷갈리지 않게
            if f and hz in ("open", "close") and f["target"] < today.isoformat() and f["key"] not in sc:
                f = None  # 지난 장의 예측을 오늘 것처럼 보이지 않는다
            if not f:
                hz_out.append({"hz": hz, "label": label, "status": notes.get(s["ticker"], {}).get(hz, "산출 불가")})
                continue
            st = "채점 완료" if f["key"] in sc else ("지각" if f["stage"] == "지각" else ("미성숙" if years else "진행 중"))
            hz_out.append({"label": label, **{k: f[k] for k in ("hz", "stage", "issued_at", "as_of", "target", "base", "median", "lo",
                                                "hi", "bands", "quant", "p_up", "conf", "reason", "prev_median")}, "band": quant.BAND, "near": quant.near(f), "conf_hit": f.get("conf_hit"),
                           "chg": round((f["median"] / price - 1) * 100, 1), "status": st, "called": any(v.get("call") for v in f.get("views") or []), "call": None if hz in ("open", "close") else f.get("call") or __import__("target").opinion((f["median"] / f["base"] - 1) * 100, quant.trading_days_between(s["market"], dt.date.fromisoformat(f["as_of"]), dt.date.fromisoformat(f["target"])), quant.sigma_of(f)),
                           "actual": sc[f["key"]]["actual"] if f["key"] in sc else None})
        s_obj = quant.Series(px)
        i = len(px["d"]) - 1
        early = i + 1 < quant.EARLY_N
        counter = []
        if "1m" in latest:
            counter.append("종가가 재검토선({}~{})을 벗어나면 한 달의 평소 움직임을 넘은 것으로 보고 목표가를 다시 낸다.".format(*(fmt_price(v, s["currency"]) for v in quant.guard(latest["1m"]))))
        counter.append("실적 발표일이 기간 안에 들어오면 범위를 넓힌다 (실적 일정 제공처 미연동으로 아직 적용하지 못함).")
        btr = bt.get(s["ticker"], [])
        track = {hz: quant.aggregate([r for r in btr if r["hz"] == hz]) for hz, _ in quant.BT_HZ}
        tags = (["상장 초기"] if early else []) + (["휴장"] if notes.get(s["ticker"], {}).get("close") == "휴장" else [])
        import evidence
        own = house.rows(s["ticker"])
        fc = {
            "ticker": s["ticker"], "name": s["name"], "en": s["en"], "exchange": s["exchange"], "currency": s["currency"],
            "desk": s["desk"], "desk_name": desks[s["desk"]]["name"], "senior": s["senior"], "team": s["team"],
            "head": f"head_{s['desk']}", "price": price, "price_date": px["d"][-1], "live": bool(px.get("partial")), "band": quant.BAND, "quote_time": px["quote"]["time"],
            "early": early, "obs": i + 1, "tags": tags, "horizons": hz_out,
            "facts": quant.facts(s_obj, i, early), "counter": counter,
            "house": {hz: {**latest[hz], "baseline": latest[hz]["quant"]} for hz in house.HZ if (latest.get(hz) or {}).get("views")},
            "dossier": evidence.build(s), "business": business.view(s), "thesis": business.point(s),
            "next_event": "미확인 (실적 일정 제공처 미연동)",
            "chart": {"d": px["d"][-260:], "c": px["c"][-260:]},
            "history": [{k: r[k] for k in ("hz", "stage", "issued_at", "as_of", "target", "median", "lo", "hi", "p_up", "reason")}
                        for r in ({**x, **own.get(x["key"], {})} for x in led[-200:])],
            "track": track, "sources": [{"n": 1, "name": "Yahoo Finance 일봉", "url": px["source"]}],
            "disclaimer": DISCLAIMER,
        }
        write_json(API / "forecast" / f"{s['ticker']}.json", fc)
        g = lambda hz: next((h for h in hz_out if h["hz"] == hz), {})
        cards.append({"ticker": s["ticker"], "name": s["name"], "exchange": s["exchange"], "currency": s["currency"],
                      "desk": s["desk"], "senior": s["senior"], "price": price, "chg": quotes[-1]["chg"], "tags": tags,
                      "close": g("close"), "m12": g("12m"), "m1": g("1m")})

    for s in uni.get("removed", []):  # 종목 화면은 남겨 지난 예측을 볼 수 있게 한다
        fc = read_json(API / "forecast" / f"{s['ticker']}.json")
        if fc and not fc.get("removed"):
            write_json(API / "forecast" / f"{s['ticker']}.json", {**fc, "removed": s["removed"]})

    # 성적표
    allbt = [r for v in bt.values() for r in v]
    live = [r for v in scores.values() for r in v]
    by_hz = lambda rows: [{"hz": hz, "label": hz_name[hz], **quant.aggregate([r for r in rows if r["hz"] == hz])}
                          for hz, _ in quant.BT_HZ]
    by_tk = [{"ticker": s["ticker"], "name": s["name"], "desk": s["desk"], "senior": s["senior"],
              **quant.aggregate([r for r in bt.get(s["ticker"], []) if r["hz"] in ("1w", "1m", "3m")])} for s in stocks]
    by_desk = []
    for did, d in desks.items():
        rows = [r for s in stocks if s["desk"] == did for r in bt.get(s["ticker"], []) if r["hz"] in ("1w", "1m", "3m")]
        by_desk.append({"desk": did, "name": d["name"], "head": f"head_{did}", **quant.aggregate(rows)})
    long_hz = [{"hz": hz, "label": hz_name[hz], "status": "미성숙",
                "first_maturity": min((r["target"] for s in stocks for r in quant.read_ledger(s["ticker"]) if r["hz"] == hz),
                                      default=None)} for hz in ("2y", "3y", "5y")]
    va = house.value_add(stocks)
    write_json(API / "track" / "summary.json", {
        "as_of": t0.isoformat(timespec="minutes"),
        "live": {"overall": quant.aggregate(live), "by_hz": by_hz(live),
                 "ledger_rows": sum(len(quant.read_ledger(s["ticker"])) for s in stocks + uni.get("removed", []))},
        "backtest": {"overall": quant.aggregate([r for r in allbt if r["hz"] != "open"]), "by_hz": by_hz(allbt),
                     "by_ticker": by_tk, "by_desk": by_desk, "calibration": quant.calibration([r for r in allbt if r["hz"] in ("1m", "3m")]),
                     "note": "소급 산출: 과거 각 날짜에 그날까지의 자료만으로 기준 예측을 냈다고 보고 채점한 값. 예측 원장과 섞지 않는다."},
        "long": long_hz,
        "value_add": [{"hz": hz_name[hz], "quant": va[hz][0], "final": va[hz][1], "q10": va[hz][3], "f10": va[hz][4], "note": f"만기 {va[hz][2]}건"} if hz in va else {"hz": hz_name[hz], "quant": None, "final": None, "note": "첫 만기 전"}
                      for hz in ("1w", "1m", "3m", "12m")],
        "eyes": {"check": house.check(house.graded()), "n": len(house.graded()), "who": house.skill(house.graded(), "id"), "driver": house.skill(house.graded(), "driver")},
        "lessons": [],
    })

    # 리포트
    reps = export_reports()
    vo, _ = feeds.voices()
    write_json(API / "voices.json", vo or {"people": []})

    head_keys = ("id", "kind", "kind_name", "title", "date", "published_at", "author", "tickers")
    rk = sorted(cards, key=lambda c: -(c["m12"].get("p_up") or 0))
    ok_n = len(col["ok"]) if col else len(quotes)
    state = "green" if quotes and (not col or not col["fail"]) else ("yellow" if quotes else "red")
    write_json(API / "summary.json", {
        "date": t0.date().isoformat(), "weekday": WD[t0.weekday()], "generated_at": t0.isoformat(timespec="minutes"),
        "publish": {"state": state, "label": f"{now_kst().month}.{now_kst().day} {kst(now_kst())} 기준 예측 게시" if state != "red" else "오늘 게시 실패",
                    "detail": f"시세 {ok_n}/{len(stocks)}종목"},
        "daily": None, "daily_note": "",
        "headline": next(({k: r[k] for k in head_keys} for r in reps if r["kind"] == "daily"), None) or ({k: reps[0][k] for k in head_keys} if reps else None),
        "top": [{"ticker": c["ticker"], "name": c["name"], "p_up": c["m12"].get("p_up"), "chg": c["m12"].get("chg")} for c in rk[:3]],
        "bottom": [{"ticker": c["ticker"], "name": c["name"], "p_up": c["m12"].get("p_up"), "chg": c["m12"].get("chg")} for c in rk[-3:][::-1]],
        "notes": [{k: r[k] for k in head_keys} for r in reps if r["kind"] in ("notes", "trends", "industry")][:6], "cards": cards,
    })
    write_json(API / "quotes.json", {"as_of": max(q["time"] for q in quotes) if quotes else None, "delayed": True, "quotes": quotes})
    write_json(API / "universe.json", uni)
    import inquiry
    inquiry.export()
    import plan
    plan.export(t0)
    import industry
    industry.export(read_json(COMPANY / "universe.json")["stocks"])
    import rulebook
    rulebook.export(t0)  # 사규(시행한 개정 포함)와 오너 서한
    now_ = t0.isoformat(timespec="minutes")  # 필독 공지: 요 며칠 공지 가운데 맨 위에 걸어 둘 것(pin 은 걸어 두는 마지막 날)
    import datetime as _dt
    pin = lambda n: n.get("pin") or (n.get("cat") == "신년사" and (_dt.date.fromisoformat(n["t"][:10]) + _dt.timedelta(days=9)).isoformat())  # 이미 나간 신년사에는 pin 이 없어 여기서 붙인다
    write_json(API / "society" / "pinned.json", [{**n, "pin": pin(n)} for f in sorted((API / "society").glob("20*.json"))[-14:] for n in (read_json(f) or {}).get("notices", []) if pin(n) and n["t"] <= now_])
    board = []  # 공지 게시판: 모든 날의 공지를 한 목록으로 (새 것부터)
    for f in sorted((API / "society").glob("20*.json")):
        d = read_json(f) or {}
        N = d.get("notices", [])
        if any(re.search(r"오늘 점심: .+,.+,", n["title"]) for n in N):  # 점심 공지가 두 번 나간 날은 실제로 낸 것만
            N = [n for n in N if not n["title"].startswith("[구내식당]")]
        board += [{**n, **({"pin": pin(n)} if pin(n) else {})} for n in N]
        b = d.get("briefing")
        if b:
            board.append({"t": f"{f.stem}T06:40+09:00", "title": b["title"], "cat": "브리핑", "body": "", "brief": True})
        board += [{"t": x["t"], "title": f"[교육] {x['title']}", "cat": "교육", "body": f"{x['kind']} 교육. 대상 {x['target']}, 강사 {x['lecturer']}, {x['n']}명 참석."} for x in d.get("trainings", []) if not any(x["title"] in n["title"] for n in N)]
    import garden
    garden.export(API)
    import reform
    import works
    works.export()
    reform.export(API)
    write_json(API / "notices.json", sorted(board, key=lambda n: n["t"], reverse=True))
    vids = []  # 찾기에서 쓰는 영상 목록: 행사는 모두, 회의·교육·면접은 최근 30일 치
    for k, f in enumerate(sorted((DATA / "events").glob("20*.json"), reverse=True)):
        vids += [{"t": e["t"], "type": e["type"], "title": e.get("title") or "회의", "by": e["actor"], **({"kind": e["kind"]} if e.get("kind") else {})} for e in (read_json(f) or {}).get("demo", [])
                 if e.get("dlg") and (e["type"] == "ceremony" or k < 30 and e["type"] == "meeting" and (e.get("kind") != "면접" or e.get("rec")))]
    write_json(API / "recordings.json", sorted(vids, key=lambda e: e["t"], reverse=True))
    import invite
    invite.export()  # 초대장 목록(해시)과 서한 본문
    w = read_json(DATA / "raw" / "weather.json")
    if w:
        write_json(API / "weather.json", w)
    import inquiry
    import intake
    write_json(API / "requests.json", {"note": "접수는 언제든 되고, 처리는 민원 창구 담당이 근무할 때 한다.", "waiting": intake.WAIT + inquiry.WAIT, "items": [{k: x.get(k) for k in ("q", "kind", "at", "status", "reason", "ticker", "name")} for x in (read_json(DATA / "intake" / "log.json") or [])][::-1][:30]})
    (API / "org").mkdir(parents=True, exist_ok=True)
    ro = read_json(COMPANY / "roster.json")
    import company
    company.real_power(ro["staff"])  # 실질 파워: 직함은 한 요소일 뿐이고, 평판·결재 성과·신망이 날마다 반영된다
    write_json(API / "org" / "roster.json", ro)
    shutil.copy(COMPANY / "floors.json", API / "org" / "floors.json")
    shutil.copy(COMPANY / "floors_m.json", API / "org" / "floors_m.json")
    import orgnews
    write_json(API / "org" / "culture.json", {**(read_json(COMPANY / "culture.json") or {}), "hr_news": orgnews.items(t0.date().isoformat())})  # 인사 소식: 조직·배치 담당이 기록에서 모아 올린다
    events.write_day(t0.date(), real)
    for k in range(1, 6):  # 시연 시나리오가 있는 지난 날짜도 다시 볼 수 있게
        d = t0.date() - dt.timedelta(days=k)
        if not (DATA / "events" / f"{d.isoformat()}.json").exists():
            events.write_day(d, [])
    return len(cards)


def export_reports():
    """리포트 목록. 같은 날 같은 종류·작성자의 리포트가 여럿이면(문체 개편 전후) 가장 늦게 낸 것만 목록에 싣는다. 옛 판도 주소로는 열린다."""
    now = now_kst().isoformat(timespec="minutes")  # 결재가 끝난 시각(published_at)이 지난 최종본만 싣는다. 반려·보류(_held)는 싣지 않는다
    reps = sorted((r for r in (read_json(p) for p in (DATA / "reports").rglob("*.json") if not {"_held", "_flow"} & set(p.parts)) if r["published_at"] <= now),
                  key=lambda r: r["published_at"], reverse=True)
    seen, idx = set(), []
    for r in reps:
        k = (r["kind"], r["kind_name"], r["date"], r["author"])
        if k in seen:
            continue
        seen.add(k)
        idx.append(r)
    write_json(API / "reports" / "index.json", [{k: r[k] for k in ("id", "kind", "kind_name", "title", "date", "published_at", "author", "tickers", "approval", "edition") if k in r}
                                               for r in idx[:600]])
    for r in reps:
        write_json(API / "reports" / f"{r['id']}.json", r)
        share(r)
    import flow
    flow.export()
    d = read_json(DATA / "diagnostics" / "latest.json")
    if d:
        write_json(API / "track" / "diagnostics.json", {**d, "narrative": diagnose.narrative(d)})
    return idx


def copy_events():
    files = sorted((DATA / "events").glob("*.json"))
    (API / "events").mkdir(parents=True, exist_ok=True)
    for p in files:
        day_ = read_json(p)
        voice.level(day_.get("demo", []), [])
        write_json(API / "events" / p.name, day_)
    write_json(API / "events" / "index.json", [p.stem for p in files][-14:])


def write_status(t0, stocks, log, col, notes, extra):
    day = t0.date()
    done = {l["step"]: l for l in log}
    hm = lambda k: dt.datetime.fromisoformat(done[k]["start"]).strftime("%H:%M") if k in done else None
    st = lambda k: ("완료" if done[k]["ok"] else "실패") if k in done else "예정"
    us, pa = todays_session("US", t0), todays_session("PA", t0)
    blocks = [
        {"name": "마감 채점", "plan": "06:10", "start": hm("만기 예측 채점·백테스트"), "status": st("만기 예측 채점·백테스트"), "ai": False},
        {"name": "아침 결재", "plan": "06:20~07:40", "status": "완료", "note": "결재선 가동: 작성 → 데스크 검토 → 컴플라이언스 → 최종 확정", "ai": False},
        {"name": "발행·알림", "plan": "08:30, 12:30, 16:30", "start": hm("이벤트 기록·사이트 내보내기"), "status": st("이벤트 기록·사이트 내보내기"),
         "note": "사이트 게시만. 이메일·텔레그램 미연동", "ai": False},
        (lambda n: {"name": "낮 심층", "plan": "09:30~15:00", "status": "완료" if n else "미가동", "note": f"직원 에이전트 {n}명이 오늘의 판단을 냈다" if n else "오늘은 직원 에이전트가 아직 돌지 않았다", "ai": True})(len((__import__("agents").load(t0.date()) or {}).get("people") or {})),
        {"name": "파리 장전", "plan": pa[0].strftime("%H:%M") + " 개장 15분 전" if pa else "-", "status": "휴장" if not pa else (
            "완료" if any(published_tickers(stocks, "PA", day)) else "예정"), "ai": True},
        {"name": "미국 장전", "plan": us[0].strftime("%H:%M") + " 개장 15분 전" if us else "-", "status": "휴장" if not us else "예정", "ai": True},
        {"name": "장중 갱신", "plan": "약 5분 간격", "start": hm("시세 수집"), "status": st("시세 수집") if "시세 수집" in done else "건너뜀", "ai": False},
    ]
    if t0.weekday() == 5:
        blocks.append({"name": "주간", "plan": "토요일 오전", "start": hm("만기 예측 채점·백테스트"), "status": "진행",
                       "note": "주간 채점 완료. 파워는 날마다, 인사는 금요일마다 갱신한다", "ai": True})
    ylast = col["at"] if col else None
    import sources
    SRC = sources.linked()
    providers = [
        {"name": "시세 · Yahoo Finance 차트", "state": "연동" if col and col["ok"] else ("실패" if col else "이번 실행 건너뜀"),
         "last": ylast, "detail": f"성공 {len(col['ok'])}, 실패 {len(col['fail'])}" if col else None},
        *[{"name": n, "state": "연동" if (x := extra.get(k)) and x["ok"] else ("실패" if extra else "이번 실행 건너뜀"), "last": x["at"] if (x := extra.get(k)) else None,
           "detail": f"성공 {len(x['ok'])}, 실패 {len(x['fail'])}" if (x := extra.get(k)) else None}
          for k, n in (("macro", "유가·금리·환율 · Yahoo Finance"), ("voices", "주요 인사 보도 · Google 뉴스 RSS"))],
        {"name": "재무제표 · Yahoo Finance 재무 시계열", "state": "연동", "last": max((read_json(p)["at"] for p in (DATA / "raw" / "evidence").glob("*.json")), default=None), "detail": f"{len(list((DATA / 'raw' / 'evidence').glob('*.json')))}종목"},
        {"name": "커뮤니티 · Hacker News, Bluesky, StockTwits", "state": "연동" if (c := (extra.get("voices") or {}).get("community")) and (c["ok"] or c["crowd"]) else ("실패" if extra else "이번 실행 건너뜀"), "last": (extra.get("voices") or {}).get("at"),
         "detail": f"인물 {c['ok']}명의 글 {c['posts']}건, 종목 흐름 {c['crowd']}곳" + (f", 실패 {len(c['fail'])}건" if c["fail"] else "") if c else None},
        *[{"name": f"{x['name']} · 오너의 다른 관측소", "state": "연동" if x["ok"] else "실패", "last": x.get("as_of"), "detail": ((x["via"] + "를 거쳐 읽는다 · ") if x.get("via") else "") + x["url"].split("//")[1].rstrip("/")} for x in (read_json(DATA / "raw" / "watchers.json") or {}).get("sites", [])],
        {"name": "X·Threads 원문", "state": "미연동", "detail": "공식 통로에 인증과 비용이 필요해 커뮤니티 수집으로 대신한다"}, *([] if any(a == "EDGAR 공시" for a, _ in SRC) else [{"name": "공시 원문 · SEC EDGAR", "state": "미연동", "detail": "SEC는 연락처를 밝힌 요청만 받는다"}]), *[{"name": f"{a} · {b}", "state": "연동", "last": at, "detail": "담당자가 고른 자료"} for (a, b), at in SRC.items()], {"name": "실적 일정", "state": "미연동"},
        {"name": "알림 · 이메일", "state": "미연동"}, {"name": "알림 · 텔레그램", "state": "미연동"},
    ]
    hist_p = DATA / "status_log.jsonl"
    fails = [l for l in log if not l["ok"]] + ([{"step": f"시세 수집 · {f['ticker']}", "start": col["at"], "detail": f["error"]}
                                                 for f in col["fail"]] if col else [])
    with hist_p.open("a", encoding="utf-8") as f:
        for x in fails:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    recent = [json.loads(x) for x in hist_p.read_text(encoding="utf-8").splitlines() if x.strip()]
    cutoff = (t0 - dt.timedelta(days=7)).isoformat()
    recent = [x for x in recent if x["start"] >= cutoff][-30:]
    n_done = sum(1 for l in log if l["ok"])
    write_json(API / "status.json", {
        "date": day.isoformat(), "generated_at": t0.isoformat(timespec="minutes"), "blocks": blocks, "providers": providers,
        "failures": recent, "runs": log,
        "briefing": [
            f"오늘 완료: 스크립트 단계 {n_done}/{len(log)}건 (시세 수집, 기준 예측 원장 기록, 채점·백테스트, 유가·보도 수집, 예측 리포트, 사이트 게시).",
            "진행 중: 없음. 결재선이 가동 중이며, 종목팀 의견은 회사 판단(위원회 집계)으로 반영됩니다.",
            (lambda k: f"오너 승인 대기: {k}건. 더보기의 오너 서한에 올렸습니다." if k else "오너 승인 대기: 없음. 오너의 결정이 있어야 하는 일은 오너 서한으로 올립니다.")(sum(x["status"] == "대기" for x in read_json(DATA / "owner" / "letters.json") or [])),
            "막힌 것: 이메일·텔레그램 알림, SEC EDGAR 공시 원문, X·Threads 원문, 실적 일정은 미연동입니다." + (f" 실패 {len(fails)}건." if fails else ""),
        ],
    })


def published_tickers(stocks, mk, day):
    for s in stocks:
        if s["market"] == mk:
            yield [r for r in quant.read_ledger(s["ticker"]) if r["hz"] == "close" and r["target"] == day.isoformat()]


if __name__ == "__main__":
    log = main(offline="--offline" in sys.argv)
    for l in log:
        print(("OK  " if l["ok"] else "FAIL"), l["step"], l["detail"] or "")
