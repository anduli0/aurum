"""공통: 경로, 시각, JSON 입출력, 고정 난수, 거래소 캘린더."""
import datetime as dt
import hashlib
import json
import random
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
COMPANY = ROOT / "company"
DATA = ROOT / "data"
API = ROOT / "site" / "api"

KST = ZoneInfo("Asia/Seoul")
NY = ZoneInfo("America/New_York")
PARIS = ZoneInfo("Europe/Paris")

DISCLAIMER = "AURUM의 예측은 AI가 만든 확률적 추정이며 투자 권유가 아닙니다. 투자 판단과 책임은 이용자에게 있습니다."

HORIZONS = [  # (id, 표기, 거래일 수 또는 None, 연 단위)
    ("open", "오늘 시가", 0, None),
    ("close", "오늘 종가", 1, None),
    ("1w", "1주", 5, None),
    ("1m", "1개월", 21, None),
    ("3m", "3개월", 63, None),
    ("6m", "6개월", 126, None),
    ("12m", "12개월", 252, None),
    ("2y", "2년", None, 2),
    ("3y", "3년", None, 3),
    ("5y", "5년", None, 5),
]


def now_kst():
    return dt.datetime.now(KST)


def read_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(path, obj):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def rng(*key):
    """키가 같으면 언제나 같은 난수열 (모든 방문자가 같은 장면을 본다)."""
    seed = int(hashlib.sha256("|".join(map(str, key)).encode()).hexdigest()[:12], 16)
    return random.Random(seed)


# ---------- 거래소 캘린더 ----------
# shortcut: 휴장일 표는 2026~2027만 수록, 그 뒤는 주말만 제외한다. 2028 전에 표를 늘린다.
HOLIDAYS = {
    "US": {
        "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19",
        "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25",
        "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18",
        "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24",
    },
    "PA": {
        "2026-01-01", "2026-04-03", "2026-04-06", "2026-05-01", "2026-12-25",
        "2027-01-01", "2027-03-26", "2027-03-29",
    },
}
SESSION = {"US": (NY, dt.time(9, 30), dt.time(16, 0)), "PA": (PARIS, dt.time(9, 0), dt.time(17, 30))}


def is_trading_day(market, d):
    return d.weekday() < 5 and d.isoformat() not in HOLIDAYS[market]


def add_trading_days(market, d, n):
    while n > 0:
        d += dt.timedelta(days=1)
        if is_trading_day(market, d):
            n -= 1
    return d


def prev_trading_day_on_or_before(market, d):
    while not is_trading_day(market, d):
        d -= dt.timedelta(days=1)
    return d


def session_kst(market, d):
    """d(현지 날짜)의 정규장 개장·마감을 KST로. 서머타임은 zoneinfo가 처리한다."""
    tz, o, c = SESSION[market]
    return (dt.datetime.combine(d, o, tz).astimezone(KST), dt.datetime.combine(d, c, tz).astimezone(KST))


def todays_session(market, now=None):
    """KST 날짜 기준 '오늘'의 정규장. 미국은 그날 밤 개장하는 장. 휴장이면 None."""
    now = now or now_kst()
    d = now.date()  # KST 날짜와 현지 날짜는 개장 시각 기준으로 같다(뉴욕 밤·파리 오후)
    if not is_trading_day(market, d):
        return None
    return session_kst(market, d)


def target_date(market, as_of, hz):
    _, _, days, years = next(h for h in HORIZONS if h[0] == hz)
    if years:
        try:
            t = as_of.replace(year=as_of.year + years)
        except ValueError:  # 2월 29일
            t = as_of.replace(year=as_of.year + years, day=28)
        return prev_trading_day_on_or_before(market, t)
    return add_trading_days(market, as_of, days)


def trading_days_between(market, a, b):
    n, d = 0, a
    while d < b:
        d += dt.timedelta(days=1)
        if is_trading_day(market, d):
            n += 1
    return n
