"""산식 후보. 예측을 더 정확하게 만들 방법을 여기에 하나씩 더하면, 회사가 매일 지난 시세로 겨루게 한다 (2027-01-02 오너 지시).

범위의 폭(5, 10, 20, 30%)은 바꾸지 않는다. 바꾸는 것은 흔들림(sig)과 가운데 값(mean)을 어림하는 방법뿐이다.
채택은 improve.py 가 정한다: 네 시기에서 모두 지금 산식보다 나빠지지 않고 평균 이득이 있는 것만, 사흘 연속 통과했을 때.
후보를 더할 때: 함수 하나에 (시세 s, 기준일 i, 거래일 수 h, 지금의 sig, mean) → (새 sig, 새 mean). i 보다 뒤의 값은 쓰지 않는다(쓰면 improve.py 가 걸러 낸다).
"""
import math


def _mix(s, i, h, sig, n, w=.5):
    sd = s.window_sd(i, n)
    return math.sqrt((1 - w) * sig * sig + w * sd * sd * h) if sd else sig


def _har(s, i, h, sig):
    """짧은 흔들림부터 긴 흔들림까지의 기하평균을 지금 산식과 반씩"""
    v = [math.sqrt(s.ewma[i])] + [s.window_sd(i, n) for n in (21, 63, 250, 1260)]
    if not all(x and x > 0 for x in v):
        return sig
    return math.sqrt(sig * math.exp(sum(map(math.log, v)) / len(v)) * math.sqrt(h))


def _past(s, i, a, b=0):
    """a거래일 전부터 b거래일 전까지의 로그 수익"""
    return s.sr[max(1, i + 1 - b)] - s.sr[max(1, i + 1 - a)]


CANDS = {  # 이름: (쉬운 설명, 함수)
    "최근 1년 변동성 섞기": ("가격이 흔들리는 크기를 어림할 때 최근 1년의 흔들림을 절반 섞는다", lambda s, i, h, sig, mean: (_mix(s, i, h, sig, 250), mean)),
    "최근 3개월 변동성 섞기": ("흔들리는 크기를 어림할 때 최근 3개월의 흔들림을 절반 섞는다", lambda s, i, h, sig, mean: (_mix(s, i, h, sig, 63), mean)),
    "여러 기간의 흔들림": ("최근 며칠, 한 달, 석 달, 1년, 5년의 흔들림을 고르게 섞어 앞으로의 흔들림을 어림한다(HAR 모형의 생각)", lambda s, i, h, sig, mean: (_har(s, i, h, sig), mean)),
    "급락 뒤 변동성": ("한 달 사이 크게 내린 종목은 앞으로 더 크게 흔들린다고 본다", lambda s, i, h, sig, mean: (sig * (1 + .5 * max(0, -_past(s, i, 21))), mean)),
    "1개월 되돌림": ("지난 한 달에 많이 오른 종목은 조금 내려오고, 내린 종목은 조금 오른다고 본다", lambda s, i, h, sig, mean: (sig, mean - .05 * _past(s, i, 21))),
    "1년 추세": ("지난 1년의 흐름이 조금 더 이어진다고 본다", lambda s, i, h, sig, mean: (sig, mean + .05 * h / 252 * _past(s, i, 252, 21))),
    "종목의 긴 평균": ("그 종목이 5년 동안 오른 속도를 5분의 1 섞는다", lambda s, i, h, sig, mean: (sig, .8 * mean + .2 * h * max(-.3, min(.5, _past(s, i, 1260) / min(i, 1260) * 252)) / 252)),
    "기대수익 10%": ("주식의 장기 기대수익을 연 6%가 아니라 10%로 본다", lambda s, i, h, sig, mean: (sig, .10 / 252 * h)),
}
