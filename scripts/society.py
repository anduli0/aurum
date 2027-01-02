"""사내 사회 시뮬레이션. 직원(규칙 기반 에이전트)이 성격, 관계, 그날의 실제 시장 자료에 따라 스스로 움직인다.

정해진 대본을 틀어 주는 것이 아니라, 하루가 끝날 때마다 상태(기분, 스트레스, 평판, 시장 관점, 친밀도, 경쟁심)가 바뀌고
다음 날의 선택(누구와 커피를 마시고 점심을 먹는지, 결재가 통과되는지, 회의에서 누가 버티는지)이 그 상태에서 나온다.

- 시장 수치(등락률, 예측 확률)는 실제 수집 자료다. 사람 사이의 일(대화, 결재, 회의, 게시글)은 시뮬레이션이며 화면에 그렇게 표시한다.
- 성격과 관계는 회사 판단의 비계량 요소로 들어간다(house.factors, my-company.md §9 한계선). 퀀트 기준 예측에는 들어가지 않는다.
- 성별로 판단 성향을 정하지 않는다. 관점의 차이는 개인의 성향 값에서만 나온다.
- 같은 날을 다시 돌리면 전날 상태에서 다시 계산하므로 두 번 쌓이지 않는다.
"""
import datetime as dt
import math
import re

import events as evmod
import feeds
import market
import quant
import habits
import threads
import work
import voice
import chatter as talk
import coach
import hr
import attend
import orgnews
import garden
import learn
import party
import remarks
import rulebook
import tf
import people
import council
import duty as watch_
import works
import reform
import target as goal
from chatter import josa
from common import COMPANY, DATA, read_json, rng, write_json

ROOT = DATA / "society"
START = dt.date(2026, 12, 14)  # 이벤트 기록이 시작된 날. 상태는 이날부터 쌓는다

# 성격 낱말 → 다섯 가지 성향(E 외향, A 친화, C 성실, N 예민, O 개방)과 경쟁심(K)
TRAIT = {
    "사교적": "E+", "수다쟁이": "E+", "유머러스": "E+", "카리스마": "E+", "열정적": "E+", "과묵함": "E-", "수줍음": "E-",
    "다정함": "A+", "겸손함": "A+", "의리파": "A+", "츤데레": "A+", "직설적": "A-", "고집 셈": "A-", "냉철함": "A-",
    "꼼꼼함": "C+", "완벽주의": "C+", "모범생": "C+", "신중함": "C+", "끈질김": "C+", "분석적": "C+", "자유분방": "C-",
    "느긋함": "C-", "허당미": "C-", "예민함": "N+", "섬세함": "N+", "차분함": "N-", "쿨함": "N-", "뚝심": "N-",
    "호기심 많음": "O+", "엉뚱함": "O+", "대담함": "O+", "원칙주의": "O-", "경쟁적": "K+", "승부욕 강함": "K+",
    "낙천적": "N-", "눈치 빠름": "A+",
}
STRICT = {"회장": .2, "부회장": .18, "C-Level": .14, "감사본부장": .2, "연구소장": .12, "부소장": .1, "과장": .1}


def at(day, m):
    return evmod.at(day, "00:00", int(m))


def key(a, b):
    return f"{a}|{b}" if a < b else f"{b}|{a}"


class Society:
    def __init__(self, roster, stocks):
        self.S = {s["id"]: s for s in roster["staff"]}
        self.stocks = stocks
        self.desk_of = {s["ticker"]: s["desk"] for s in stocks}
        self.tr = {i: self.traits(s) for i, s in self.S.items()}

    @staticmethod
    def traits(s):
        t = dict(E=.5, A=.5, C=.5, N=.5, O=.5, K=.4)
        for w in s["personality"]:
            k = TRAIT.get(w)
            if k:
                t[k[0]] = min(1, max(0, t[k[0]] + (.25 if k[1] == "+" else -.25)))
        return t

    # ---------- 상태 ----------
    def fresh(self):
        ag = {}
        for i, s in self.S.items():
            ag[i] = {"mood": .62, "stress": .3, "rep": round(min(90, s["power"] * .7 + 15), 1),
                     "view": round(s["tendency"]["optimism"] * .4, 3), "ok": 0, "no": 0, "praise": 0, "scold": 0,
                     "shared": 0, "month": 0.0}
        rel = {}
        for i, s in self.S.items():
            r = s["rel"]
            for j in [r["mentor"], *r["mentees"]]:
                if j:
                    rel.setdefault(key(i, j), {"aff": 52, "riv": 6, "n": 0})
            for j in r["collab"]:
                rel.setdefault(key(i, j), {"aff": 48, "riv": 12, "n": 0})
            if r["rival"]:
                rel[key(i, r["rival"])] = {"aff": 36, "riv": 58, "n": 0}
        return {"through": None, "agents": ag, "rel": rel, "awards": [], "bonus": {}, "board_tail": []}

    def ensure(self, st):
        """명부에 새로 들어온 직원에게 처음 상태를 주고, 자리가 없어진 사람의 것은 지운다."""
        for k in people.PER_PERSON:
            if isinstance(st.get(k), dict):
                st[k] = {i: v for i, v in st[k].items() if i in self.S}
        st["rel"] = {k: v for k, v in st["rel"].items() if all(i in self.S for i in k.split("|"))}
        st["wishes"] = [w for w in st.get("wishes", []) if w["by"] in self.S]
        base = self.fresh()
        for i, a in base["agents"].items():
            st["agents"].setdefault(i, a)
        for k, v in base["rel"].items():
            st["rel"].setdefault(k, v)
        return st

    def rel(self, st, a, b, store=False):
        """두 사람 관계. 처음 보는 짝은 같은 방·부서·직급으로 기본값을 정하고, 실제로 부딪힐 때만 저장한다."""
        k = key(a, b)
        if k not in st["rel"]:
            sa, sb = self.S[a], self.S[b]
            aff = 30 + (8 if sa["room"] == sb["room"] else 0) + (5 if sa["dept"] == sb["dept"] else 0)
            riv = 4 + (12 if sa["rank"] == sb["rank"] and sa["dept"] == sb["dept"] and sa["rank"] not in ("리서치 어시스턴트", "비서") else 0)
            v = {"aff": aff, "riv": riv, "n": 0}
            if not store:
                return v
            st["rel"][k] = v
        return st["rel"][k]

    def bump(self, st, a, b, aff=0.0, riv=0.0, why=None, day=None):
        if a == b or a not in self.S or b not in self.S:
            return
        r = self.rel(st, a, b, store=True)
        r["aff"] = round(min(100, max(0, r["aff"] + aff)), 1)
        r["riv"] = round(min(100, max(0, r["riv"] + riv)), 1)
        r["n"] += 1
        if why:
            r["last"] = [day.isoformat() if day else None, why]


# ---------- 하루 ----------
class Day:
    """하루치 결정과 기록. events.demo_day 가 결재 결과와 칭찬·질책 대상을 여기서 묻는다."""

    def __init__(self, soc, st, day, mk):
        self.soc, self.st, self.day, self.mk = soc, st, day, mk
        self.S, self.A, self.tr = soc.S, st["agents"], soc.tr
        self.r = rng("society", day.isoformat())
        self.E, self.log, self.msgs, self.board, self.meetings = [], [], [], [], []
        self.notices, self.trainings, self.items, self.know = [], [], [], {}
        self.busy = {}
        self.outcome = {}  # id → [통과, 반려]
        self.wd = day.weekday()
        self.work = []
        self.products = []  # 오늘 나온 업무 산출물 (work.py)
        import agents
        self.ai = ((agents.load(day) or {}).get("people")) or {}  # Claude 에이전트가 직원으로서 내린 그날의 결정. 없으면 규칙으로 채운다
        self.ai_used = 0

    def ok(self, a, b, what=""):
        """보고: a가 실제 자료로 낸 산출물을 b가 검사한다 (work.py). 통과 여부는 산출물의 내용이 정한다."""
        import work
        res = work.submit(self, a, b)
        self.note(a, b, res, what)
        return res

    def note(self, a, b, res, what=""):
        A = self.A[a]
        self.outcome.setdefault(a, [0, 0])[0 if res else 1] += 1
        if res:
            A["ok"] += 1
            A["rep"] = min(99, A["rep"] + .4)
            A["mood"] = min(1, A["mood"] + .03)
            A["stress"] = max(0, A["stress"] - .02)
            A["month"] += 1
            self.soc.bump(self.st, a, b, aff=.6)
        else:
            A["no"] += 1
            A["rep"] = max(1, A["rep"] - .6)
            fm, fs = habits.feel(self, a, "reject")
            A["mood"] = max(0, A["mood"] - .08 * (1 + self.tr[a]["N"]) * fm)
            A["stress"] = min(1, A["stress"] + .07 * (1 + self.tr[a]["N"]) * fs)
            self.soc.bump(self.st, a, b, aff=-1.2 * (1.2 - self.tr[a]["A"]), why=f"{what} 반려", day=self.day)

    def pick_praise(self, ids):
        ids = [i for i in ids if i in self.S]
        if not ids:
            return None
        return max(ids, key=lambda i: (self.outcome.get(i, [0, 0])[0] - 2 * self.outcome.get(i, [0, 0])[1], self.A[i]["rep"] + self.r.random()))

    def pick_scold(self, ids):
        ids = [i for i in ids if i in self.S]
        if not ids:
            return None
        return max(ids, key=lambda i: (self.outcome.get(i, [0, 0])[1], self.A[i]["stress"] - self.tr[i]["C"] + self.r.random() * .3))

    def praised(self, a, b):
        self.A[b]["praise"] += 1
        self.A[b]["rep"] = min(99, self.A[b]["rep"] + 1)
        self.A[b]["mood"] = min(1, self.A[b]["mood"] + .1 * habits.feel(self, b, "praise")[0])
        self.A[b]["month"] += 2
        self.soc.bump(self.st, a, b, aff=2.5, why="칭찬", day=self.day)

    def scolded(self, a, b):
        self.A[b]["scold"] += 1
        self.A[b]["mood"] = max(0, self.A[b]["mood"] - .1)
        self.A[b]["stress"] = min(1, self.A[b]["stress"] + .08)
        self.soc.bump(self.st, a, b, aff=-2 * (1.1 - self.tr[b]["A"]), why="질책", day=self.day)

    # ---------- 일정 충돌 ----------
    def mark(self, ids, s, e):
        for i in ids:
            self.busy.setdefault(i, []).append((s, e))

    def free(self, i, s, e):
        if i not in self.S:
            return False
        n = self.S[i].get("nights", [])
        if s < 1200 and {self.wd, self.wd - 1} & set(n):
            return False
        return not any(a < e + 2 and b > s - 2 for a, b in self.busy.get(i, []))

    def add(self, m, typ, actor, target=None, text="", dur=3, **kw):
        e = evmod.ev(at(self.day, m), typ, actor, target, text, demo=True, sim=True, dur=dur, **kw)
        self.E.append(e)
        self.mark([actor] + kw.get("with_", []) + ([target] if target in self.S else []), m, m + dur)
        return e

    def say(self, m, cat, text, who=(), ref=None, **kw):
        self.log.append({"t": at(self.day, m), "cat": cat, "text": text, "who": [w for w in who if w], "ref": ref, **kw})

    def memo(self, m, a, b, title, body, cc=(), att=(), fw=None):
        """쪽지: 메신저의 대화창보다 조금 격식 있는 글. 제목과 본문이 있다. cc: 참조, att: 첨부 [(이름, 주소)], fw: 전달하는 원래 쪽지"""
        cc = [i for i in dict.fromkeys(cc) if i in self.S and i not in (a, b)]
        x = {"t": at(self.day, m), "ch": "dm:" + key(a, b), "from": a, "to": b, "text": body, "title": title, "kind": "memo", **({"cc": cc} if cc else {}),
             **({"att": [{"name": n, "href": h} for n, h in att]} if att else {}), **({"fw": {k: fw[k] for k in ("from", "to", "t", "title", "text")}} if fw else {})}
        self.msgs.append(x)
        return x

    def dm(self, m, a, b, lines, ch=None, members=None):
        """사내 메신저. lines 는 [(보낸 사람, 말)]. ch 가 있으면 단체방."""
        lines = [(w, habit(self.S.get(w), x)) for w, x in lines]
        pw = lambda i: self.S[i]["power"] if i in self.S else 0
        t = m
        for k, (w, x) in enumerate(lines):
            if k:  # 답장 간격은 파워 차이를 따른다: 윗사람이 말을 걸면 바로, 동료에게는 곧, 아랫사람에게는 하던 일을 마치고
                gap = pw(lines[k - 1][0]) - pw(w)
                t += .3 if gap >= 12 else 1.3 if gap > -12 else 3 + hash_id(w + x) % 5
            self.msgs.append({"t": at(self.day, t), "ch": ch or "dm:" + key(a, b), "from": w, "text": x, "th": at(self.day, m), **({"members": list(members)} if members else {}),
                              **({} if ch else {"to": b if w == a else a})})

    # ---------- 정보 ----------
    def item(self, text, short, sent, owners, tickers=(), real=True):
        it = {"id": len(self.items), "text": text, "short": short, "sent": sent, "tickers": list(tickers), "real": real, "reach": 0}
        self.items.append(it)
        for o in owners:
            self.know.setdefault(o, set()).add(it["id"])
        return it

    def learn(self, i, it, src=None, count=True):
        """i 가 소식을 듣는다. 관점은 말한 사람을 믿는 만큼(친밀도와 평판), 그리고 확신이 약할수록 더 움직인다."""
        if it["id"] in self.know.get(i, set()):
            return False
        self.know.setdefault(i, set()).add(it["id"])
        it["reach"] += 1
        A = self.A[i]
        trust = .5
        if src:
            trust = .45 * self.soc.rel(self.st, i, src)["aff"] / 100 + .45 * self.A[src]["rep"] / 100 + .1
            A["view"] += (self.A[src]["view"] - A["view"]) * trust * .12 * (1 - self.S[i]["tendency"]["conviction"] * .6)
            if count:
                self.A[src]["shared"] += 1
                self.A[src]["month"] += .3
        A["view"] = round(max(-1, min(1, A["view"] + it["sent"] * .05 * trust)), 3)
        return True


def news_items(D):
    """그날 아침 회사에 들어오는 실제 소식: 전날 종가 등락이 큰 종목과 거시 지표."""
    out, day = [], D.day
    for s in D.soc.stocks:
        px = market.load(s["ticker"])
        if not px:
            continue
        idx = [k for k, d in enumerate(px["d"]) if d < day.isoformat()]
        if len(idx) < 2:
            continue
        k = idx[-1]
        chg = (px["c"][k] / px["c"][k - 1] - 1) * 100
        D.mk.setdefault("chg", {})[s["ticker"]] = chg
        if D.st.setdefault("seen", {}).get(s["ticker"]) == px["d"][k]:
            continue  # 같은 종가를 이틀 연속 새 소식으로 다루지 않는다 (아직 새 종가가 들어오지 않은 날)
        D.st["seen"][s["ticker"]] = px["d"][k]
        if abs(chg) >= 2.0:
            team = [m for x in s["team"] for m in (x, x + "_ra")] + [f"head_{s['desk']}"]
            out.append(D.item(f"{josa(s['name'], '이', '가')} 직전 거래일 {chg:+.1f}% 움직였다 ({px['d'][k]} 종가 기준).",
                              f"{s['name']} {chg:+.1f}%", max(-1, min(1, chg / 5)), team, [s["ticker"]]))
    for k_, nm, owners in (("WTI", "WTI 유가", ["oil_0", "oil_1", "oil_2"]), ("US10Y", "미 10년물 금리", ["macro_1", "head_macro"]),
                           ("SPX", "S&P 500", ["macro_4", "head_macro"]), ("DXY", "달러 지수", ["macro_10"])):
        m = feeds.macro(k_)
        if not m:
            continue
        idx = [k for k, d in enumerate(m["d"]) if d < day.isoformat()]
        if len(idx) < 2:
            continue
        k = idx[-1]
        if k_ == "US10Y":
            ch = m["c"][k] - m["c"][k - 1]
            if abs(ch) >= .05:
                out.append(D.item(f"{nm}가 {ch * 100:+.0f}bp 움직여 {m['c'][k]:.2f}%가 됐다.", f"10년물 {ch * 100:+.0f}bp", -ch * 6, owners))
        else:
            ch = (m["c"][k] / m["c"][k - 1] - 1) * 100
            D.mk.setdefault("macro", {})[k_] = ch
            if abs(ch) >= (1.0 if k_ != "DXY" else .4):
                sent = ch / 3 if k_ == "SPX" else -ch / 6 if k_ == "DXY" else 0
                out.append(D.item(f"{josa(nm, '이', '가')} {ch:+.1f}% 움직였다.", f"{nm} {ch:+.1f}%", max(-1, min(1, sent)), owners))
    return out


# ---------- 일과 ----------
def morning(D):
    """출근 직후: 주말 회복, 전날 시장이 내 관점과 맞았는지에 따른 기분 변화."""
    chg = D.mk.get("chg", {})
    for i, A in D.A.items():
        s = D.S[i]
        A["mood"] += (.6 - A["mood"]) * (.4 if D.wd == 0 else .22) + D.r.uniform(-.05, .05)
        A["stress"] += (.3 - A["stress"]) * (.4 if D.wd == 0 else .08)
        mv = [chg[t] for t in s["cover"] if t in chg]
        if mv:
            m = sum(mv) / len(mv)
            hit = (m > 0) == (A["view"] > 0)
            A["mood"] += (.03 if hit else -.03) * min(2, abs(m) / 2)
            A["view"] += max(-.08, min(.08, m / 40))  # 시장이 관점을 조금씩 끌고 간다
        A["view"] = round(max(-1, min(1, A["view"] * .985)), 3)
        A["mood"] = round(max(0, min(1, A["mood"])), 3)
        A["stress"] = round(max(0, min(1, A["stress"])), 3)


DESK_ROOM = {"bigtech": "f5_meeting", "growth": "f5_meeting", "consumer": "f4_meeting", "health": "f4_meeting", "semi": "semi_meeting"}


def meetings(D):
    """정기 회의(요일별)와 수시 소집. 회의는 참석자의 관점을 파워 가중 합의 쪽으로 당기고, 버티는 사람은 경쟁심이 오른다."""
    wd, S, day = D.wd, D.S, D.day
    if wd >= 5:
        return
    labs = [f"lab_{i}" for i in range(9)]
    heads = [f"head_{d}" for d in DESK_ROOM] + ["head_macro"]
    leads = ["reg_0", "ta_0", "oil_0", "sns_0", "client_head", "scout_0", "brief_0", "records_0"]
    srs = [s["senior"] for s in D.soc.stocks]
    first_mon = wd == 0 and day.day <= 7
    plan = []
    import plan as plans
    plan += [(t, "정기", w, r_, m_, d_, a_) for t, m_, d_, w, r_, a_ in plans.regular(day)]
    if wd == 2:
        pick = D.r.sample(srs, 9) + D.r.sample([f"macro_{i}" for i in range(1, 13)], 3)
        plan.append(("실무자 회의", "정기", "head_semi" if D.r.random() < .5 else "head_bigtech", "board_room", 13 * 60 + 30, 35, pick))
        topic_labs = D.r.sample([f"lab_{i}_s" for i in range(9)], 4) + ["lab_intl_0"]
        plan.append(("연구소 공동 실무자회의", "정기", "lab_deputy", "lab_meeting", 15 * 60 + 30, 35, topic_labs + D.r.sample(srs, 5)))
    # 수시 소집: 담당 종목이 크게 움직인 데스크, 반려가 몰린 데스크, 연구소와 본부의 관점 차이
    chg = D.mk.get("chg", {})
    for did, room in DESK_ROOM.items():
        big = [(t, c) for t, c in chg.items() if D.soc.desk_of.get(t) == did and abs(c) >= 4]
        if big:
            t, c = max(big, key=lambda x: abs(x[1]))
            s = next(x for x in D.soc.stocks if x["ticker"] == t)
            plan.append((f"{s['name']} 긴급 점검 회의 ({c:+.1f}%)", "수시", f"head_{did}", room, 8 * 60 + 2, 12, list(s["team"]) + [s["team"][1] + "_ra"]))
    hq = sum(D.A[i]["view"] for i in ["cio", "ce", "qh"] + heads) / (3 + len(heads))
    lb = sum(D.A[i]["view"] for i in ["lab_head", "lab_deputy"] + labs) / 11
    if abs(hq - lb) > .3 and wd in (1, 2, 4):
        plan.append(("연구소·본부 관점 조율 회의 (수시)", "수시", "lab_head", "board_room", 15 * 60, 30, ["cio", "ce", "lab_deputy", "lab_2", "lab_8", "head_macro"]))
        D.mk["dissent"] = (hq, lb)

    for title, kind, chair, room, m0, dur, att0 in plan:
        for m in (m0, m0 + 30, m0 + 60, m0 + 90) + ((m0 - 30,) if m0 >= 540 else ()):  # 주재자가 바쁘면 시간을 옮겨 다시 잡는다
            att = [a for a in dict.fromkeys(att0) if a in S and a != chair and D.free(a, m, m + dur)]
            if D.free(chair, m, m + dur) and len(att) >= max(2, len(att0) // 2) and not room_busy(D, room, m, dur):
                if m != m0:
                    D.say(m, "일정", f"{title} 일정이 {m0 // 60:02d}:{m0 % 60:02d}에서 {m // 60:02d}:{m % 60:02d}로 조정됐다 (주재자·참석자 일정 충돌).", [chair])
                run(D, title, kind, chair, room, m, dur, att)
                break
        else:
            D.say(m0, "일정", f"{josa(title, '은', '는')} 참석자 일정이 맞지 않아 이번에는 열리지 않았다.", [chair])


def room_busy(D, room, m, dur):
    return any(e["target"] == room and e["type"] == "meeting" and evmod_min(e) < m + dur and evmod_min(e) + e.get("dur", 3) > m for e in D.E + D.work)


def run(D, title, kind, chair, room, m, dur, att):
    if D.S[chair]["strength"] == "회의를 20분 안에 끝낸다":
        dur = min(dur, 20)
    S, A, people = D.S, D.A, [chair] + att
    # 발언 순서는 파워 순서(포상 가산 포함)
    order = sorted(people, key=lambda i: -(S[i]["power"] + D.st["bonus"].get(i, 0)))
    w = {i: (S[i]["power"] + D.st["bonus"].get(i, 0)) * (1.5 if i == chair else 1) for i in people}
    cons = sum(A[i]["view"] * w[i] for i in people) / sum(w.values())
    hold, moved = [], []
    for i in att:
        c = S[i]["tendency"]["conviction"]
        gap = A[i]["view"] - cons
        dec = D.ai.get(i, {}).get("meeting_stance")
        if (dec == "hold") if dec else (abs(gap) > .25 and c > .6 and D.tr[i]["A"] < .6):  # 버틸지는 본인이 판단한다
            hold.append(i)
            D.soc.bump(D.st, i, chair, riv=2.5, why=f"{title}에서 맞섬", day=D.day)
        else:
            A[i]["view"] = round(A[i]["view"] - gap * (.25 + .2 * (1 - c)), 3)
            moved.append(i)
        for j in att:
            if i < j:
                D.soc.bump(D.st, i, j, aff=.4)
    # 회의에서 아는 소식이 서로 퍼진다
    shared = []
    for i in people:
        for iid in list(D.know.get(i, set()))[:2]:
            it = D.items[iid]
            n = sum(D.learn(j, it, i, count=False) for j in people if j != i)
            if n:
                A[i]["shared"] += 1
                if it not in shared:
                    shared.append(it)
    tone = "낙관" if cons > .15 else "신중" if cons < -.15 else "중립"
    lines = talk.meeting_lines(D.r, title, S, chair, att, order, hold, shared, tone)
    own = [["A" if i == chair else str(att.index(i)), D.ai[i]["meeting_line"]] for i in order if D.ai.get(i, {}).get("meeting_line")][:5]
    if own:  # 참석자가 직접 고른 발언
        lines = [lines[0]] + own + [lines[-1]]
    D.add(m, "meeting", chair, room, lines[0][1], dur=dur, with_=att, title=title, dlg=lines, kind=kind)
    rec = {"t": at(D.day, m), "title": title, "kind": kind, "chair": chair, "room": room, "with": att, "dur": dur,
           "order": order[:6], "consensus": round(cons, 2), "tone": tone, "held": hold, "shared": [it["short"] for it in shared[:4]],
           "minutes": talk.minutes(title, S, chair, order, hold, shared, tone)}
    D.meetings.append(rec)
    D.say(m, "회의", f"{title}: {S[chair]['title']} 주재, {len(att)}명 참석. {talk.TONE[tone]}" +
          (f" {josa(', '.join(S[h]['title'] for h in hold[:2]), '은', '는')} 끝까지 다른 의견을 지켰다." if hold else ""),
          [chair] + att[:3], kind=kind)


def socials(D):
    """커피챗(오전·오후), 점심, 저녁. 누구와 갈지는 각자 친밀도, 외향성, 인맥을 넓히려는 욕구로 고른다."""
    ctx = {"day": D.day, "wx": D.mk.get("wx"), "menu": getattr(D, "menu", None), "off": {i for i, x in attend.load(D.day - dt.timedelta(days=1)).items() if x["kind"] == "연차"}}
    if D.wd == 6:
        return
    S, A, r = D.S, D.A, D.r
    hq = [i for i, s in S.items() if not s.get("branch") and "seat" in s]
    floor_of = {}
    fl = read_json(COMPANY / "floors.json")
    room_floor = {rm["id"]: f["id"] for f in fl["floors"] for rm in f["rooms"]}
    shut = works.closed(D.day)  # 공사하는 방에는 들어가지 못한다. 그날은 다른 탕비실이나 1층 카페로 간다
    tea = {f["id"]: [rm["id"] for rm in f["rooms"] if rm["type"] == "pantry" and rm["id"] not in shut] for f in fl["floors"]}
    pantry = {f: L[0] if L else None for f, L in tea.items()}
    near = lambda f, g: tea[f][sum(map(ord, g[0])) % len(tea[f])]  # 탕비실이 둘인 층은 나눠 간다
    for i in hq:
        floor_of[i] = room_floor.get(S[i]["room"])

    def want(i, j):
        rl = D.soc.rel(D.st, i, j)
        t = D.tr[i]
        u = rl["aff"] / 18 + (1.2 if floor_of.get(i) == floor_of.get(j) else 0) + (.8 if S[i]["dept"] == S[j]["dept"] else 0)
        u += t["K"] * (A[j]["rep"] - A[i]["rep"]) / 30  # 경쟁심이 크면 평판 높은 사람과 가까워지려 한다
        u += .9 * len(set(S[i]["hobby"]) & set(S[j]["hobby"]))
        u -= rl["riv"] / 30 * (1 - t["K"]) * (.25 if rl["aff"] >= 58 else 1)  # 겨뤄도 친한 사람은 피하지 않는다
        if S[i]["dept"] != S[j]["dept"]:  # 다른 팀 사정이 궁금하다: 그 부서와 오래 이야기 안 했을수록, 상대가 내가 모르는 소식을 알수록
            last = A[i].get("seen_dept", {}).get(S[j]["dept"])
            stale = min(1.5, (D.day - dt.date.fromisoformat(last)).days / 4) if last else 1.5
            news = len(D.know.get(j, set()) - D.know.get(i, set()))
            u += t["O"] * (0.8 + stale) + min(1.2, news * .4)
        return u + r.gauss(0, .9)

    def group(i, pool, n, s, e, kind="coffee"):
        pref = [j for j in (D.ai.get(i, {}).get("lunch_with" if kind == "lunch" else "coffee_with", [])) if j != i and j in S and D.free(j, s, e) and not S[j].get("branch")]
        if pref:  # 본인이 정한 상대가 있으면 그 사람부터 청한다. 상대도 받아들일지는 상대의 결정·친밀도로
            out = [j for j in pref if i in D.ai.get(j, {}).get("coffee_with", []) + D.ai.get(j, {}).get("lunch_with", []) or r.random() < .45 + D.soc.rel(D.st, i, j)["aff"] / 200][:n]
            if out:
                D.ai_used += 1
                return out
        c = sorted((j for j in pool if j != i and D.free(j, s, e)), key=lambda j: -want(i, j))[: n * 3]
        out = []
        for j in c:
            if len(out) >= n:
                break
            if r.random() < .55 + .3 * D.tr[j]["E"] + (A[i]["rep"] - A[j]["rep"]) / 200:
                out.append(j)
        return out

    ntab = {rm["id"]: len(rm["spots"]["tables"]) for f in fl["floors"] for rm in f["rooms"] if rm.get("spots", {}).get("tables")}
    used = {}

    def table(place, m, dur):
        """비어 있는 식탁 번호. 같은 시간에 두 무리가 한 식탁에 앉지 않게 한다."""
        n = ntab.get(place)
        if not n:
            return None
        busy = {k for k, (a, b) in used.get(place, {}).items() if a < m + dur and b > m}
        free_ = [k for k in range(n) if k not in busy]
        if not free_:
            return -1
        k = free_[0]
        used.setdefault(place, {})[k] = (m, m + dur)
        return k

    def chat(g, m, dur, place, kind):
        """대화 한 판: 소식 하나와 사적인 이야기. 친밀도가 오른다."""
        why = habits.open_to(D, g[0], m)
        skip = [(j, habits.open_to(D, j, m)) for j in g[1:]]
        for j, w in skip:  # 그 사람의 일하는 방식 때문에 이번 청은 넘긴다
            if w and getattr(D, "_declined", 0) < 6:
                D._declined = getattr(D, "_declined", 0) + 1
                D.say(m - 5, "커피챗", f"{josa(S[j]['title'], '은', '는')} {w} {S[g[0]]['title']}의 청을 다음으로 미뤘다.", [j, g[0]])
        g = [g[0]] + [j for j, w in skip if not w]
        if why or len(g) < 2:
            return None
        a = g[0]
        tb = table(place, m, dur)
        if tb == -1:  # 자리가 없으면 이번에는 같이 가지 않는다
            return None
        ks = [it for it in (D.items[x] for x in D.know.get(a, set())) if any(it["id"] not in D.know.get(j, set()) for j in g[1:])]
        it = max(ks, key=lambda x: abs(x["sent"]) + r.random() * .3) if ks else None
        D.threads = getattr(D, "threads", set())
        personal = talk.personal(r, S, A, g, D.threads, m, D.wd, ctx)
        mine = next(((x, c) for x in g for c in D.ai.get(x, {}).get("chats", []) if c["with"] in g and (x, c["with"], c["topic"]) not in D.threads), None)
        if mine:  # 에이전트가 두 사람의 대화를 통째로 쓴 만남
            x, c = mine
            D.threads.add((x, c["with"], c["topic"]))
            lines = [(g.index(x if w == "me" else c["with"]), t) for w, t in c["lines"]]
            personal = {"topic": c["topic"] or "일상", "vent": None}
            D.ai_used += 1
        else:  # 소식이 있으면 소식 이야기로, 없으면 사적인 이야기로. 둘을 억지로 잇지 않는다
            lines = talk.info_lines(r, it) if it and r.random() < .5 else personal["lines"]
            first = {}
            lines = [(w, talk.tone(A, D.tr, g[w], x) if first.setdefault(w, k) == k else x) for k, (w, x) in enumerate(lines)]  # 기분은 첫마디에만 묻어난다
        if kind == "lunch" and place == "canteen" and getattr(D, "menu", None):  # 구내식당: 세 가지 중 하나씩 고르며 이야기한다
            pick = lambda x: D.menu[(hash_id(x + D.day.isoformat()) + (1 if A[x]["stress"] > .55 else 0)) % 3]
            ch = [(k, pick(x)) for k, x in enumerate(g[:3])]
            ml = talk.vary(r, talk.threads.order(ch[0][1], ch[1][1], josa)) if len(ch) > 1 else []
            k0, x0 = lines[0]
            lines = ml + [(k0, (r.choice(talk.threads.SEGUE) + x0)[:48])] + lines[1:]
        lines = [(k, habit(S.get(g[k]) if isinstance(k, int) and k < len(g) else None, x)) for k, x in lines]
        for j in g[1:]:
            if it:
                D.learn(j, it, a)
        for x in g:
            for y in g:
                if S[x]["dept"] != S[y]["dept"]:
                    A[x].setdefault("seen_dept", {})[S[y]["dept"]] = D.day.isoformat()
                if x < y:
                    D.soc.bump(D.st, x, y, aff={"coffee": 1.6, "lunch": 2.6, "dinner": 4.2, "tea": 2.2}[kind] * (0.6 + D.tr[x]["A"] * .4 + D.tr[y]["A"] * .4)
                               + (1.2 if set(S[x]["hobby"]) & set(S[y]["hobby"]) else 0),
                               why={"coffee": "커피챗", "lunch": "점심", "dinner": "저녁 식사", "tea": "공동 티타임"}[kind], day=D.day)
            if personal.get("vent") == x:
                A[x]["stress"] = max(0, A[x]["stress"] - .06)
            A[x]["mood"] = min(1, A[x]["mood"] + .01)
        ev = D.add(m, kind if kind != "tea" else "coffee", a, place, lines[0][1] if lines else "", dur=dur, with_=g[1:],
                   dlg=[[str(w), x] for w, x in lines], info=it["short"] if it else None, topic=personal["topic"], **({"table": tb} if tb is not None else {}))
        what = {"coffee": "커피챗", "lunch": "점심", "dinner": "저녁", "tea": "티타임"}[kind]
        cross = len({S[x]["dept"] for x in g}) > 1
        D.say(m, what, f"{', '.join(S[x]['title'] for x in g)}의 {what}. " + ("서로 다른 팀의 사정을 묻고 들었다. " if cross else "") + (f"'{it['short']}' 소식이 오갔고, " if it else "") + f"{personal['topic']} 이야기로 가까워졌다.", g, info=bool(it), cross=cross)
        return ev

    # 에이전트가 대화까지 써 둔 만남부터 잡는다. 두 사람이 모두 비는 첫 시간에 탕비실이나 1층 카페에서 만난다
    for x in sorted(D.ai):
        for c in D.ai[x].get("chats", []):
            y = c["with"]
            if x not in S or y not in S or S[x].get("branch") or S[y].get("branch") or (x, y, c["topic"]) in getattr(D, "threads", set()):
                continue
            place = near(floor_of[x], (x, y)) if floor_of.get(x) == floor_of.get(y) and tea.get(floor_of.get(x)) else None if floor_of.get(x) == floor_of.get(y) else "lobby_cafe"
            m = next((m for m in (t + r.randint(0, 20) for t in (10 * 60 + 5, 13 * 60 + 30, 14 * 60 + 25, 15 * 60 + 15, 16 * 60 + 10)) if D.free(x, m, m + 12) and D.free(y, m, m + 12)), None)
            if place and m is not None:
                chat([x, y], m, 10, place, "coffee")
    # 커피챗: 층마다 오전·오후 두 번
    by_floor = {}
    for i in hq:
        by_floor.setdefault(floor_of.get(i), []).append(i)
    for f, ids in by_floor.items():
        if len(ids) < 3 or not pantry.get(f) and not any(x in shut for x in (rm["id"] for q in fl["floors"] if q["id"] == f for rm in q["rooms"])):
            continue
        for base in (10 * 60 + 10, 13 * 60 + 35, 15 * 60 + 20):  # 탕비실은 눈치 볼 곳이 아니다. 하루 세 번, 자연스럽게 모인다
            for _ in range(1 + len(ids) // 10):
                ini = [i for i in ids if r.random() < .35 + .45 * D.tr[i]["E"] and D.free(i, base, base + 12)]
                if not ini:
                    continue
                a = r.choice(ini)
                m = base + r.randint(0, 25)
                g = [a] + group(a, ids + ([x for x in hq if r.random() < .05 + .15 * D.tr[a]["O"]]), 1 if r.random() < .6 else 2, m, m + 9)  # 호기심 많은 사람은 다른 층 사람도 부른다
                if len(g) > 1:
                    if garden.goes(D, g, m) and D.free(a, m - 6, m) and D.free("cafe_0", m - 5, m - 2) and chat(g, m, 14, "roof_garden", "coffee"):  # 커피를 사 들고 옥상으로
                        D.add(m - 6, "work_start", a, "lobby_cafe", "옥상에 들고 올라갈 거예요. 뚜껑 덮어 주세요.", dur=4, tag="커피 사는 중")
                        D.add(m - 5, "work_start", "cafe_0", None, "네, 식지 않게 담아 드릴게요.", dur=3)
                        continue
                    away = len({floor_of.get(x) for x in g}) > 1 or r.random() < .2  # 층이 다르면 1F 카페에서 만난다
                    if away and D.free("cafe_0", m - 3, m) and chat(g, m, 10, "lobby_cafe", "coffee"):
                        D.add(m - 3, "work_start", "cafe_0", None, r.choice(["라떼 두 잔 나갑니다.", "아메리카노 준비됐어요.", "오늘 원두 괜찮아요."]), dur=3)
                    else:
                        chat(g, m, 8, near(f, g) if tea.get(f) else "lobby_cafe", "coffee")
    # 점심: 13F 구내식당. 친한 사람끼리 식탁을 잡는다. 메신저로 먼저 약속한다
    if D.wd < 5:
        for base in (11 * 60 + 30, 12 * 60 + 10):
            for _ in range(len(hq) // 14):
                ini = [i for i in hq if D.free(i, base, base + 45)]
                if not ini:
                    break
                a = max(r.sample(ini, min(8, len(ini))), key=lambda i: D.tr[i]["E"] + r.random())
                m = base + r.randint(0, 6)
                g = [a] + group(a, hq, r.choice([1, 2, 2, 3]), m, m + 42, "lunch")
                if len(g) < 2:
                    continue
                if not chat(g, m, 40, "canteen", "lunch"):
                    continue
                D.dm(m - 40, a, g[1], talk.invite(r, "점심", S, a, g[1])) if len(g) == 2 else \
                    D.dm(m - 40, a, None, talk.invite(r, "점심", S, a, g[1], group=g), ch=f"grp:점심-{a}", members=g)
    # 저녁: 친밀도를 더 쌓고 싶거나 위로가 필요한 사람이 청한다 (주 3회 정도)
    if D.wd in (1, 3, 4):
        for _ in range(4):
            ini = [i for i in hq if D.free(i, 18 * 60 + 40, 20 * 60 + 10) and (A[i]["stress"] > .45 or D.tr[i]["E"] > .6)]
            if not ini:
                break
            a = r.choice(ini)
            g = [a] + group(a, hq, r.choice([1, 2, 3]), 18 * 60 + 40, 20 * 60)
            if len(g) < 2:
                continue
            m = 18 * 60 + 40 + r.randint(0, 15)
            if chat(g, m, 70, "dining_room", "dinner"):
                D.dm(m - 150, a, g[1], talk.invite(r, "저녁", S, a, g[1]))
    # 연구소 공동 티타임 (금요일 15:00, 13F 스카이 라운지): 연구소와 본부가 섞이도록 짝을 맞춘다
    if D.wd == 4:
        lab = [i for i in hq if S[i]["dept"] == "연구소" and D.free(i, 900, 940)]
        hqp = [i for i in hq if S[i]["dept"] != "연구소" and S[i]["rank"] not in ("리서치 어시스턴트",) and D.free(i, 900, 940)]
        r.shuffle(lab)
        for k, a in enumerate(lab[:6]):
            b = max(r.sample(hqp, min(10, len(hqp))), key=lambda j: want(a, j)) if hqp else None
            if b:
                hqp.remove(b)
                chat([a, b], 900 + k * 3, 30, "sky_lounge", "tea")
        D.say(900, "티타임", "연구소·본부 공동 티타임이 13F 스카이 라운지에서 열렸다.", ["lab_head", "cio"])


def rest(D):
    """휴게실: 지친 사람이 쉬러 간다. 탕비실 커피타임과 달리 오래 자리를 비우는 일이라 근태를 의식한다.
    성실한 사람일수록 덜 가고, 사수(상사)가 같은 층에서 한가하면 잠깐만 쉬고 돌아온다. 회사가 막지는 않는다."""
    if D.wd >= 5:
        return
    S, A, r = D.S, D.A, D.r
    fl = read_json(COMPANY / "floors.json")
    room_floor = {rm["id"]: f["id"] for f in fl["floors"] for rm in f["rooms"]}
    short = 0
    for i, s in S.items():
        if s.get("branch") or "seat" not in s:
            continue
        a, t = A[i], D.tr[i]
        p = max(0, (a["stress"] - .22) * 1.4 + (.55 - a["mood"]) * .5) * (1 - t["C"] * .6)
        if i in D.ai:
            p = .85 if D.ai[i].get("rest") else .03  # 쉴지는 본인이 정한다 (눈치는 그대로 본다)
        if r.random() > p:
            continue
        m = r.randint(14 * 60 + 20, 16 * 60 + 40)
        boss = s["rel"]["mentor"]
        watch = boss and boss in S and room_floor.get(S[boss]["room"]) == room_floor.get(s["room"]) and D.free(boss, m, m + 15)
        if watch and r.random() < .5 + t["N"] * .3:  # 눈치가 보여 아예 안 간다
            continue
        dur = 6 if watch else r.randint(10, 15)
        if not D.free(i, m, m + dur):
            continue
        if garden.goes(D, [i], m):  # 휴게실 대신 옥상에서 바람을 쐰다
            D.add(m, "rest", i, "roof_garden", "바람 좀 쐬고 올게요.", dur=dur, dlg=[["0", r.choice(["하아… 공기가 다르네.", "멀리 보니까 좀 낫다.", "잠깐만 이러고 있자.", "저 구름은 꼭 고래 같네."])], ["0", "좋아, 다시 해 보자."]])
            a["stress"] = max(0, a["stress"] - .1)
            a["mood"] = min(1, a["mood"] + .05)
            D.say(m, "휴게", f"{josa(s['title'], '이', '가')} 옥상정원에서 {dur}분 바람을 쐬었다.", [i])
            continue
        place = "rest_b1" if room_floor.get(s["room"]) in ("B1", "1F") else "rest_12"
        D.add(m, "rest", i, place, "잠깐 쉬었다 갈게요.", dur=dur, dlg=[["0", r.choice(["10분만 쉬자.", "눈 좀 붙이자.", "잠깐 숨 돌리고."])], ["0", "이제 들어가 봐야지."]])
        a["stress"] = max(0, a["stress"] - (.03 if watch else .08))
        a["mood"] = min(1, a["mood"] + .03)
        if watch:
            short += 1
            D.say(m, "휴게", f"{josa(s['title'], '이', '가')} 휴게실에 갔다가 {S[boss]['title']} 눈치가 보여 {dur}분 만에 자리로 돌아갔다.", [i, boss])
        else:
            D.say(m, "휴게", f"{josa(s['title'], '이', '가')} 휴게실에서 {dur}분 쉬었다.", [i])
    D.mk["nunchi"] = short


def branches(D):
    """해외 지사: 현지 시각 기준 일과. 아침 회의, 지사장 보고, 커피챗. KST로 옮겨 그날 안에 드는 것만 남긴다."""
    S = D.S
    for fid in sorted({s["branch"] for s in S.values() if s.get("branch")}):
        ids = [i for i, s in S.items() if s.get("branch") == fid]
        head = next(i for i in ids if S[i]["rank"] == "지사장")
        staff_ = [i for i in ids if i != head]
        k = fid.lower()
        off = S[head]["tz_off"]
        for back in (0, 1):
            ld = D.day - dt.timedelta(days=back)
            if ld.weekday() >= 5:
                continue
            r = rng("branch", fid, ld.isoformat())
            for lm, fn in ((9 * 60 + 20, "meet"), (10 * 60 + 40, "report"), (15 * 60 + 30, "coffee")):
                m = lm - off * 60 - back * 1440
                if not 0 <= m < 1430:
                    continue
                if fn == "meet":
                    lines = talk.branch_lines(r, S, head, S[head]["title"].split(" ")[0])
                    D.add(m, "meeting", head, f"{k}_meeting", lines[0][1], dur=20, with_=staff_, title=f"{S[head]['title'].split(' ')[0]} 지사 아침 회의", dlg=lines, kind="정기")
                elif fn == "report":
                    a = r.choice(staff_)
                    res = D.ok(a, head, "지사 보고")
                    D.add(m, "report", a, head, "현지 동향 보고드립니다.", dur=5, dlg=(sc := work.scene(D, a, head, m, m + 25) or [talk.short_report(r, res)])[0])
                    D.add(m + 5, "approve" if res else "reject", head, a, "통과" if res else "보완 지시", dur=1)
                    if not res:
                        D.note(a, head, True, "지사 보고 재보고")
                        D.add(m + 25, "report", a, head, "보완해서 다시 올립니다.", dur=3, dlg=sc[-1])
                        D.add(m + 28, "approve", head, a, "보완 확인. 통과.", dur=1)
                else:
                    a, b = r.sample(staff_, 2)
                    pers = talk.personal(r, S, D.A, [a, b], None, lm, ld.weekday())  # 지사는 현지 시각과 요일로
                    D.add(m, "coffee", a, f"{k}_pantry", pers["lines"][0][1], dur=8, with_=[b], dlg=[[str(w), x] for w, x in pers["lines"]], topic=pers["topic"])
                    D.soc.bump(D.st, a, b, aff=1.5, why="커피챗", day=D.day)
        if D.wd < 5:
            D.say(9 * 60 + 20 - off * 60 if 0 <= 9 * 60 + 20 - off * 60 < 1440 else 600, "지사",
                  f"{josa(S[head]['title'], '이', '가')} 현지 아침 회의를 열고 본사 해외협력실에 동향을 올렸다.", [head])


def chains(D):
    """연구소 보고선: 연구원 → 선임연구원 → 연구실장 → 부소장 → 연구소장. 주 1회 순번 연구 노트."""
    if D.wd >= 5:
        return
    i = (D.day.toordinal()) % 9
    r_, s_, h = f"lab_{i}_r", f"lab_{i}_s", f"lab_{i}"
    S = D.S
    t = 9 * 60 + 30
    for a, b in ((r_, s_), (s_, h), (h, "lab_deputy"), ("lab_deputy", "lab_head")):
        if not (D.free(a, t, t + 8) and D.free(b, t, t + 8)):
            t += 15
            continue
        res = D.ok(a, b, "연구 노트")
        D.add(t, "report", a, b, f"{S[h]['title'].replace(' 연구실장', '')} 연구 노트 보고드립니다.", dur=5, dlg=(sc := work.scene(D, a, b, t, t + 27) or [talk.short_report(D.r, res)])[0])
        D.add(t + 5, "approve" if res else "reject", b, a, "통과" if res else "보완 지시", dur=1)
        t += 12 if res else 30
        if not res:
            D.add(t - 20, "work_start", a, None, "지적받은 곳부터 고칩니다.", dur=16, tag="수정 중")
            D.note(a, b, True, "연구 노트 재보고")
            D.add(t - 3, "report", a, b, "수정본 다시 올립니다.", dur=3, dlg=sc[-1])
            D.add(t, "approve", b, a, "보완 확인. 통과.", dur=1)
    D.say(9 * 60 + 30, "보고", f"{S[h]['title'].replace(' 연구실장', '')} 연구실 순번 연구 노트가 연구원 → 선임연구원 → 실장 → 부소장 → 연구소장 순서로 올라갔다.", [r_, s_, h])


TRAININGS = [  # (주제, 대상, 강사 구분)
    ("예측 구간 읽는 법과 채점 기준", "전 직원", "사내"), ("출처 표기와 근거 등급", "애널리스트·어시스턴트", "사내"),
    ("결론부터 쓰는 보고서", "신규 입사자", "사내"), ("거시 지표 수정치 다루기", "거시·미시 애널리스트", "사내"),
    ("반도체 공급망 기초", "분야 밖 직원", "사내"), ("임상시험 단계와 주가", "분야 밖 직원", "사내"),
]
EXTERNAL = ["전 중앙은행 통화정책 담당 이코노미스트", "글로벌 투자은행 출신 리스크 관리 전문가", "대학 행동재무학 교수",
            "반도체 제조사 출신 공정 엔지니어", "의약품 규제 자문 변호사"]


def training_and_notices(D):
    S, r = D.S, D.r
    if D.wd >= 5:
        return
    rej = sorted((i for i, o in D.outcome.items() if o[1] >= 2), key=lambda i: -D.outcome[i][1])
    if D.wd == 2:  # 정기 교육 (수 16:30, 2F 교육실)
        topic, who, _ = TRAININGS[(D.day.toordinal() // 7) % len(TRAININGS)]
        ext = D.day.day > 7 and D.day.day <= 14  # 매달 둘째 주는 외부 강사
        lect = f"외부 강사 ({r.choice(EXTERNAL)})" if ext else S["brief_2"]["title"]
        att = [i for i in r.sample([x for x in S if not S[x].get("branch")], 40) if D.free(i, 990, 1035)][:16]
        D.add(990, "meeting", "brief_2", "edu_room", f"오늘 주제는 '{topic}'입니다.", dur=45, with_=att, title=f"사내 교육: {topic}",
              dlg=[["A", f"오늘 주제는 '{topic}'입니다."], ["A", "끝나고 퀴즈 세 문제 있습니다."], ["0", "자료는 인트라넷에 있나요?"], ["A", "네, 공지에 올렸습니다."]], kind="정기")
        for i in att:
            D.A[i]["stress"] = max(0, D.A[i]["stress"] - .01)
            D.A[i]["rep"] = min(99, D.A[i]["rep"] + .2)
        learn.teach(D, topic, lect if ext else "brief_2", att, at(D.day, 1035))
        D.trainings.append({"t": at(D.day, 990), "title": topic, "kind": "정기", "target": who, "lecturer": lect, "n": len(att), "room": "2F 교육실"})
        D.notices.append({"t": at(D.day, 480), "cat": "교육", "title": f"[정기 교육] {topic}", "body": f"오늘 16:30 2F 교육실. 대상 {who}. 강사 {lect}."})
    if rej and D.r.random() < .7:  # 수시 보수교육: 같은 날 두 번 이상 반려된 사람
        att = [i for i in rej[:6] if D.free(i, 1050, 1080)]
        if att:
            D.add(1050, "meeting", "brief_2", "edu_room", "반려 사유 공통점부터 보겠습니다.", dur=30, with_=att, title="수시 보수교육: 반려 줄이기", kind="수시",
                  dlg=[["A", "반려 사유 공통점부터 보겠습니다."], ["0", "출처 날짜가 제일 많네요."], ["A", "체크리스트 하나로 막을 수 있어요."]])
            learn.teach(D, "수시 보수교육: 반려 줄이기", "brief_2", att, at(D.day, 1080))
            D.trainings.append({"t": at(D.day, 1050), "title": "반려 줄이기 (출처·근거 체크리스트)", "kind": "수시", "target": f"오늘 2회 이상 반려 {len(att)}명", "lecturer": S["brief_2"]["title"], "n": len(att), "room": "2F 교육실"})
            D.say(1050, "교육", f"오늘 반려가 몰린 {len(att)}명을 대상으로 수시 보수교육이 열렸다.", att[:3])


BRIEF_CONCEPTS = [
    ("변동성", "가격이 하루에 얼마나 흔들리는지를 연 단위로 환산한 값이다. 즉 숫자가 클수록 예측 범위가 넓어진다는 뜻이다."),
    ("목표가와 범위", "목표가는 그날의 종가를 가격 하나로 짚은 값이다. 5% 범위는 목표가에서 위로 2.5%, 아래로 2.5% 까지의 가격이고(10%, 20%, 30%도 같다), 실제 가격이 그 안에서 끝날 확률을 함께 적는다."),
    ("베타", "시장이 1% 움직일 때 그 종목이 평균적으로 몇 % 움직였는지를 나타낸다. 같이 움직였다는 뜻일 뿐 원인을 말해 주지는 않는다."),
    ("기준선 대비 스킬", "'가격이 그대로일 것'이라는 가장 단순한 예측보다 얼마나 나았는지를 잰 값이다. 0보다 크면 산식이 밥값을 했다는 뜻이다."),
    ("금리와 성장주", "먼 미래의 이익을 오늘 가치로 바꿀 때 금리로 할인하므로, 금리가 오르면 이익이 먼 성장주의 값이 더 크게 깎이는 경향이 있다."),
    ("달러 지수", "주요 통화 대비 달러의 힘이다. 달러가 강해지면 해외 매출 비중이 큰 미국 기업의 실적이 원화나 유로로 환산될 때 줄어든다."),
]


def briefing(D):
    """정보공유팀 시사 브리핑: 실제 수집 자료로 쓰고, 분야 밖 직원을 위한 개념 설명을 하나 붙인다."""
    if D.mk.get("briefing_frozen"):
        D.mk["briefing"] = D.mk["briefing_frozen"]
        if D.wd < 5 and D.free("brief_1", 8 * 60, 8 * 60 + 10):
            D.add(8 * 60, "report_publish", "brief_1", "brief_desk", "오늘 시사 브리핑 올렸습니다.", dur=4)
            D.notices.append({"t": at(D.day, 480), "cat": "브리핑", "title": D.mk["briefing"]["title"], "body": (D.mk["briefing"]["lines"] or ["브리핑 자료 없음"])[0], "ref": "#/company?tab=brief"})
        return
    chg, mac = D.mk.get("chg", {}), D.mk.get("macro", {})
    nm = {s["ticker"]: s["name"] for s in D.soc.stocks}
    up = sorted(chg.items(), key=lambda x: -x[1])[:3]
    dn = sorted(chg.items(), key=lambda x: x[1])[:3]
    import statements
    vo, _ = feeds.voices()
    topics = [f"{name}: {x['said'].rstrip('.')}. {x['reach'].rstrip('.')}." for _, name, x in sorted(((statements.weight(x), name, x) for name, L in statements.load().items() for x in L), key=lambda x: -x[0])[:3]]
    for p in (vo or {}).get("people", [])[:4] if not topics else ():
        if p.get("topics"):
            topics.append(f"{p['name']} 관련 보도는 {p['n']}건이었고, 가장 많이 다뤄진 주제는 {josa(p['topics'][0]['topic'], '이었다', '였다')}.")
    c, d = BRIEF_CONCEPTS[D.day.toordinal() % len(BRIEF_CONCEPTS)]
    lines = []
    if chg:
        lines.append(f"분석 대상 종목 {len(chg)}개 가운데 직전 거래일에 가장 많이 오른 종목은 " + ", ".join(f"{nm[t]}({v:+.1f}%)" for t, v in up) +
                     "이고, 가장 많이 내린 종목은 " + ", ".join(f"{nm[t]}({v:+.1f}%)" for t, v in dn) + "이다.")
    if mac:
        lines.append("거시 쪽에서는 " + ", ".join(f"{ {'WTI': 'WTI 유가', 'SPX': 'S&P 500', 'DXY': '달러 지수'}.get(k, k)} {v:+.1f}%" for k, v in mac.items()) + " 움직임이 있었다.")
    lines += topics[:3]
    D.mk["briefing"] = {"date": D.day.isoformat(), "by": "brief_1", "title": f"{D.day.month}월 {D.day.day}일 사내 시사 브리핑", "lines": lines,
                        "concept": {"name": c, "text": d}, "real": True,
                        "note": "등락률은 수집 자료(Yahoo Finance)에서 그대로 옮겼다. 주요 인사의 말은 담당자가 공개 원문을 읽고 옮긴 것이고, 어디로 번지는지는 담당자의 판단이다."}
    if D.wd < 5 and D.free("brief_1", 8 * 60, 8 * 60 + 10):
        D.add(8 * 60, "report_publish", "brief_1", "brief_desk", "오늘 시사 브리핑 올렸습니다.", dur=4)
        D.notices.append({"t": at(D.day, 480), "cat": "브리핑", "title": D.mk["briefing"]["title"], "body": lines[0] if lines else "브리핑 자료 없음", "ref": "#/company?tab=brief"})


def board(D):
    """익명 게시판: 기분이 크게 오르내린 사람이 쓴다. 글쓴이는 저장하지 않는다. 공감이 많은 불만은 다음 날 HR이 답한다."""
    S, A, r = D.S, D.A, D.r
    cand = sorted(A, key=lambda i: -abs(A[i]["mood"] - .6) - A[i]["stress"] * .5 - r.random() * .3)[:40]
    n = 0
    old = read_json(ROOT / "days" / f"{D.day.isoformat()}.json") or {}
    D.board += [p for p in old.get("board_due", []) if D.cut is None or p["t"] > f"{D.day.isoformat()}T{old.get('as_of', '00:00')}"]  # 시각을 정해 둔 글은 그 시각에 올린다 (판단이 새로 들어와도 사라지지 않는다)
    have = {p["title"] for p in D.board + old.get("board", [])}
    mine = [(i, D.ai[i]["board"]) for i in sorted(D.ai) if D.ai[i].get("board")]
    for i, b in mine[:12]:  # 에이전트가 쓰기로 한 글. 글쓴이는 남기지 않는다
        if b["title"] in have:
            continue
        m = r.randint(9 * 60, 22 * 60) if D.cut is None or D.cut < 9 * 60 else min(1435, D.cut + r.randint(6, max(60, min(240, 22 * 60 - D.cut))))  # 쓰기로 한 뒤에 올린다
        likes = sum(1 for j in r.sample(list(S), 80) if r.random() < ({"불만": A[j]["stress"] * .7, "칭찬": .25 + A[j]["mood"] * .2}.get(b["cat"], .12)))
        D.board.append({"t": at(D.day, m), "cat": b["cat"], "title": b["title"], "body": b["body"], "likes": likes, "comments": []})
        A[i]["stress"] = max(0, A[i]["stress"] - .05)
        n += 1
    if mine:
        cand = []
    gone = {p["title"] for f in (ROOT / "days").glob("20*.json") if f.stem < D.day.isoformat() for p in (read_json(f) or {}).get("board", [])} if cand else set()  # 대본에서 나온 글은 한 번 쓴 제목을 다시 쓰지 않는다
    for i in cand:
        if n >= 6 or r.random() > .35:
            continue
        o = D.outcome.get(i, [0, 0])
        wts = {"불만": A[i]["stress"] * 1.0 + (1 - A[i]["mood"]) * .5 + o[1] * .2, "고충": A[i]["stress"] * 1.3 + D.tr[i]["N"] * .4 + o[1] * .3, "지원 요청": A[i]["stress"] * .8 + .1, "칭찬": A[i]["mood"] * .7 + o[0] * .05,
               "제안": .3 + D.tr[i]["O"] * .3, "잡담": .25 + D.tr[i]["E"] * .3, "질문": .2}
        cat = r.choices(list(wts), weights=list(wts.values()))[0]
        mates = sorted((j for j in S if j != i and key(i, j) in D.st["rel"]), key=lambda j: -D.st["rel"][key(i, j)]["aff"])
        seen_t = {p["title"] for p in D.board} | gone
        post = next((p for p in (talk.board_post(r, cat, S, i, mates[:3], D.meetings, D.outcome) for _ in range(6)) if p and p["title"] not in seen_t), None)  # 이미 올라온 글은 다시 쓰지 않는다
        if not post:
            continue
        m = r.randint(9 * 60, 22 * 60)
        likes = sum(1 for j in r.sample(list(S), 80) if r.random() < ({"불만": A[j]["stress"] * .7, "고충": .15 + A[j]["stress"] * .6, "지원 요청": A[j]["stress"] * .6, "칭찬": .25 + A[j]["mood"] * .2}.get(cat, .12)))
        cm = []  # 댓글은 글의 내용에 맞춰 내보낼 때 단다 (remarks.board)
        if cat in ("고충", "지원 요청"):  # 털어놓고 공감을 받으면 마음이 가벼워진다. 공감이 많을수록 더
            A[i]["stress"] = max(0, A[i]["stress"] - min(.1, likes / 300))
            A[i]["mood"] = min(1, A[i]["mood"] + .03)
            if likes >= 18:  # 공감이 모이면 그날 HR이 답한다
                cm.append("HR입니다. 글 잘 읽었습니다. 누구인지 묻지 않겠습니다. 이번 주 업무 배정과 보고 횟수를 다시 보고, 고충 담당 쪽지 창구도 열어 두겠습니다.")
                D.say(m + 40, "게시판", f"익명 게시판의 '{post['title']}' 글에 공감 {likes}개가 모여 HR이 댓글로 답했다.", ["hr_4", "comp_2"])
        D.board.append({"t": at(D.day, m), "cat": cat, "title": post["title"], "body": post["body"], "likes": likes, "comments": cm})
        if cat == "칭찬" and post.get("target"):
            A[post["target"]]["rep"] = min(99, A[post["target"]]["rep"] + .8)
            A[post["target"]]["mood"] = min(1, A[post["target"]]["mood"] + .05)
        A[i]["stress"] = max(0, A[i]["stress"] - .05)  # 털어놓으면 조금 가벼워진다
        n += 1
    # HR은 익명 게시판을 날마다 지켜본다: 조직문화 담당이 그날 글을 모두 읽고 CPO에게 보고하며, 고충이 이어지면 업무를 조정한다
    if D.wd < 5 and D.board and "hr_4" in S:
        up = list({p["title"]: p for p in old.get("board", []) + D.board if p["t"][11:16] <= "17:05"}.values())  # 그때까지 올라온 글만 읽을 수 있다
        cnt = {c: sum(p["cat"] == c for p in up) for c in ("고충", "지원 요청", "불만")}
        top = max(up, key=lambda p: p["likes"], default=None)
        D.add(17 * 60 + 5, "work_start", "hr_4", None, "오늘 익명 게시판 글을 하나씩 읽습니다.", dur=15, tag="게시판 점검")
        hard = cnt["고충"] + cnt["지원 요청"]
        act = ""
        if hard >= 2:
            tired = sorted((i for i in A if not S[i].get("branch")), key=lambda i: -A[i]["stress"])[:3]
            for i in tired:
                A[i]["stress"] = round(max(0, A[i]["stress"] - .06), 3)
            act = f" 고충과 지원 요청이 {hard}건이라, 스트레스가 가장 높은 세 사람({', '.join(S[i]['title'] for i in tired)})의 이번 주 배정을 줄이자고 건의드립니다."
            D.say(17 * 60 + 40, "인사", f"[CPO 결정] 업무 조정: 익명 게시판에 고충과 지원 요청이 {hard}건 올라와 {', '.join(S[i]['title'] for i in tired)}의 이번 주 배정을 줄였다.", ["hr_0", "hr_4"] + tired)
        D.memo(17 * 60 + 25, "hr_4", "hr_0", "익명 게시판 일일 점검", f"지금까지 글 {len(up)}건입니다. 고충 {cnt['고충']}건, 지원 요청 {cnt['지원 요청']}건, 불만 {cnt['불만']}건.{f" 공감이 가장 많은 글은 '{top['title']}'({top['likes']}개)입니다." if top else ''}{act}")
        D.memo(17 * 60 + 33, "hr_0", "hr_4", "Re: 익명 게시판 일일 점검", "확인했습니다. 누가 썼는지는 찾지 마세요. 건의한 대로 하고, 같은 주제가 사흘 이어지면 간담회를 엽시다." if act else "확인했습니다. 누가 썼는지는 찾지 말고, 같은 주제가 이어지는지만 계속 봐 주세요.")
    # 어제 공감이 많았던 불만에 HR이 답한다
    for p in D.st.get("board_tail", [])[-6:]:
        if p["cat"] == "불만" and p["likes"] >= 25 and not p.get("answered"):
            p["answered"] = D.day.isoformat()
            D.notices.append({"t": at(D.day, 540), "cat": "HR", "title": f"[HR 답변] 익명 게시판 '{p['title']}' 관련", "body": "의견 감사합니다. 이번 주 조직문화 간담회 안건으로 올리고 결과를 공지하겠습니다."})
            for j in A:
                A[j]["mood"] = min(1, A[j]["mood"] + .01)
            D.say(540, "게시판", f"익명 게시판의 '{p['title']}' 글에 공감 {p['likes']}개가 모여 HR이 공식 답변을 올렸다.", ["hr_0"])
            break


def gossip(D):
    """사내 메신저: 회의 결과, 반려, 칭찬 뒤에 친한 동료끼리 주고받는 말."""
    S, A, r = D.S, D.A, D.r
    for rec in D.meetings[:6]:
        m = int(rec["t"][11:13]) * 60 + int(rec["t"][14:16]) + rec["dur"] + 3
        a = r.choice(rec["with"])
        mates = sorted((j for j in S if j not in rec["with"] and j != rec["chair"] and key(a, j) in D.st["rel"]), key=lambda j: -D.st["rel"][key(a, j)]["aff"])
        if mates and D.st["rel"][key(a, mates[0])]["aff"] > 45:
            D.dm(m, a, mates[0], talk.after_meeting(r, rec, S, a, mates[0]))
            for it in D.items:
                if it["short"] in rec["shared"]:
                    D.learn(mates[0], it, a)
                    break
    for i, (ok_, no) in sorted(D.outcome.items(), key=lambda x: -x[1][1])[:5]:
        if no:
            mates = sorted((j for j in S if j != i and key(i, j) in D.st["rel"]), key=lambda j: -D.st["rel"][key(i, j)]["aff"])
            if mates:
                D.dm(r.randint(15 * 60, 18 * 60), mates[0], i, talk.console(r, S, mates[0], i))
                A[i]["stress"] = max(0, A[i]["stress"] - .03)
                D.soc.bump(D.st, i, mates[0], aff=1.5, why="메신저로 위로", day=D.day)
    for i in sorted(D.ai):  # 에이전트가 보내기로 한 메신저
        dm = D.ai[i].get("dm")
        if dm:
            D.dm(r.randint(9 * 60, 18 * 60), i, dm["to"], [(i if w == "me" else dm["to"], x) for w, x in dm["lines"]] if dm.get("lines") else
                 [(i, dm["text"])] + [(i if k % 2 else dm["to"], x) for k, x in enumerate(threads.answer(r, dm["text"]))])  # 대화방에는 늘 두 사람의 말이 다 있다
        mm = D.ai[i].get("memo")
        if mm and mm["to"] in S:
            D.memo(r.randint(9 * 60, 18 * 60), i, mm["to"], mm["title"], mm["body"])
    # 부서 단체방 공지
    mem = lambda ch: [i for i, s in S.items() if not s.get("branch") and (s["dept"] == "연구소" if "연구소" in ch else s["room"] in ("semi_desk", "semi_head") if "반도체" in ch else s.get("new") and not i.endswith("_ra"))]
    for ch, who, txt, re_ in (("grp:연구소 전체", "lab_sec1", "내일 세미나실 예약 현황 공유드립니다.", [("lab_deputy", "확인했습니다. 오후 두 시는 비워 주세요."), ("lab_3_s", "저희는 그 뒤 시간으로 옮기겠습니다."), ("lab_sec1", "네, 그렇게 바꿔 두겠습니다.")]), ("grp:반도체 데스크", "head_semi", "내일 아침 보고 순서는 어제와 같습니다.", [("nvda_sr", "네, 첫 번째로 준비하겠습니다."), ("amd_sr", "확인했습니다. 저는 두 번째죠?"), ("head_semi", "맞습니다. 한 건에 삼 분입니다.")]),
                         ("grp:신규 입사자 동기방", "brief_3", "인트라넷 교육 일정 올라왔어요. 확인해 주세요!", [(x, y) for x, y in zip([i for i in S if S[i].get("new") and i != "brief_3"], ["확인했어요. 이번엔 몇 층이에요?", "저도 신청했습니다."])])):
        if D.wd < 5:
            D.dm(r.randint(17 * 60, 18 * 60), who, None, [(who, txt)] + [(w, x) for w, x in re_ if w in S], ch=ch, members=mem(ch))


def newyear(D):
    """새해: 1월 1일에는 회장의 신년사와 임원들의 새해 인사가 돌고, 그해 첫 근무일 아침에는 AURUM 홀에서 시무식을 연다.
    신년사의 숫자는 성적표와 명부에서 읽는다. 말은 그 사람의 성격을 따른다."""
    S, A, day = D.S, D.A, D.day
    first = next(d for d in (dt.date(day.year, 1, k) for k in range(2, 9)) if d.weekday() < 5)  # 1월 1일 다음의 첫 평일
    if not ((day.month, day.day) == (1, 1) or day == first):
        return
    o = ((read_json(DATA.parent / "site" / "api" / "track" / "summary.json") or {}).get("backtest") or {}).get("overall") or {}
    n, br, st = sum(1 for s in S.values() if not s.get("branch")), len({s["branch"] for s in S.values() if s.get("branch")}), len(D.soc.stocks)
    fact = f"지난해 우리는 {st}개 종목의 예측을 날마다 냈습니다." + (f" 같은 산식으로 되짚어 채점하면 방향을 맞힌 비율은 {o['hit']}%, {__import__('quant').landed(o)}입니다." if o.get("hit") else "")
    tone = lambda i, cool, warm, plain: cool if D.tr[i]["A"] < .45 else warm if D.tr[i]["E"] > .55 else plain
    W = (["새해에도 근거 없는 문장은 내지 맙시다. 건강들 하십시오.", "덕담은 짧게 하겠습니다. 올해도 각자 숫자에 책임집시다.", "새해라고 기준이 달라지진 않습니다. 다들 몸은 챙기십시오."],
         ["새해 복 많이 받으세요! 올해도 같이 웃으면서 맞혀 봅시다.", "모두 새해 복 많이 받으세요! 첫 주 점심은 제가 사겠습니다.", "올해도 잘 부탁드려요! 좋은 일만 가득하길 바랍니다."],
         ["새해 복 많이 받으십시오. 올해도 잘 부탁드립니다.", "지난해 수고 많으셨습니다. 새해에도 건강하십시오.", "새해 복 많이 받으십시오. 올해는 조금 덜 틀려 봅시다."])
    k = lambda i: sum(map(ord, i)) % 3
    wish = {i: tone(i, W[0][k(i)], W[1][k(i)], W[2][k(i)]) for i in ("vc", "cio", "ce", "qh", "lab_head", "audit_head", "hr_0") if i in S}
    if (day.month, day.day) == (1, 1):
        D.notices.append({"t": at(day, 9 * 60), "cat": "신년사", "by": pen(D, "chairman", 8 * 60 + 20, "신년사"), "pin": (day + dt.timedelta(days=9)).isoformat(), "title": f"[신년사] {day.year}년을 열며", "body": f"회장입니다. {fact} 맞힌 것보다 틀린 것을 지우지 않은 것이 우리의 자산입니다. 올해도 틀리면 틀렸다고 적고, 모르면 모른다고 적겠습니다. {S['chairman']['name']} 드림. 시무식은 {first.month}월 {first.day}일 09:10 11층 AURUM 홀에서 엽니다."})
        D.say(9 * 60, "행사", f"회장이 {day.year}년 신년사를 냈다. 시무식은 {first.month}월 {first.day}일 아침 AURUM 홀에서 연다.", ["chairman"])
        mem = ["chairman"] + list(wish)
        D.dm(9 * 60 + 6, "chairman", None, [("chairman", "새해입니다. 신년사는 공지에 올렸습니다. 올해도 숫자로 말합시다.")] + [(i, w) for i, w in wish.items()], ch="grp:새해-chairman", members=mem)
        for i in A:
            A[i]["mood"] = min(1, A[i]["mood"] + .03)
        return
    m0, hall = 9 * 60 + 10, "event_hall"
    stage = [i for i in ("vc", "cio", "ce", "qh", "lab_head") if i in S and D.free(i, m0, m0 + 20)]
    crowd = [i for i in sorted((i for i in S if not S[i].get("branch") and i not in stage and i != "chairman"), key=lambda i: -S[i]["power"]) if D.free(i, m0, m0 + 20)][:40]
    if not D.free("chairman", m0, m0 + 20):
        return
    lines = [["A", f"{day.year}년 시무식을 시작하겠습니다."], ["A", fact], ["A", "올해도 틀리면 틀렸다고 적고, 모르면 모른다고 적습니다. 그것 하나만 지킵시다."]]
    lines += [[str(k), wish[i]] for k, i in enumerate(stage) if i in wish][:3] + [["A", "새해 복 많이 받으십시오. 이상입니다."], ["*", "새해 복 많이 받으세요!"]]
    D.add(m0, "ceremony", "chairman", hall, lines[0][1], dur=18, with_=stage + crowd, title=f"{day.year}년 시무식", dlg=lines, winners=len(stage))
    D.say(m0, "행사", f"{day.year}년 시무식이 11F AURUM 홀에서 열렸다. 회장과 임원 {len(stage)}명이 단상에 섰고 {len(crowd)}명이 함께했다.", ["chairman"] + stage)
    for i in A:
        A[i]["mood"] = min(1, A[i]["mood"] + .02)


# 명절과 절기 인사를 돌리는 날 (그 전의 마지막 근무일). shortcut: 음력 명절은 표로 적는다. 2028년 것은 그해가 오기 전에 더한다
OCCASIONS = {"2027-02-05": ("설", "설 연휴"), "2027-04-30": ("근로자의 날", "근로자의 날"), "2027-09-14": ("추석", "한가위 연휴"), "2027-12-24": ("성탄절", "성탄절"), "2027-12-31": ("연말", "한 해의 마지막 날")}


def occasions(D):
    """명절과 분기 초에 임원이 글을 돌린다. 챙기는 사람만 챙긴다: 다정하고 사교적인 임원은 긴 인사를, 무뚝뚝한 임원은 한 줄을 쓰거나 아무것도 보내지 않는다.
    분기 첫 근무일에는 회장이 성적표의 숫자로 서한을 낸다 (1월은 신년사가 대신한다)."""
    S, A, day, r = D.S, D.A, D.day, rng("occasion", D.day.isoformat())
    execs = [i for i in ("chairman", "vc", "cio", "ce", "qh", "lab_head", "lab_deputy", "audit_head", "hr_0") if i in S]
    oc = OCCASIONS.get(day.isoformat())
    if oc:
        name, rest = oc
        said = []
        for i in execs:
            warm, kind = D.tr[i]["E"], D.tr[i]["A"]
            if i != "chairman" and warm + kind < 1.08:  # 인사를 잘 챙기지 않는 사람은 보내지 않는다
                continue
            k = sum(map(ord, i + name)) % 3
            line = ([f"{rest} 잘 보내세요! 가족과 맛있는 것 많이 드시고, 일 생각은 두고 가세요.", f"모두 {rest} 즐겁게 보내세요! 돌아오면 제가 커피 한 잔씩 사겠습니다.", f"{rest}이네요. 오랜만에 푹 쉬시고, 좋은 얘기 많이 들고 오세요!"][k] if warm > .58 else
                    [f"{rest}입니다. 한 해 동안 애쓴 만큼 푹 쉬십시오. 자리를 지키는 야간조에게는 따로 고맙다는 말을 전합니다.", f"{rest} 동안은 숫자를 잊고 쉬십시오. 급한 일은 제가 받겠습니다.", f"다들 고생 많았습니다. {rest}에는 가족 곁에 계십시오."][k] if kind > .55 else
                    [f"{rest} 잘 보내십시오.", "쉬고 오십시오. 돌아오면 다시 숫자로 봅시다.", f"{rest}입니다. 건강들 챙기십시오."][k])
            said.append((i, line))
        if said:
            D.dm(16 * 60 + 30, said[0][0], None, said, ch=f"grp:{name}-{said[0][0]}", members=execs)
            lead = max(said, key=lambda x: len(x[1]))
            D.notices.append({"t": at(day, 16 * 60 + 40), "cat": "인사말", "title": f"[{name} 인사] {S[lead[0]]['title']}", "body": lead[1]})
            D.say(16 * 60 + 40, "행사", f"{name}을 앞두고 임원 {len(said)}명이 인사를 돌렸다. {len(execs) - len(said)}명은 따로 글을 남기지 않았다.", [i for i, _ in said])
            for i in A:
                A[i]["mood"] = min(1, A[i]["mood"] + .02)
    q1 = next(d for d in (dt.date(day.year, day.month, k) for k in range(1, 8)) if d.weekday() < 5)
    if day.month in (4, 7, 10) and day == q1:
        o = ((read_json(DATA.parent / "site" / "api" / "track" / "summary.json") or {}).get("backtest") or {}).get("overall") or {}
        if o.get("hit"):
            q = (day.month - 1) // 3
            body = (f"회장입니다. {q}분기를 닫고 적습니다. 같은 산식으로 되짚어 채점한 방향 적중률은 {o['hit']}%, {__import__('quant').landed(o)}입니다. "
                    + ("예고한 확률과 실제가 가까운 것은 우리가 확률을 정직하게 말하고 있다는 뜻입니다. " if abs(o.get("near10", 0) - o.get("say10", 0)) <= 5 else "예고한 확률이 실제와 벌어졌습니다. 흔들림을 어떻게 셈하는지 다시 봐야 합니다. ")
                    + "잘 맞힌 분기보다 틀린 이유를 적어 둔 분기가 오래 남습니다. 이번 분기에도 틀리면 틀렸다고 적읍시다.")
            D.notices.append({"t": at(day, 9 * 60), "cat": "서한", "by": pen(D, "chairman", 8 * 60 + 20, "분기 서한"), "title": f"[회장 서한] {day.year}년 {q}분기를 닫으며", "body": body})
            if D.tr["vc"]["E"] + D.tr["vc"]["A"] > .9:
                D.dm(9 * 60 + 20, "vc", "chairman", [("vc", "서한 읽었습니다. 틀린 이유를 적자는 말, 본부 회의에서 한 번 더 하겠습니다."), ("chairman", "그렇게 하세요. 길게 말할 것 없습니다.")])
            D.say(9 * 60, "행사", f"회장이 {q}분기를 닫는 서한을 냈다.", ["chairman"])


HOT = {"직설적", "고집 셈", "카리스마", "승부욕 강함", "경쟁적", "대담함", "열정적"}
COLD = {"과묵함", "냉철함", "쿨함", "예민함", "수줍음", "조용함", "츤데레"}


def friction(D):
    """의견이 부딪치면 다투기도 한다. 누가 누구와 부딪칠지는 성격과 그날의 일, 쌓인 관계가 정한다. 화해할지도 본인 성격대로이고, 끝내 안 풀리는 사이도 있다."""
    if D.wd >= 5:
        return
    S, A, r = D.S, D.A, rng("friction", D.day.isoformat())
    by = {}
    for p in D.products:
        by.setdefault(p["by"], p)
    room, heat = {}, []
    for i in by:
        if not S[i].get("branch"):
            room.setdefault(S[i]["dept"], []).append(i)
    for ids in room.values():
        for x, a in enumerate(ids):
            for b in ids[x + 1:]:
                rel = D.st["rel"].get(key(a, b), {"aff": 32, "riv": 5})
                gap = abs(A[a]["view"] - A[b]["view"])
                h = (1 - D.tr[a]["A"]) + (1 - D.tr[b]["A"]) + gap + (A[a]["stress"] + A[b]["stress"]) * .8 + rel["riv"] / 60 - rel["aff"] / 60 + r.random() * .6
                heat.append((h, a, b))
    n = 0
    for h, a, b in sorted(heat, reverse=True)[:12]:
        if h < 1.9 or n >= 3:
            break
        last = D.st["rel"].get(key(a, b), {}).get("last") or [None, ""]
        if last[0] and "충돌" in last[1] and (D.day - dt.date.fromisoformat(last[0])).days < 4:  # 방금 다툰 사이는 한동안 말을 섞지 않는다
            continue
        if A[a]["view"] < A[b]["view"]:
            a, b = b, a
        m = next((m for m in (13 * 60 + 45, 14 * 60 + 35, 15 * 60 + 20, 16 * 60 + 20, 17 * 60) if D.free(a, m, m + 6) and D.free(b, m, m + 6)), None)
        if m is None:
            continue
        n += 1
        p, q = by[a], by[b]
        ha, hb = (sum(x in HOT for x in S[i]["personality"]) - sum(x in COLD for x in S[i]["personality"]) for i in (a, b))
        talk_ = [["A", f"{p['subj']} 건, 그렇게 보시면 곤란합니다. {p['claim']}"], ["B", "저는 동의 못 하겠습니다. " + (f"반대 신호도 있습니다. {p['flip']}" if p.get("flip") else "근거가 약합니다.")]]
        if ha > 0 and hb > 0:
            talk_ += [["A", "그 얘기는 지난번에도 하셨잖아요."], ["B", "지난번에도 안 들으셨으니까요."], ["A", "그럼 과장님 앞에서 가립시다."], ["B", "좋습니다. 숫자 들고 오세요."]]
            how, d_aff, d_riv = "언성이 높아졌다", -9, 9
        elif ha > 0:
            talk_ += [["A", "말씀을 하실 거면 끝까지 하세요."], ["B", "...됐습니다. 제 의견은 적어서 올리겠습니다."]]
            how, d_aff, d_riv = "한쪽이 말을 끊고 자리로 돌아갔다", -7, 5
        elif hb > 0:
            talk_ += [["A", "...그렇게까지 말씀하실 일인가요."], ["B", "일 얘기입니다. 기분 상하실 것 없습니다."], ["A", "네, 알겠습니다."]]
            how, d_aff, d_riv = "분위기가 싸늘해졌다", -8, 4
        else:
            talk_ += [["A", "그럼 각자 쓰시죠."], ["B", "네. 그러시죠."]]
            how, d_aff, d_riv = "서로 더 말하지 않았다", -5, 3
        D.add(m, "consult", a, b, f"{p['subj']} 이견", dur=6, dlg=talk_, tag="의견 충돌")
        D.soc.bump(D.st, a, b, aff=d_aff, riv=d_riv, why=f"{p['subj']} 의견 충돌", day=D.day)
        for i in (a, b):
            A[i]["mood"] = max(0, A[i]["mood"] - .08 - D.tr[i]["N"] * .06)
            A[i]["stress"] = min(1, A[i]["stress"] + .06)
        D.say(m + 6, "갈등", f"{josa(S[a]['title'], '과', '와')} {josa(S[b]['title'], '이', '가')} {p['subj']} 건으로 부딪쳤다. {how}.", [a, b])
        # 뒤끝: 먼저 풀지, 묻어 둘지, 다른 사람에게 털어놓을지는 성격이 정한다
        soft = max((a, b), key=lambda i: D.tr[i]["A"])
        hard = b if soft == a else a
        if r.random() < (D.tr[soft]["A"] - .35) * 1.2:
            ok = r.random() < D.tr[hard]["A"] + .1
            D.dm(m + r.randint(50, 110), soft, hard, [(soft, "아까는 제가 말이 셌습니다. 기분 상하셨으면 미안합니다."), (hard, "저도 잘한 건 없습니다. 자료는 내일 같이 보시죠." if ok else "일 얘기였으니 됐습니다. 의견은 그대로입니다.")])
            D.soc.bump(D.st, a, b, aff=5 if ok else 0, why="다툰 뒤의 대화", day=D.day)
        elif D.tr[soft]["E"] > .5:
            pal = max((j for j in S if j not in (a, b) and not S[j].get("branch") and key(soft, j) in D.st["rel"]), key=lambda j: D.st["rel"][key(soft, j)]["aff"], default=None)
            if pal:
                D.dm(m + r.randint(20, 60), soft, pal, [(soft, f"방금 {S[hard]['title']}하고 한바탕 했어요. 아직도 손이 떨리네요."), (pal, "들었어요. 커피 한잔하면서 얘기해요."), (soft, "당분간 그쪽하고는 메일로만 하려고요.")])


def tie(aff, riv):
    """두 사람 사이를 한마디로. 친밀과 경쟁은 따로 움직인다: 친하면서 겨룰 수도, 싫어하면서 겨룰 수도 있다 (오너 지시 2027-01-02)"""
    if riv >= 45:
        return "친하지만 겨루는 사이" if aff >= 58 else "껄끄러운 경쟁자" if aff < 38 else "경쟁 상대"
    return "단짝" if aff >= 78 else "가까운 사이" if aff >= 60 else "서먹한 사이" if aff < 30 else "동료"


def rivalry(D):
    """같은 자리를 두고 경쟁하는 사람끼리: 그날 성과 차이가 클수록 경쟁심이 오른다. 사이가 좋아질지 나빠질지는 두 사람의 됨됨이와 지금 사이에 달렸다."""
    for s in D.soc.stocks:
        a = s["senior"]
        b = D.S[a]["rel"]["rival"]
        if not b:
            continue
        da = D.outcome.get(a, [0, 0])
        db = D.outcome.get(b, [0, 0])
        diff = (da[0] - da[1]) - (db[0] - db[1])
        if diff:
            kind = (D.tr[a]["A"] + D.tr[b]["A"]) / 2 + (D.soc.rel(D.st, a, b)["aff"] - 45) / 60 - (A_hot(D, a) + A_hot(D, b)) * .3 + D.r.uniform(-.25, .25)
            good = kind > .5  # 너그럽고 이미 가까우면 겨루면서 정이 든다. 지친 날에는 서운함이 남는다
            D.soc.bump(D.st, a, b, riv=1 + abs(diff), aff=.9 if good else -.9, why="성과를 겨루고 서로 인정함" if good else "결재 성과 비교", day=D.day)


def A_hot(D, i):
    return D.A[i]["stress"]


def awards(D):
    """월말 마지막 영업일: 금·은·동상. 파워 가산으로 회의 발언 순서와 리포트 게재 순서가 바뀐다."""
    nxt = D.day + dt.timedelta(days=1)
    while nxt.weekday() >= 5:
        nxt += dt.timedelta(days=1)
    if nxt.month == D.day.month or D.wd >= 5:
        return None
    A, S = D.A, D.S
    score = {i: A[i]["month"] + A[i]["rep"] * .05 for i in A if S[i]["rank"] not in ("회장", "부회장")}
    top, depts = [], set()
    for i in sorted(score, key=lambda i: -score[i]):  # 메달은 서로 다른 부서에 하나씩
        if S[i]["dept"] not in depts:
            top.append(i), depts.add(S[i]["dept"])
        if len(top) == 3:
            break
    medals = list(zip(["금상", "은상", "동상"], top, [6, 4, 2]))
    for m, i, b in medals:
        D.st["bonus"][i] = D.st["bonus"].get(i, 0) + b
        A[i]["rep"] = min(99, A[i]["rep"] + b)
        A[i]["mood"] = min(1, A[i]["mood"] + .2)
        rv = S[i]["rel"]["rival"]
        if rv:
            D.soc.bump(D.st, i, rv, riv=4, why=f"{m} 수상", day=D.day)
            A[rv]["mood"] = max(0, A[rv]["mood"] - .05)
    reason = lambda i: ", ".join(f"{k} {v}회" for k, v in (("결재 통과", A[i]["ok"]), ("칭찬", A[i]["praise"]), ("사내 정보 공유", A[i]["shared"])) if v) or "꾸준한 성과"
    rec = {"month": D.day.strftime("%Y-%m"), "date": D.day.isoformat(), "winners": [{"medal": m, "id": i, "bonus": b, "reason": reason(i)} for m, i, b in medals]}
    D.st["awards"].append(rec)
    pick_m, pick_room = next(((m_, rm) for m_ in (960, 1005, 930, 900, 1030) for rm in ("board_room", "exec_meeting") if D.free("chairman", m_, m_ + 25) and not room_busy(D, rm, m_, 25)), (1005, "exec_meeting"))
    att = [i for i in ["vc", "cio", "ce", "qh", "lab_head", "audit_head"] + top if D.free(i, pick_m, pick_m + 25)]
    D.add(pick_m, "meeting", "chairman", pick_room, f"{D.day.month}월 우수 직원을 정하겠습니다.", dur=25, with_=att, title=f"{D.day.month}월 우수 직원 선정 회의", kind="정기",
          dlg=[["A", f"{D.day.month}월 우수 직원을 정하겠습니다. 이달 기록부터 봅시다."]] + [["A", f"{m}은 {S[i]['title']}. {reason(i)}."] for m, i, _ in medals] + [["A", "저녁에 AURUM 홀에서 시상하겠습니다."]])
    # 시상식: 일과를 마치고 11F AURUM 홀에 모인다. 동상부터 부르고, 수상자가 단상에 올라 한마디 한다
    m0, hall = 18 * 60 + 20, "event_hall"
    mates = [j for i in top for j in S if S[j]["room"] == S[i]["room"] and j not in top]
    heads = [i for i in S if S[i]["rank"] in ("부회장", "C-Level", "연구소장", "감사본부장", "과장")]
    crowd = [i for i in dict.fromkeys(heads + mates + sorted((i for i in S if not S[i].get("branch")), key=lambda i: -A[i]["mood"])) if i not in top and i != "chairman" and not S[i].get("branch") and D.free(i, m0, m0 + 22)][:36]
    thanks = lambda i: "팀이 같이 한 일입니다. 감사합니다!" if D.tr[i]["E"] > .6 else "제 이름으로 낸 숫자에 책임지겠습니다. 감사합니다." if D.tr[i]["C"] > .6 else "감사합니다. 다음 달에는 더 정확하게 하겠습니다."
    lines = [["A", f"{D.day.month}월 시상식을 시작하겠습니다. 이달도 수고 많았습니다."]]
    for k, (m, i, _) in reversed(list(enumerate(medals))):
        lines += [["A", f"{m}, {S[i]['title']}. {reason(i)}."], ["*", "축하합니다!"], [str(k), thanks(i)]]
    lines.append(["A", "다음 달에도 숫자로 증명합시다. 이상입니다."])
    if hall in {s["room"] for s in S.values()} or True:
        D.add(m0, "ceremony", "chairman", hall, lines[0][1], dur=20, with_=[i for i in top if D.free(i, m0, m0 + 22)] + crowd, title=f"{D.day.month}월 우수 직원 시상식", dlg=lines, winners=len(top))
        D.say(m0, "포상", f"{D.day.month}월 시상식이 11F AURUM 홀에서 열렸다. " + ", ".join(f"{m} {S[i]['title']}" for m, i, _ in medals) + f". {len(crowd)}명이 함께 축하했다.", top)
    for i in A:
        A[i]["month"] = 0
    D.notices.append({"t": at(D.day, 1000), "cat": "포상", "by": pen(D, "chairman", 985, "우수 직원 공지", routine=True), "title": f"[포상] {D.day.month}월 우수 직원 금·은·동상", "body": " / ".join(f"{m} {S[i]['title']}" for m, i, _ in medals) + ". 수상자에게 파워 가산점이 붙어 다음 달 회의 발언 순서와 리포트 게재 순서에 반영된다."})
    D.say(pick_m, "포상", f"{D.day.month}월 시상식: " + ", ".join(f"{m} {S[i]['title']}" for m, i, _ in medals) + ".", top)
    return rec


def reputation(soc, st, i):
    """평판 한두 문장. 상태에서 바로 만든다."""
    s, A, t = soc.S[i], st["agents"][i], soc.tr[i]
    mine = [(k, v) for k, v in st["rel"].items() if i in k.split("|")]
    close = sorted((v["aff"], k) for k, v in mine if v["aff"] >= 60)
    rivals = sorted(((v["riv"], k) for k, v in mine if v["riv"] >= 50), reverse=True)
    other = lambda k: next(x for x in k.split("|") if x != i)
    lvl = "사내 평판이 매우 높다" if A["rep"] >= 75 else "신뢰가 두텁다" if A["rep"] >= 60 else "평판이 보통이다" if A["rep"] >= 40 else "최근 평판이 흔들리고 있다"
    tot = A["ok"] + A["no"]
    bits = [f"{lvl}(평판 {A['rep']:.0f}점)."]
    if tot >= 3:
        bits.append(f"누적 결재 통과율 {A['ok'] / tot * 100:.0f}%({tot}건).")
    if t["E"] > .6 and len(close) >= 3:
        bits.append(f"발이 넓어 가까운 동료가 {len(close)}명이다.")
    elif len(close) >= 1:
        bits.append(f"{josa(soc.S[other(close[-1][1])]['title'], '과', '와')} 특히 가깝다.")
    if rivals:
        v, who = st["rel"][rivals[0][1]], josa(soc.S[other(rivals[0][1])]["title"], "과", "와")
        bits.append({"친하지만 겨루는 사이": f"{who} 가까우면서도 성과를 두고 겨룬다.", "껄끄러운 경쟁자": f"{who} 사이가 껄끄럽고 사사건건 부딪친다."}.get(tie(v["aff"], v["riv"]), f"{who} 경쟁 관계다."))
    if A["shared"] >= 5:
        bits.append("커피챗에서 소식을 자주 전하는 정보통으로 통한다.")
    if A["stress"] > .55:
        bits.append("요즘 업무 부담이 커 보인다.")
    bonus = st["bonus"].get(i)
    if bonus:
        bits.append(f"포상 가산점 +{bonus}.")
    return " ".join(bits)


# ---------- 실행 ----------

EXECS = ("chairman", "vc", "cio", "ce", "qh", "hr_0", "lab_head")


def hires(D):
    """인력 요청과 채용: 책임자가 HR에 요청하고, CPO가 승인해 뽑는다 (company/hires.json, needs.py)."""
    import needs
    G = {}
    for h in needs.load():
        if h["date"] == D.day.isoformat() and h["by"] in D.S:  # 뽑힌 사람은 다음 근무일에 나오므로 아직 명부에 없다
            G.setdefault(("ta_0", "chart") if h["id"].endswith("_chart") and "ta_0" in D.S else (h["by"], h["room"]), []).append(h)  # 종목팀 차트 담당은 한꺼번에 뽑는다
    busy, brisk = 0, len(G) >= 4  # Miru가 모든 면접에 들어가므로 여러 건이면 차례로 본다. 많은 날은 한 건을 짧게 본다
    for (boss, kind), hs in sorted(G.items(), key=lambda kv: kv[1][0]["at"]):
        m, new, where, why, T = max(hs[0]["at"], busy), [h["id"] for h in hs], "종목팀 차트 분석" if kind == "chart" else re.sub(r"^\w{1,3} (?=\S)", "", hs[0]["where"]) if re.match(r"(\d+F|[AB]\d|F|PH) ", hs[0]["where"]) else hs[0]["where"], hs[0]["why"], D.S[boss]["title"]
        busy = m + (27 if brisk else 50)
        D.memo(m, boss, "hr_0", f"인력 요청: {where}", f"{why} {len(new)}명을 요청드립니다.", cc=["vc", "hr_3"], att=[("조직도와 현재 인원", "#/org")])
        D.dm(m + 3, "hr_0", boss, [("hr_0", "요청 확인했습니다. 오늘 안으로 채용 절차를 마치겠습니다."), (boss, "고맙습니다. 자리가 비어 있는 동안 불편이 없게 서둘러 주세요."), ("hr_0", "네, 배치까지 제가 직접 챙기겠습니다.")])
        rid = f"{D.day.isoformat()}-{kind}"
        m = recruit(D, m + 10, boss, [{**hs[0], "where": where}, *hs[1:]], rid, brisk)  # 채용 담당 Miru가 서류, 면접, 임원 면접을 거쳐 결재를 받는다
        if not brisk:  # 조를 나눠 길어진 면접이 끝난 뒤에 다음 건을 본다 (하루 세 건까지만 잡히므로 근무 시간 안에 끝난다)
            busy = max(busy, m + 26)
        D.say(m + 25, "인사", f"[CPO 결정] 채용: {josa(T, '이', '가')} 요청한 {where} 직원 {len(new)}명을 뽑았다. {', '.join(h['title'] for h in hs)}. 입사는 {hs[0]['start']}.", ["hr_0", "hr_5", boss])
        D.notices.append({"t": at(D.day, m + 30), "cat": "인사", "title": f"[인사] {where} 직원 {len(new)}명 채용", "body": f"{T}의 인력 요청에 따라 서류 심사와 두 차례 면접을 거쳐 CPO가 결재했다. " + (f"1차 서류 심사에서 채용 담당 Miru가 지원 {D.screen[rid][0]}건 가운데 {D.screen[rid][1]}명을 추려 면접에 올렸다. " if rid in getattr(D, "screen", {}) else "") + f"{', '.join(h['title'] for h in hs)}. 입사는 {hs[0]['start']}.", **({"rec": [rid]} if rid in getattr(D, "recs", ()) else {})})
    if len(G) >= 4 and getattr(D, "recs", None):  # 한꺼번에 많이 뽑은 날은 오후에 한 번 모아 알린다
        recs = sorted(x for x in D.recs if x)
        D.notices.append({"t": at(D.day, max(15 * 60 + 40, busy + 55)), "cat": "인사", "title": f"[인사] 오늘의 채용 결과 {sum(map(len, G.values()))}명", "body": f"{len(G)}건의 인력 요청에 서류 심사와 두 차례 면접을 마쳤다. 입사는 {next(iter(G.values()))[0]['start']}.", "rec": recs})


def recruit(D, m, boss, hs, rid=None, brisk=False):
    """채용 절차 (취업규칙 제16조). 채용 담당 Miru가 면접위원 두세 명을 꾸리고 늘 직접 들어간다.
    1차 서류 심사 → 2차 면접(회의실을 빌려서) → 3차 그 라인 임원 면접 → CPO 결재. 돌려주는 것: 결재가 끝난 시각(분)"""
    S, me, r = D.S, "hr_5", rng("recruit", D.day.isoformat(), hs[0]["id"])
    if me not in S:
        return m
    n, where, dept = len(hs), hs[0]["where"], hs[0].get("dept", "")
    line = next((x for k, x in (("연구소", "lab_head"), ("퀀트", "qh"), ("기술적", "qh"), ("컴플라이언스", "audit_head"), ("거시", "ce"), ("HR", "vc"), ("행정", "vc"), ("건물", "vc")) if k in dept and x in S), "cio" if "cio" in S else "hr_0")
    pool, short = n * r.randint(6, 11), n * r.randint(2, 3)
    D.screen = {**getattr(D, "screen", {}), rid: (pool, short)}  # 공지에 1차 서류 심사 결과를 적는다
    D.memo(m, "hr_0", me, f"채용 진행: {where}", f"{where} {n}명 채용 건입니다. 면접위원을 꾸리고 서류부터 봐 주세요.")
    D.add(m + 4, "work_start", me, None, f"{where} 지원서 {pool}건을 읽고 {short}명을 추렸습니다.", dur=18, tag="1차 서류 심사")
    panel = [me] + ([boss] if boss != "hr_0" and boss in S else []) + [r.choice([i for i in ("hr_1", "hr_2", "hr_3", "hr_4") if i in S])]
    m2, d2 = m + 26, 16 if brisk else 25
    room = next((x for x in ("edu_room", "f3_meeting", "f4_meeting", "f5_meeting") if not room_busy(D, x, m2, d2)), "edu_room")
    # 회의실 하나에는 한 번에 네 명까지만 부른다 (면접위원까지 앉을 자리가 있어야 한다). 서류 통과자가 많으면 조를 나누고, 빈 회의실 여러 곳에서 HR 담당들이 나눠 본다 (Miru는 늘 한 방에 들어간다)
    k = -(-short // 4)
    free = [x for x in ("edu_room", "f3_meeting", "f4_meeting", "f5_meeting") if not room_busy(D, x, m2, 3 * (d2 + 2))] or [room]
    chairs = [me] + [i for i in ("hr_1", "hr_2", "hr_3", "hr_4") if i in S and i not in panel]
    nr = max(1, min(len(free), len(chairs), k))
    rounds, slot = -(-k // nr), lambda q: m2 + (q // nr) * (d2 + 2)
    room = free[0]
    how = (f"{short}명을 {m2 // 60:02d}:{m2 % 60:02d}에 면접합니다" if k == 1 else
           f"{short}명을 네 명씩 {k}조로 나눠 {m2 // 60:02d}:{m2 % 60:02d}부터 {slot(k - 1) // 60:02d}:{slot(k - 1) % 60:02d}까지 " + (f"회의실 {nr}곳에서 " if nr > 1 else "") + "차례로 면접합니다")
    D.memo(m + 23, me, panel[1], f"면접 안내: {where}", f"서류를 통과한 {how}. 회의실은 제가 잡아 두었습니다. 면접위원은 {', '.join(S[i]['title'] for i in panel)}입니다.", cc=panel[2:] + chairs[1:nr])
    if rid and (D.cut is None or D.cut >= m2 + d2 + 14):  # 면접이 끝나면 녹화가 남는다
        import interview
        D.recs = getattr(D, "recs", set()) | {interview.record(rid, at(D.day, m2), room, where, where, panel, line, hs, S, pool, short, d2)}
    import company
    guides = [i for i in S if S[i].get("room") == "info_desk"] or [i for i in ("admin_1", "admin_2", "admin_0") if i in S]
    for q in range(k):
        c, z = min(4, short - q * 4), q % nr
        gs = []  # 지원자는 직원이 아니라 손님이다: 1층 라운지에서 기다리다 안내를 받아 면접장으로 온다 (층 화면에 그려진다)
        for j in range(c):
            g = r.choice("mf")
            nm = f"{r.choice(company.FIRST_M if g == 'm' else company.FIRST_F)} {r.choice(company.LAST)}"
            gs.append({"id": f"g-{rid}-{q}-{j}", "name": nm, "title": "지원자 " + nm.split(" ")[0], "look": company.staffing.look(g, False, r)})
        if q < nr:  # 면접위원은 먼저 와서 앉아 기다린다
            for p in [chairs[z]] + (panel[1:] if z == 0 else []):
                D.add(slot(q) - 8, "work_start", p, free[z], "면접장에서 지원자를 기다립니다.", dur=8, tag="면접 준비")
        if guides:
            gd = guides[z % len(guides)]
            D.add(slot(q) - 9, "work_start", gd, "client_lounge", "면접 보러 오신 분들, 면접장으로 모시겠습니다.", dur=4, tag="면접 안내")
            D.add(slot(q) - 5, "work_start", gd, free[z], "이쪽입니다. 안에서 기다리고 계십니다.", dur=5, tag="면접 안내")
        D.add(slot(q), "meeting", chairs[z], free[z], "2차 면접을 시작하겠습니다.", dur=d2, with_=panel[1:] if z == 0 else [], title=f"{where} 2차 면접" + (f" {q + 1}조" if k > 1 else ""), kind="면접", guests=gs, **({"rec": rid} if q == 0 else {}),
              dlg=[["A", (f"서류를 통과한 {short}명 가운데 {q + 1}조 {c}명을 모십니다." if k > 1 else f"서류를 통과한 {short}명을 차례로 모십니다.") + " 질문은 맡으신 분야부터 부탁드립니다."]] +
                  ([["0", "맡길 일을 실제로 해 본 적이 있는지부터 묻겠습니다."], ["A", "저는 같이 일할 팀과 맞는지를 보겠습니다."], ["0", f"{n}명으로 좁혔습니다. 임원 면접으로 넘기시죠." if q >= k - nr else "이 조에서 눈에 띈 분은 표시해 두었습니다. 다음 조 모시죠."]] if z == 0 else [["A", "같이 일할 팀과 맞는지를 보겠습니다. 눈에 띈 분은 표시해 Miru님께 넘기겠습니다."]]))
    m2 = slot(k - 1)
    m3 = m2 + d2 + (1 if brisk else 5)
    D.add(m3, "consult", me, line, f"{where} 최종 후보 {n}명, 3차 임원 면접 부탁드립니다.", dur=8 if brisk else 10, tag="3차 임원 면접",
          dlg=[["A", f"{where} 최종 후보 {n}명입니다. 2차 면접 기록을 함께 올립니다."], ["B", "기록은 봤습니다. 제가 직접 만나 보고 답을 드리겠습니다."], ["B", "좋습니다. 이대로 결재 올리세요."]])
    m4 = m3 + (9 if brisk else 14)
    D.memo(m4, me, "hr_0", f"채용 품의: {where} {n}명", f"지원 {pool}건 가운데 서류로 {short}명, 2차 면접으로 {n}명을 골랐고 {S[line]['title']}의 3차 면접을 마쳤습니다. 결재 부탁드립니다.", cc=[boss, line])
    D.add(m4 + 4, "approve", "hr_0", me, "절차대로 했네요. 결재합니다.", dur=1)
    return m4 - 20


def intake(D):
    """오너의 종목 분석 지시가 1F 창구에 들어와 팀이 신설되기까지 (intake.py 가 실제로 처리한 건)."""
    for x in read_json(DATA / "intake" / "log.json") or []:
        if x["at"][:10] != D.day.isoformat():
            continue
        m, q = int(x["at"][11:13]) * 60 + int(x["at"][14:16]), x.get("name") or x["q"]
        word = "분석 중단" if x["kind"] == "편출" else "분석"
        D.add(m, "client_request", "client_1", "window_desk", f"{'오너 승인 도착' if x['status'] == '편출' else '오너 지시 접수'}: {q} {word}.", dur=6)
        if x["status"] == "승인 대기":  # 빼는 일은 한 번 더 여쭙는다
            D.dm(m + 4, "client_head", "client_2", [("client_head", f"{q} 분석을 멈춰 달라는 접수입니다. 무엇이 달라지는지 먼저 적어 주세요."), ("client_2", "담당 팀 인원, 남은 예측, 지난 리포트까지 적어 오너 서한으로 올리겠습니다."), ("client_head", "승인이 오기 전에는 팀에 알리지 마세요. 아직 정해진 일이 아닙니다.")])
            D.say(m + 12, "신종목", f"{q} 분석 중단을 오너 서한으로 여쭈었다. 승인이 올 때까지 담당 팀은 그대로 일한다.", ["client_head", "client_2"])
            continue
        D.memo(m + 2, "client_1", "client_head", "오너 지시 접수", f"오너가 {q} {word}을 지시했습니다. 확인 결과: {x['reason']}.")
        if x["status"] == "편출":
            head = f"head_{x['desk']}"
            D.dm(m + 9, "hr_0", head, [("hr_0", f"오너 지시로 {josa(q, '을', '를')} 내일부터 분석 대상에서 뺍니다. 담당 팀 {x['people']}명은 오늘까지 일하고 자리를 정리합니다."), (head, "알겠습니다. 쓰던 글은 거두고, 낸 예측은 만기까지 채점이 이어지는지 확인하겠습니다.")])
            D.say(m + 15, "인사", f"[CPO 결정] 팀 정리: 오너 지시로 {q}({x['ticker']})를 내일부터 분석 대상에서 빼고 {x['desk_name']} 데스크의 담당 팀 {x['people']}명 자리를 없앤다.", ["hr_0", head])
            D.notices.append({"t": at(D.day, m + 20), "cat": "인사", "title": f"[인사] {q} 팀 정리", "body": f"오너 지시로 {q}({x['ticker']})를 내일부터 분석 대상에서 뺀다. 담당 팀 {x['people']}명은 오늘까지 일한다. 예측 원장과 지난 리포트는 그대로 남고, 이미 낸 예측은 만기까지 채점한다."})
            continue
        if x["status"] != "편입" or x.get("keep"):
            D.say(m + 6, "신종목", f"[오너 지시] {q}: {x['status']}. {x['reason']}.", ["client_1", "client_head"])
            continue
        team, head, nr = [i for i in D.S if i.startswith(x["ticker"].lower() + "_")], f"head_{x['desk']}", x.get("new_room")
        D.memo(m + 6, "client_head", "hr_0", f"팀 신설 요청: {q}", f"오너 지시로 {josa(q, '을', '를')} 분석 대상 종목에 넣습니다. {x['desk_name']} 데스크에 담당 팀을 꾸려 주십시오.")
        D.dm(m + 9, "hr_0", head, [("hr_0", f"{q} 팀을 과장님 데스크에 신설합니다. 수석 한 명, 애널리스트 둘, 어시스턴트 둘입니다."), (head, "받겠습니다. 지금 방에는 자리가 없습니다만." if nr else "받겠습니다. 자리는 어디로 잡습니까?"),
                                   ("hr_0", f"{nr['floor']}에 '{nr['name']}' 방을 새로 냈습니다." if nr else "지금 데스크 방 빈 구획에 앉힙니다.")])
        D.say(m + 15, "인사", f"[CPO 결정] 팀 신설: 오너 지시로 {q}({x['ticker']}) 팀 {len(team)}명을 {x['desk_name']} 데스크에 꾸렸다." + (f" 자리가 모자라 {nr['floor']}에 '{nr['name']}' 방을 새로 냈다." if nr else ""), ["hr_0", head] + team[:3])
        D.notices.append({"t": at(D.day, m + 20), "cat": "인사", "title": f"[인사] {q} 팀 신설", "body": f"오너 지시로 {q}({x['ticker']})를 분석 대상 종목에 넣고 {x['desk_name']} 데스크에 {len(team)}명 팀을 신설했다. 다음 갱신부터 예측과 리포트가 나온다.", "ref": f"#/stock/{x['ticker']}"})


def inquiries(D):
    """오너 질의가 민원 데스크에 들어와 회신이 나가기까지 (inquiry.py 가 실제로 처리한 건)."""
    for p in sorted((DATA / "inquiries").glob("*.json")) if (DATA / "inquiries").exists() else []:
        x = read_json(p)
        if x["at"][:10] != D.day.isoformat() or any(s["who"] not in D.S for s in x["steps"]):
            continue
        m = int(x["at"][11:13]) * 60 + int(x["at"][14:16])
        rec, ra, ex, head = x["steps"]
        D.add(m, "client_request", "client_1", "window_desk", f"오너 질의 접수: {x['q'][:30]}", dur=3)
        D.memo(m + 1, "client_1", ra["who"], "오너 질의 배정", f"오너 질의입니다: {x['q']} 초안을 바로 써 주세요.")
        D.add(m + 1, "work_start", ra["who"], None, "오너 질의 회신을 기안합니다.", dur=2, tag="질의 회신")
        if ra["who"] != ex["who"]:
            D.add(m + 2, "consult", ra["who"], ex["who"], "질의 회신 초안입니다. 검토 부탁드립니다.", dur=2, dlg=[["A", "오너 질의 회신 초안입니다. 수치는 원자료에서 옮겼습니다."], ["B", x["summary"][:70]], ["A", "그 읽기를 첫 문단에 넣겠습니다."]])
        if ex["who"] != head["who"]:
            D.add(m + 3, "report", ex["who"], head["who"], "오너 질의 회신, 전결 부탁드립니다.", dur=2, dlg=[["A", "오너 질의 회신입니다. " + x["summary"][:60]], ["B", head["note"]]])
        D.say(m + 4, "보고", f"[질의 회신] 오너 질의 '{x['q'][:30]}'에 {D.S[ex['who']]['title']}의 검토와 {D.S[head['who']]['title']}의 전결로 회신했다.", [ra["who"], ex["who"], head["who"]], ref=f"#/inquiry/{x['id']}")


def material(D):
    """자료 요청: 다른 팀의 산출물이 필요한 사람이 쪽지로 청하고, 만든 사람이 파일을 붙여 답한다. 받은 사람은 자기 상사에게 전달하기도 한다."""
    tm = lambda p: p["t"] if isinstance(p["t"], (int, float)) else int(p["t"][:2]) * 60 + int(p["t"][3:5])
    S, r, P = D.S, rng("material", D.day.isoformat()), [p for p in D.products if p.get("ok") and p.get("t") is not None and 9 * 60 <= tm(p) < 16 * 60]
    r.shuffle(P)
    done = set()
    for p in P:
        j = p["by"]
        ask = [i for i in S if i != j and not S[i].get("branch") and S[i]["dept"] != S[j]["dept"] and S[i]["rank"] in ("애널리스트", "수석 애널리스트", "선임연구원", "연구실장", "팀장") and (set(S[i]["cover"]) & set(S[j]["cover"]) or D.st["rel"].get(key(i, j), {}).get("aff", 0) >= 30)]
        if not ask or j in done:
            continue
        i, m = r.choice(ask), max(tm(p) + r.randint(25, 80), S[j]["hours"][0] + 60)
        if i in done or m > 17 * 60 or not D.free(j, m, m + 1):
            continue
        done |= {i, j}
        file = [(f"{p['subj']} 검토 자료", f"#/company?tab=work&d={D.day.isoformat()}")]
        D.memo(m, i, j, f"자료 요청: {p['subj']}", f"{S[j]['title']}님, 오늘 보고하신 {p['subj']} 자료를 받아 볼 수 있을까요. 제 쪽 판단에 같이 놓고 보려고 합니다.", cc=[S[j]["rel"]["mentor"]] if r.random() < .5 else [])
        back = D.memo(m + r.randint(8, 25), j, i, f"Re: 자료 요청: {p['subj']}", f"첨부합니다. 요지는 이렇습니다. {p['claim']} {p['flip']}", cc=[S[j]["rel"]["mentor"]] if r.random() < .5 else [], att=file)
        boss = S[i]["rel"]["mentor"]
        if boss in S and boss != j and r.random() < .3 + D.tr[i]["C"] * .4:
            D.memo(m + 34, i, boss, f"Fw: {p['subj']} 검토 자료", f"{S[j]['title']}에게 받은 자료입니다. 우리 쪽 보고에도 닿는 내용이라 전달드립니다.", att=file, fw=back)
        D.soc.bump(D.st, i, j, aff=1, why="자료 공유", day=D.day)
        if len(done) >= 12:
            break


def counsel(D):
    """정기 상담. HR 조직문화 담당은 날마다 세 사람, 감사본부 고충 담당은 화·목에 두 사람을 본다.
    차례는 요즘 가장 지친 사람부터, 두 주 안에 본 사람은 건너뛴다. 무슨 말이 오갔는지는 남기지 않는다(취업규칙 제12조)."""
    S, A, st = D.S, D.A, D.st
    if D.wd > 4:
        return
    seen = st.setdefault("counsel", {})
    fresh = lambda i: (D.day - dt.date.fromisoformat(seen[i])).days > 13 if i in seen else True
    load = lambda i: A[i]["stress"] + D.outcome.get(i, [0, 0])[1] * .1  # 스트레스와 오늘 돌려받은 보고
    done = {}
    for who, slots, name in (("hr_4", (840, 870, 900), "HR 정기 상담"), ("comp_2", (930, 960) if D.wd in (1, 3) else (), "감사본부 고충 상담")):
        if who not in S:
            continue
        for m in slots:
            i = next((i for i in sorted(A, key=lambda i: -load(i)) if i in S and fresh(i) and i != who and S[i]["room"] != S[who]["room"] and not S[i].get("branch") and D.free(i, m, m + 15) and D.free(who, m, m + 15)), None)
            if not i:
                continue
            D.add(m, "consult", i, who, name, dur=15, tag="정기 상담", dlg=[["B", "문 닫겠습니다. 여기서 한 말은 기록하지 않습니다."], ["A", "네, 감사합니다."]])
            A[i]["stress"] = round(A[i]["stress"] * .8, 3)  # 털어놓으면 가벼워진다
            seen[i] = D.day.isoformat()
            done.setdefault(who, []).append(i)
    n1, n2 = len(done.get("hr_4", [])), len(done.get("comp_2", []))
    if n1 + n2:
        back = sum(D.outcome.get(i, [0, 0])[1] for v in done.values() for i in v)
        D.say(16 * 60 + 20, "인사", f"[정기 상담] HR {n1}건{f', 감사본부 고충 상담 {n2}건' if n2 else ''}. 내용은 남기지 않는다.", list(done))
        if n1 and "hr_0" in S:
            D.memo(16 * 60 + 25, "hr_4", "hr_0", "정기 상담 일일 보고", f"오늘 {n1}명을 만났습니다. 누가 무슨 말을 했는지는 적지 않습니다. 이 가운데 오늘 돌려받은 보고는 모두 {back}건입니다." + (" 보고가 되돌아오는 일이 겹친 사람이 있어 배정을 한 번 봐 주시면 좋겠습니다." if back >= 2 else ""))
    if D.wd == 0:
        D.notices.append({"t": at(D.day, 425), "cat": "HR", "title": "[정기 상담] 이번 주 상담 창구", "body": "HR 조직문화 담당: 날마다 14:00, 14:30, 15:00 (2F). 감사본부 직원 고충 담당: 화·목 15:30, 16:00 (9F). 예약 없이 와도 되고, 내용은 기록하지 않습니다."})


def lab_hr(D):
    """본부 HR이 연구소 인사도 맡는다 (오너 지시). 수요일마다 조직·채용 담당이 연구실별 인원과 부하를 보고 충원과 연구실 신설이 필요한지 연구소장에게 알린다."""
    import needs
    S = D.S
    if D.wd != 2 or "hr_3" not in S or "lab_head" not in S:
        return
    rows = [(next((s["title"].split(" ")[0] for s in S.values() if s["room"] == r), r), *x, r) for r in needs.LAB_ROOMS for x in [needs.lab_load(S, D.A, r)] if x]
    if not rows:
        return
    top, big = max(rows, key=lambda x: x[2]), max(rows, key=lambda x: x[1])
    names = {"labs": "연구실 I", "labs_b": "연구실 II", "situation_room": "상황실"}
    body = " ".join(f"{names[r]} {n}명, 평균 스트레스 지수 {v:.0f}점." for _, n, v, r in rows)
    hire = (f"기준({needs.LAB_LIMIT}점)을 넘은 곳은 {names[top[3]]}입니다. 연구원 한 명을 뽑겠습니다." if top[2] >= needs.LAB_LIMIT and top[3] == "situation_room" else
            f"기준({needs.LAB_LIMIT}점)을 넘은 곳은 {names[top[3]]}입니다. 연구실은 실장, 선임, 연구원 셋이 한 조라 한 명만 더하지 않고, 연구실 하나를 새로 만드는 안을 오너께 올리겠습니다." if top[2] >= needs.LAB_LIMIT else f"기준({needs.LAB_LIMIT}점)을 넘는 곳이 없어 이번 주 충원은 없습니다.")
    split = f"가장 큰 곳은 {names[big[3]]}({big[1]}명)입니다. " + ("16명을 넘어 연구실을 나누는 안을 올리겠습니다." if big[1] > 16 else "16명을 넘으면 연구실을 나누는 안을 올리겠습니다.")
    D.memo(10 * 60 + 40, "hr_3", "lab_head", "연구소 주간 인력 검토", f"{body} {hire} {split} 필요한 전공이 따로 있으면 알려 주십시오.", cc=["hr_0", "lab_deputy"])
    D.say(10 * 60 + 40, "인사", f"[연구소 인력 검토] {hire}", ["hr_3", "lab_head"])


def teamwork(D):
    """종목팀의 분담. 재무 담당은 재무제표에서, 사업 담당은 산업 쪽에서, 어시스턴트는 찾아 온 자료에서 저마다 한 가지를 들고 수석에게 간다.
    에이전트가 쓴 것(work)이 있으면 그것을, 없으면 자료철에서 그 사람의 몫을 골라 그 사람의 성향대로 읽는다. 수석은 받은 것을 한 줄로 묶어 팀에 돌린다."""
    import evidence
    import sources
    S = D.S
    if D.wd >= 5:
        return
    for st in D.soc.stocks:
        sr, fin, biz = st["team"]
        if sr not in S:
            continue
        xs, used, got = evidence.insights(st), set(), []
        src = sources.load(st["ticker"])
        chart = st["ticker"].lower() + "_chart"
        for k, m in enumerate((fin, biz, fin + "_ra", biz + "_ra", chart)):
            if m not in S:
                continue
            w = D.ai.get(m, {}).get("work")
            if w:
                line, tail = w["finding"], w.get("read") or w.get("ask") or ""
            elif m == chart:
                import technical
                T = technical.ta(st)
                x = T[D.day.toordinal() % len(T)] if T else None
                if not x:
                    continue
                line, tail = x["fact"], x["up"] if evidence.lean(S[m]) else x["down"]
            elif m.endswith("_ra"):
                x = src[(k + D.day.toordinal()) % len(src)] if src else None
                if not x:
                    continue
                line, tail = f"{x['publisher']} 자료를 찾아 대조했습니다. {x['fact']}", "원문 주소를 자료철에 붙여 두었습니다."
            else:
                x = evidence.pick([y for y in xs if y["key"] not in used], S[m], want="cash" if m == fin else "growth")
                if not x:
                    continue
                used.add(x["key"])
                line, tail = x["fact"], x["up"] if evidence.lean(S[m]) else x["down"]
            t = max(S[m]["hours"][0], S[sr]["hours"][0]) + 14 + k * 7
            t = t if t + 4 < 8 * 60 + 28 else 9 * 60 + 20 + k * 9  # 아침 보고 전에 못 가면 보고가 끝난 뒤에 간다
            if not (D.free(m, t, t + 4) and D.free(sr, t, t + 4)):
                continue
            ack = coach.line(sr, 6, m + D.day.isoformat())
            D.add(t, "consult", m, sr, f"{st['name']} {'차트' if m == chart else '재무' if '_fin' in m else '사업'} 쪽에서 찾은 것입니다.", dur=4, dlg=[["A", line], ["A", tail], ["B", ack]] if tail else [["A", line], ["B", ack]], tag="분담 보고", ref=f"#/stock/{st['ticker']}")
            got.append((m, line))
        if len(got) >= 2:
            D.dm(max(S[sr]["hours"][0] + 50, 9 * 60 + 55), sr, None, [(sr, f"오늘 {st['name']}에서 받은 것 {len(got)}건, 정리해서 보고에 넣겠습니다. 재무 쪽과 사업 쪽 읽기가 갈리면 둘 다 적겠습니다.")] + [(m, "네, 숫자는 원자료에서 다시 대조해 두겠습니다." if m.endswith("_ra") else "제 쪽 근거는 표로 붙여 두었습니다.") for m, _ in got[:2]],
                 ch=f"grp:{st['name']}팀-{sr}", members=[sr] + [m for m, _ in got])
            D.say(9 * 60 + 56, "보고", f"[업무 분담] {st['name']} 팀: " + " / ".join(f"{S[m]['title'].replace(st['name'] + ' ', '')}: {l[:46]}" for m, l in got), [sr] + [m for m, _ in got], ref=f"#/stock/{st['ticker']}")


def industry_work(D):
    """산업 동향 분석팀, 섹터 분석팀, 기술적분석 데스크, 퀀트팀의 하루: 맡은 섹터를 실제 보도와 시세로 점검하고, 해당 데스크 과장에게 쪽지로 넘기고, 팀장이 CIO에게 보고한다."""
    import industry
    S = D.S
    if D.wd >= 5:
        return
    ih = "industry_head" if "industry_head" in S else "cio"  # 산업과장이 오면 두 팀은 과장에게 보고한다
    for room, tag, boss in (("industry_desk", "산업 동향", ih), ("sector_desk", "섹터 분석", ih), ("ta_desk", "기술적 분석", "qh"), ("quant_room", "계량 분석", "qh")):
        team = [i for i in S if S[i]["room"] == room and S[i]["rank"] != "과장"]
        if not team:
            continue
        lead = next((i for i in team if S[i]["rank"] in ("팀장", "수석 애널리스트")), team[0])
        for k, i in enumerate(x for x in team if x != lead):
            j = council.judge(D, i, set())
            m = S[i]["hours"][0] + 25 + k * 5
            if not j or not D.free(i, m, m + 30):
                continue
            D.add(m, "work_start", i, None, j["why"], dur=30, tag=tag)
            desk = next((d for d, n in (("bigtech", "빅테크"), ("semi", "반도체"), ("growth", "신성장"), ("consumer", "소비재"), ("health", "헬스케어")) if n in S[i]["title"]), None)
            st_ = next((x for x in D.soc.stocks if j.get("subj", "").startswith(x["name"] + " ")), None)
            if st_ and room in ("ta_desk", "quant_room") and st_["senior"] in S:  # 차트와 계량으로 본 것은 그 종목의 수석에게 넘긴다
                D.memo(m + 35, i, st_["senior"], f"{tag}: {j['subj']}", f"{j['why']} {j['pos'] if isinstance(j['pos'], str) else j['pos'][0]} {j['flip']}", cc=[x for x in st_["team"][1:] if x in S], att=[(f"{st_['name']} 자료철", f"#/stock/{st_['ticker']}")])
            if desk and f"head_{desk}" in S:  # 그 섹터를 보는 과장에게 넘긴다. 수석들이 참조로 받는다
                D.memo(m + 35, i, f"head_{desk}", f"{tag}: {industry.QUERY[desk][1]}", f"{j['why']} {j['pos'] if isinstance(j['pos'], str) else j['pos'][0]}", cc=[s["senior"] for s in D.soc.stocks if s["desk"] == desk][:3], att=[("섹터와 산업 동향 표", "#/stocks")])
        j = council.judge(D, lead, set())
        m = 11 * 60 + 5 + {"industry_desk": 0, "sector_desk": 20, "ta_desk": 0, "quant_room": 20}[room]
        if j and boss in S and D.free(lead, m, m + 6) and D.free(boss, m, m + 6):
            ok = D.ok(lead, boss, f"{tag} 보고")
            D.add(m, "report", lead, boss, f"{tag} 보고", dur=6, dlg=habits.receive(S[boss], [["A", j["why"]], ["A", j["pos"] if isinstance(j["pos"], str) else j["pos"][0]], ["B", "종목팀에는 넘겼습니까?"], ["A", ("해당 종목 수석들에게 쪽지로 넘겼습니다. " if boss == "qh" else "해당 과장과 수석들에게 쪽지로 넘겼습니다. ") + j["flip"]], ["B", "좋습니다. 데일리에 넣읍시다." if ok else "한 줄이 모자랍니다. 근거를 더 붙여 다시 오세요."]]))
    if ih != "cio":
        j, m = council.judge(D, ih, set()), 11 * 60 + 45
        if j and "cio" in S and D.free(ih, m, m + 6) and D.free("cio", m, m + 6):
            ok, pos = D.ok(ih, "cio", "산업과 보고"), j["pos"] if isinstance(j["pos"], str) else j["pos"][0]
            D.add(m, "report", ih, "cio", "산업과 종합 보고", dur=6, dlg=habits.receive(S["cio"], [["A", j["why"]], ["A", pos], ["B", "어느 데스크와 맞춰 봤습니까?"], ["A", "해당 과장들과 오전에 맞춰 봤고, 다르게 보는 곳은 따로 적었습니다."]]))
            D.add(m + 6, "approve" if ok else "reject", "cio", ih, "좋습니다. 데일리에 한 줄 넣죠." if ok else "데스크마다 말이 다릅니다. 한 번 더 맞춰 오세요.", dur=2)
    R = industry.sector(D.soc.stocks)
    if len(R) >= 2 and any(S[i]["room"] == "sector_desk" for i in S):
        D.notices.append({"t": at(D.day, 11 * 60 + 40), "cat": "섹터", "title": f"[섹터] 20일 기준 가장 앞선 섹터는 {R[0]['name']}, 가장 뒤진 섹터는 {R[-1]['name']}", "body": " / ".join(f"{x['rank']}. {x['name']} {x['ex20']:+.1f}%p" for x in R) + " (S&P 500 대비 초과 수익)"})


def altdesk(D):
    """금·가상자산 분석팀의 하루: 맡은 자산을 실제 시세로 점검하고 팀장이 거시과장에게 보고한다."""
    S = D.S
    team = [i for i in S if S[i]["room"] == "alt_desk"]
    if not team or D.wd >= 5:
        return
    lead = next((i for i in team if S[i]["rank"] == "팀장"), team[0])
    for k, i in enumerate(x for x in team if x != lead):
        j = council.judge(D, i, set())
        m = S[i]["hours"][0] + 20 + k * 6
        if j and D.free(i, m, m + 30):
            D.add(m, "work_start", i, None, j["why"], dur=30, tag="시세 점검")
    j = council.judge(D, lead, set())
    m = 11 * 60 + 40
    if j and "head_macro" in S and D.free(lead, m, m + 6) and D.free("head_macro", m, m + 6):
        ok = D.ok(lead, "head_macro", "금·가상자산 보고")
        pos = j["pos"] if isinstance(j["pos"], str) else j["pos"][0]
        D.add(m, "report", lead, "head_macro", "금·가상자산 동향 보고", dur=6, dlg=habits.receive(S["head_macro"], [["A", j["why"]], ["A", pos], ["B", "그 판단을 바꿀 조건은 뭡니까?"], ["A", j["flip"]], ["B", "알겠습니다. 데일리에 한 줄 넣읍시다." if ok else "근거가 한 줄 모자랍니다. 보강해서 다시 오세요."]]))


def facility(D):
    """건물관리본부: 날마다 시설을 점검하고, 새 방이 생기면 공사와 자리 배치를 맡는다."""
    S = D.S
    team = [i for i in S if S[i]["dept"] == "건물관리"]
    if not team or D.wd >= 5:
        return
    lead = team[0]
    for k, i in enumerate(team[1:]):
        if D.free(i, 9 * 60 + 40 + k * 20, 9 * 60 + 70 + k * 20):
            D.add(9 * 60 + 40 + k * 20, "work_start", i, None, ["층별 자리 현황을 다시 셉니다.", "공조와 조명을 층마다 점검합니다."][k % 2], dur=30, tag="시설 점검")
    for x in read_json(DATA / "intake" / "log.json") or []:
        if x["at"][:10] == D.day.isoformat() and x.get("new_room"):
            m, nr = int(x["at"][11:13]) * 60 + int(x["at"][14:16]) + 10, x["new_room"]
            D.memo(m, "hr_0", lead, f"방 신설: {nr['name']}", f"{x.get('name') or x['q']} 팀이 들어갈 자리가 없습니다. {nr['floor']}에 '{nr['name']}' 방을 내 주십시오.")
            D.say(m + 12, "인사", f"[건물관리] {S[lead]['title']}: {nr['floor']}에 '{nr['name']}' 방을 새로 냈다. 외부 업체와 긴급 수의계약을 맺어 칸막이를 세우고, 본부가 검사한 뒤 자리를 배치했다.", team)


def requests(D):
    """직원이 스스로 낸 요청과 받은 부서의 답 (needs.py 가 처리한 결과)."""
    for x in read_json(DATA / "needs" / f"{D.day.isoformat()}.json") or []:
        if x["by"] not in D.S or x["to"] not in D.S or x["by"] == x["to"]:
            continue
        D.memo(x["at"], x["by"], x["to"], f"{x['kind']} 요청", x["text"])
        D.memo(x["at"] + 15, x["to"], x["by"], f"Re: {x['kind']} 요청", x["reply"])
        D.say(x["at"] + 15, "인사" if x["kind"] == "인력" else "일정", f"[요청] {D.S[x['by']]['title']}의 {x['kind']} 요청: {x['text']} → {D.S[x['to']]['title']}: {x['reply']}", [x["by"], x["to"]])


CUTE = [("입사 안내 자료 봤어요. 처음 온 사람도 헤매지 않겠던데요.", "넵! 감사합니다. 혹시... 빠진 건 없었나요?"), ("면접 일정표, 한 번에 맞춰 놨네요. 덕분에 살았어요.", "넵! 다행이에요."),
        ("교육 자료 정리해 둔 거 봤어요. 손이 정말 야무지네요.", "넵! 감사합니다."), ("인사 서류 색인 누가 했나 했더니 Miru님이었군요. 찾기 쉬워졌어요.", "넵! 혹시... 불편한 데 있으면 말씀해 주세요."),
        ("어제 부탁한 것 벌써 해 놨네요. 믿고 맡기게 돼요.", "넵! 감사합니다.")]
TREAT = ["딸기 케이크", "쿠키", "귤", "초콜릿", "밀크티", "마카롱"]


def miru(D):
    """Miru는 팀의 귀여움을 받는다: 선배들이 일을 칭찬하고, 다른 부서 사람이 간식을 두고 가고, CPO가 챙긴다. 그만큼 친밀도와 평판이 오른다."""
    S, A, r, me = D.S, D.A, rng("miru", D.day.isoformat()), "hr_5"
    if D.wd >= 5 or me not in S:
        return
    k = D.day.toordinal()
    a = ["hr_1", "hr_2", "hr_3", "hr_4"][k % 4]
    m = 10 * 60 + 40 + r.randint(0, 30)
    if D.free(a, m, m + 3) and D.free(me, m, m + 3):
        x = CUTE[k % len(CUTE)]
        D.add(m, "praise", a, me, x[0], dur=2, dlg=[["A", x[0]], ["B", x[1]]])
        D.praised(a, me)
        D.say(m, "칭찬", f"{josa(S[a]['title'], '이', '가')} Miru의 일을 칭찬했다: {x[0]}", [a, me])
    pool = sorted((i for i in S if S[i]["dept"] != "HR" and not S[i].get("branch") and S[i]["rank"] not in ("회장", "부회장") and D.tr[i]["E"] + D.tr[i]["A"] > 1.1), key=lambda i: sum(map(ord, i)) * 7 % 101)
    v, m2 = pool[k % len(pool)] if pool else None, 15 * 60 + 5 + r.randint(0, 25)
    if v and D.free(v, m2, m2 + 4) and D.free(me, m2, m2 + 4):
        t = TREAT[k % len(TREAT)]
        D.add(m2, "consult", v, me, f"Miru님, {t} 두고 갈게요.", dur=3, dlg=[["A", f"Miru님, 지난번 입사 안내 고마웠어요. {t} 좀 드세요."], ["B", "넵! 감사합니다. 혹시... 같이 드실래요?"], ["A", "그럼 하나만요. 팀 분들이랑 나눠 드세요."]])
        D.soc.bump(D.st, v, me, aff=2.5, why="간식 선물", day=D.day)
        A[me]["mood"] = min(1, A[me]["mood"] + .04)
        D.say(m2, "커피챗", f"{josa(S[v]['title'], '이', '가')} HR에 들러 Miru에게 {josa(t, '을', '를')} 두고 갔다.", [v, me])
    if D.wd in (1, 3):
        D.dm(16 * 60 + 40 + r.randint(0, 15), "hr_0", me, [("hr_0", "오늘 정리한 채용 일정표, 그대로 써도 되겠어요. 잘했어요."), (me, "넵! 감사합니다. 혹시... 고칠 곳 있으면 말씀해 주세요."), ("hr_0", "지금처럼만 하면 돼요. 퇴근 늦지 않게 하고요.")])
        D.soc.bump(D.st, "hr_0", me, aff=1.5, why="CPO의 격려", day=D.day)
    for j in ("hr_1", "hr_2", "hr_3", "hr_4"):  # 한 팀에서 매일 보는 사이
        D.soc.bump(D.st, j, me, aff=.6)
    A[me]["stress"] = max(0, A[me]["stress"] - .02)


def exec_people(D):
    """임원이 직원과 점심을 하거나 커피를 사며 회사 돌아가는 얘기를 듣고 힘을 북돋운다. 하는지와 방식은 성격이 정한다:
    외향적이고 다정할수록 자주, 외향적이면 점심, 아니면 오후 커피. 과장·CIO는 직원을 방으로 부르기도 한다
    (꼼꼼할수록 자주. 반려가 잦은 사람은 면담, 칭찬받은 사람은 격려)."""
    S, A, r = D.S, D.A, D.r
    staff = [i for i in S if not S[i].get("branch") and S[i]["rank"] not in ("회장", "부회장", "C-Level", "비서", "바리스타") and i not in EXECS and i != "cafe_0"]
    for x in EXECS:
        if x not in S or x not in D.tr:
            continue
        t = D.tr[x]
        if r.random() > 0.12 + 0.55 * t["E"] * t["A"]:
            continue
        lunch = t["E"] > 0.55
        dur, place = (45, "dining_room") if lunch else (15, "lobby_cafe")
        m = next((m for m in ((12 * 60 + 5, 12 * 60 + 25) if lunch else (10 * 60 + 20, 15 * 60 + 35, 16 * 60 + 10)) if D.free(x, m, m + dur)), None)
        if m is None:
            continue
        # 기분이 가라앉은 사람과 다른 부서 사람을 섞어 고른다
        pool = sorted((i for i in staff if D.free(i, m, m + dur)), key=lambda i: (A[i]["mood"] + r.uniform(0, .6), i))
        g, seen = [], set()
        for i in pool:
            if S[i]["dept"] not in seen:
                g.append(i); seen.add(S[i]["dept"])
            if len(g) == 3:
                break
        if len(g) < 2:
            continue
        warm = t["A"] > 0.6
        T = S[x]["title"]
        lines = [["A", "요즘 현장은 어때요? 편하게 얘기해 주세요." if warm else "요즘 팀에서 막히는 게 뭡니까?"],
                 ["0", "자료 정리가 늦어지는 게 제일 힘듭니다."],
                 ["A", "그건 제가 챙기겠습니다. 다들 잘하고 있어요." if warm else "알겠습니다. 다음 주까지 방법을 찾죠."],
                 ["1", "감사합니다. 힘이 나네요."]]
        ask, bye = ("오늘 점심 제가 살게요. 13층에서 같이 먹어요.", f"좋아요. {m // 60}시 {m % 60}분에 봐요.") if lunch else ("잠깐 커피 한잔해요. 1층 카페로 오세요.", "네, 먼저 가 있을게요.")
        D.dm(m - 30, x, None, [(x, ask)] + list(zip(g, ["좋습니다. 시간 맞춰 가겠습니다.", "감사합니다. 저도 가겠습니다.", "네, 하던 것만 마치고 바로 가겠습니다."])) + [(x, bye)], ch=f"grp:{'점심' if lunch else '커피'}-{x}", members=[x] + g)
        D.add(m, "lunch" if lunch else "coffee", x, place, lines[0][1], dur=dur, with_=g, dlg=lines, topic="회사 이야기")
        for i in g:
            A[i]["mood"] = min(1, A[i]["mood"] + .04)
            A[i]["stress"] = max(0, A[i]["stress"] - .03)
            D.soc.bump(D.st, x, i, aff=3, why=f"{T} {'점심' if lunch else '커피'}", day=D.day)
        A[x]["mood"] = min(1, A[x]["mood"] + .03)
        D.say(m, "점심" if lunch else "커피챗", f"{josa(T, '이', '가')} {', '.join(S[i]['title'] for i in g)}에게 {'점심을 함께하며' if lunch else '커피를 사며'} 회사 돌아가는 얘기를 듣고 힘을 북돋웠다.", [x] + g)
    # 호출: 과장과 CIO가 직원을 방으로 부른다
    for b in [i for i in S if S[i]["rank"] == "과장" and not S[i].get("branch")] + ["cio"]:
        if b not in D.tr or r.random() > 0.15 + 0.35 * D.tr[b]["C"]:
            continue
        sub = S[b]["rel"]["mentees"]  # 보고 라인: 직속 부하와 그 아래까지
        team = [i for i in dict.fromkeys(sub + [y for z in sub if z in S for y in S[z]["rel"]["mentees"]]) if i in staff]
        if not team:
            continue
        x = max(team, key=lambda i: (A[i]["no"] - A[i]["ok"] * .5, A[i].get("praise", 0), i)) if r.random() < .6 else r.choice(team)
        talk = A[x]["no"] > A[x]["ok"] * .6 and A[x]["no"] >= 2
        m = r.choice([10 * 60 + 40, 11 * 60 + 15, 14 * 60 + 20, 16 * 60 + 5])
        if not (D.free(b, m, m + 10) and D.free(x, m - 2, m + 10)):
            continue
        Tb, Tx = S[b]["title"], S[x]["title"]
        D.memo(m - 20, b, x, "면담 요청", f"{Tx}님, {m // 60}시 {m % 60:02d}분에 제 방에서 잠깐 뵙겠습니다. " + ("최근 반려 건을 같이 보려고 합니다. 자료는 따로 준비하지 않으셔도 됩니다." if talk else "지난 분석 이야기를 나누고 싶습니다. 편하게 오세요."))
        D.memo(m - 19, x, b, "Re: 면담 요청", habit(S[x], "네, 시간 맞춰 가겠습니다."))
        dlg = ([["B", "요즘 반려가 잦네요. 어디서 막히는지 같이 봅시다."], ["A", "근거 등급에서 자주 걸립니다."], ["B", "출처부터 먼저 확인하고 올리세요."]] if talk else
               [["B", "지난번 분석 좋았어요. 그 방식대로 계속 갑시다."], ["A", "감사합니다. 다음 건도 그렇게 하겠습니다."]])
        D.add(m, "consult", x, b, dlg[0][1], dur=10, dlg=dlg, tag="호출")
        A[x]["stress" if talk else "mood"] = round(min(1, A[x]["stress" if talk else "mood"] + (.03 if talk else .04)), 3)
        D.say(m, "보고", f"{josa(Tb, '이', '가')} {josa(Tx, '을', '를')} 방으로 불러 {'반려가 잦은 이유를 함께 짚었다' if talk else '최근 분석을 격려했다'}.", [b, x])


def ended(s):
    """말끝을 맞춘다: 마침표는 부르는 쪽에서 찍으므로 떼고, 중간에서 끊긴 옛 기록은 끝난 문장까지만 남긴다."""
    s = s.strip()
    if s and s[-1] not in ".?!…" and len(s) > 150 and not re.search(r"[다요음함]$", s):
        s = s[:max(s.rfind(". "), 0)] or s
    return s.rstrip(".")


def report_line(D):
    """회사 리포트의 보고 라인. flow.py 가 실제로 처리한 단계(처리 시각, 오간 말, 의견, 고친 곳)를 그 시각에 그대로 보여 준다.
    아직 처리되지 않은 단계는 아무 일도 일어나지 않는다."""
    S, A = D.S, D.A
    iso = D.day.isoformat()
    docs = day_docs(iso)  # 저녁에 결재하고 다음 날 아침에 나가는 문서도 일한 날에 보인다
    signed = {}
    for k, x in enumerate(docs):
        steps, title = [{**z, "note": ended(z.get("note", ""))} for z in x.get("steps") or x.get("approval") or []], x["title"]
        people = {}
        for n, st in enumerate(steps):
            if not st.get("at") or st["at"][:10] != iso or st["who"] not in S :
                continue
            who, au, m = st["who"], x["author"], int(st["at"][11:13]) * 60 + int(st["at"][14:16])
            people = {"author": au, "reviewer": x.get("reviewer") or next((z["who"] for z in steps if z["step"] == "검토"), who), "partner": x.get("partner") or next((z["who"] for z in steps if z["step"] == "협조"), "comp_1"), "approver": who}
            if st["step"] == "기안":
                D.say(m, "보고", f"[기안] {josa(S[au]['title'], '이', '가')} '{title}' 초안을 써서 {S[x['reviewer']]['title'] if x.get('reviewer') in S else '검토자'}에게 올렸다.", [au])
                continue
            t, DOC = m - 2 * (k % 4), f"#/company?tab=sign&d={iso}"
            if st["step"] == "결재" and x["kind"] == "notes":
                signed.setdefault((who, m), []).append((au, people["reviewer"], title))
                D.memo(m, who, au, "결재 완료", f"'{title}' 노트를 결재했습니다. {st.get('note', '')}.", cc=[people["reviewer"], "comp_1"], att=[(f"{title} (최종본)", f"#/report/{x['id']}")])
                continue
            back = n and steps[n - 1].get("result") == "보완 요청"  # 컴플라이언스가 돌려보낸 것을 고쳤으면 컴플라이언스로 들고 간다
            a, b = (au, who) if who != au else (au, people["partner"] if back else people["reviewer"])
            dlg = [["A" if people.get(w) == a else "B", y] for w, y in st.get("talk", []) if people.get(w) in (a, b)]
            tag = {"검토": "검토", "수정": "수정 중", "협조": "협조", "결재": "결재"}[st["step"]]
            if a in S and b in S and a != b and dlg and D.free(a, t, t + 5) and D.free(b, t, t + 5):
                D.add(t, "report" if st["step"] == "결재" else "consult", a, b, dlg[0][1], dur=5, dlg=dlg, tag=tag)
            ops, ch, TT = st.get("opinions", []), st.get("changes", []), S[who]["title"]
            if st["step"] == "검토":
                harsh = ops and D.tr[who]["A"] < .5
                D.say(m, "보고", f"[검토] {josa(TT, '이', '가')} '{title}' 초안을 읽고 " + (f"{'꾸짖으며 ' if harsh else ''}의견 {len(ops)}건을 달아 돌려보냈다: " + " / ".join(o["text"] for o in ops) if ops else "의견 없이 협조로 넘겼다."), [who, au])
                if ops:
                    D.memo(m, who, au, "검토 의견", f"'{title}' 초안에 대한 의견입니다. " + " ".join(f"{i + 1}) {o['text']}" for i, o in enumerate(ops)), cc=[x.get("approver")] if x.get("approver") else [], att=[(f"{title} (초안, 의견 표시)", DOC)])
                    A[au]["stress"] = min(1, A[au]["stress"] + (.03 if harsh else .01))
                    D.soc.bump(D.st, au, who, aff=-1 if harsh else 0, why="리포트 검토 지적", day=D.day)
                else:
                    A[au]["mood"] = min(1, A[au]["mood"] + .03)
                    D.soc.bump(D.st, au, who, aff=2, why="리포트 검토 칭찬", day=D.day)
            elif st["step"] == "수정":
                D.memo(m, au, people["reviewer"], "Re: 검토 의견", f"'{title}' 수정본을 올립니다. {len(ch)}곳을 고쳤습니다. " + " ".join(f"{i + 1}) {('추가: ' + c['after']) if c['after'] and not c['before'] else '삭제' if not c['after'] else '교체: ' + c['after']}" for i, c in enumerate(ch)), cc=["comp_1"], att=[(f"{title} (수정본)", DOC)])
                D.say(m, "보고", f"[수정] {josa(TT, '이', '가')} '{title}'의 의견을 반영해 {len(ch)}곳을 고친 수정본을 올렸다.", [au, people["reviewer"]])
            else:
                D.say(m, "보고", f"[{st['step']}] {TT}: '{title}' {st.get('note', '')}.", [who, au])
                if st["step"] == "결재":
                    D.memo(m, who, au, "결재 완료", f"'{title}' 최종본을 결재했습니다. {st.get('note', '')}.", cc=[people["reviewer"], "comp_1"], att=[(f"{title} (최종본)", f"#/report/{x['id']}")])
    for (ap, m), items in signed.items():  # 종목 노트는 데스크 과장들이 모인 자리에서 한 번에 결재한다
        heads = [h for h in dict.fromkeys(rv for _, rv, _ in items) if h in S]
        t = m - 8
        att = [h for h in heads if D.free(h, t, t + 8)]
        if D.free(ap, t, t + 8) and len(att) > 1:
            D.add(t, "meeting", ap, "exec_meeting", f"종목 노트 {len(items)}건, 고친 곳부터 보겠습니다.", dur=8, with_=att, title="종목 노트 결재 회의", kind="정기", v=2,
                  dlg=[["A", f"종목 노트 {len(items)}건입니다. 검토에서 고친 곳부터 말씀해 주세요."]] + [z for n, h in enumerate(att[:4]) for z in ([[str(n), f"{next(t_ for _, rv, t_ in items if rv == h)}. 구간 폭과 틀렸다고 볼 조건을 보강했습니다."]])] +
                      [["A", "보강한 문장이 원장 수치와 맞는지 확인했습니까?"], ["0", "네. 컴플라이언스가 각주와 함께 대조했습니다."], ["A", f"그럼 {len(items)}건 모두 결재합니다. 발행하세요."]])
        D.say(m, "보고", f"[결재] {josa(S[ap]['title'], '이', '가')} 종목 노트 {len(items)}건을 결재했다. 최종본이 발행됐다.", [ap] + heads[:3])


RECORD_WORK = {"records_0": ["보존 기준 점검과 보관 목록 결재", "이번 주 정리 결과 검토"], "records_1": ["원장·리포트 보관본 대조", "보관 상자 색인 다시 붙이기"],
               "records_2": ["그날만 쓰는 임시 자료 정리 목록 작성", "겹쳐 저장된 자료 찾아 표시"], "records_3": ["정기 간행물 자료 철하기", "지난 호 교정본 보관"]}


def records_routine(D):
    """기록연구팀은 하루 내내 기록보관소에서 자료를 관리한다 (실제 정리는 scripts/records.py 가 실행마다 한다)."""
    for x, works in RECORD_WORK.items():
        if x not in D.S:
            continue
        for k, m in enumerate((10 * 60 + 30 + D.r.randint(0, 40), 14 * 60 + 40 + D.r.randint(0, 50))):
            if D.free(x, m, m + 25):
                D.add(m, "work_start", x, "archive", works[k % len(works)], dur=25, tag="자료 관리")


MENUS = [  # 구내식당 세 코스 (한식 · 일품 · 샐러드). 날짜로 돌린다
    ["된장찌개 정식", "제육볶음 정식", "갈비탕", "김치찌개 정식", "비빔밥", "불고기 정식", "순두부찌개"],
    ["돈가스", "크림 파스타", "치킨 마요 덮밥", "카레라이스", "규동", "토마토 리조또", "짜장면"],
    ["닭가슴살 샐러드", "포케 볼", "연어 샐러드", "두부 샐러드", "그릭 요거트 볼", "리코타 샐러드", "곡물 샐러드"],
]


def hash_id(x):
    return sum(ord(ch) * (k + 1) for k, ch in enumerate(x))


def canteen_menu(D):
    """직원 복지: 구내식당은 매일 세 가지 코스를 낸다. 아침에 사내 공지로 알린다."""
    n = D.day.toordinal()
    D.menu = [MENUS[k][(n + k * 3) % len(MENUS[k])] for k in range(3)]
    D.notices.append({"t": at(D.day, 7 * 60), "cat": "식당", "title": f"[식당] 오늘 점심: {D.menu[0]}, {D.menu[1]}, {D.menu[2]}", "body": f"A 한식 {D.menu[0]} / B 일품 {D.menu[1]} / C 샐러드 {D.menu[2]}. 13F 구내식당에서 11:30부터 13:30까지. 저녁은 18:30부터 프라이빗 다이닝룸을 예약해 이용한다."})


def habit(s, x):
    """말버릇: speech 가 있는 사람은 그 버릇대로 말한다 (예: Miru는 대답을 '넵!', 질문·부탁은 '혹시...'로)."""
    if not s or not s.get("speech") or "넵" not in s["speech"]:
        return x
    if x.rstrip().endswith("?") and not x.startswith("혹시"):
        return "혹시... " + x
    for a in ("네, ", "네. ", "네 ", "알겠습니다"):
        if x.startswith(a):
            return "넵! " + x[len(a):].lstrip() if a != "알겠습니다" else "넵! " + x
    return x

SECRETARY = {"chairman": "chair_sec1", "vc": "vc_sec1", "lab_head": "lab_sec1", "audit_head": "audit_sec1",
             "cio": "vc_sec2", "ce": "vc_sec2", "qh": "vc_sec2", "hr_0": "vc_sec2"}


def pen(D, boss, m, what, routine=False):
    """윗사람 이름으로 나가는 공지를 누가 쓰나. 늘 나가는 공지는 비서가 쓴다. 서한은 말하기 좋아하는 사람이면 직접, 꼼꼼한 사람이면 비서의 초안을 고쳐서, 나머지는 비서에게 맡긴다."""
    S, sec = D.S, "chair_sec3" if boss == "chairman" else SECRETARY.get(boss)
    if sec not in S or not D.free(sec, m, m + 5) or (not routine and D.tr[boss]["E"] > .6):
        return S[boss]["title"]
    own = not routine and D.tr[boss]["C"] > .6
    D.dm(m, sec, boss, [(sec, f"{what} 초안 올립니다. 보시고 말씀 주십시오." if own else f"{what} 써 두었습니다. 이대로 올려도 될까요?"), (boss, "몇 군데 고쳤습니다. 고친 대로 올리세요." if own else "그대로 올리세요.")])
    return f"{S[sec]['title']} 초안, {S[boss]['title']} 수정" if own else S[sec]["title"]


def secretaries(D):
    """임원 보고는 비서를 통해 일정을 잡고 들어간다. 문의 방법은 사람마다 다르다:
    외향적인 사람은 직접 찾아가고, 꼼꼼한 사람은 메신저로 남기고, 나머지는 전화한다."""
    S, r = D.S, D.r
    done = set()
    for e in sorted(D.work, key=lambda x: x["t"]):
        boss, a = e.get("target"), e["actor"]
        if e["type"] != "report" or boss not in SECRETARY or (a, boss) in done or a not in S or S[a]["rank"] == "비서":
            continue
        done.add((a, boss))
        sec, m = SECRETARY[boss], evmod_min(e)
        ask = m - r.randint(18, 30)
        if ask < S.get(sec, {}).get("hours", [0])[0] + 5 or sec not in S:
            continue
        t = D.tr[a]
        how = "visit" if t["E"] > .62 else "messenger" if t["C"] > .55 else "phone"
        slot = f"{m // 60:02d}:{m % 60:02d}"
        if how == "visit" and D.free(a, ask, ask + 3) and D.free(sec, ask, ask + 3):
            D.add(ask, "consult", a, sec, f"{S[boss]['title']}님 보고 일정 여쭤보러 왔습니다.", dur=3,
                  dlg=[["A", f"{S[boss]['title']}님께 보고드릴 게 있는데요."], ["B", f"{slot}에 비어 있습니다. 그때 오세요."], ["A", "감사합니다."]])
        elif how == "messenger":
            D.memo(ask, a, sec, f"{S[boss]['title']}님 보고 일정 문의", f"{S[boss]['title']}님께 보고드릴 건이 있습니다. 가능한 시간을 알려 주시면 맞추겠습니다.")
            D.memo(ask + 4, sec, a, f"Re: {S[boss]['title']}님 보고 일정 문의", f"{slot}에 잡아 두었습니다. 5분 전에 비서실로 와 주세요.")
        elif D.free(a, ask, ask + 2):
            D.add(ask, "work_start", a, None, f"(전화) 비서실에 {S[boss]['title']}님 보고 일정 문의", dur=2, tag="통화 중")
            D.add(ask, "work_start", sec, None, f"(전화) {S[a]['title']} 보고 {slot}로 잡았습니다.", dur=2, tag="통화 중")
        else:
            continue
        wait = r.randint(3, 6)  # 정해진 시각보다 조금 일찍 와서 대기한다
        if D.free(a, m - wait, m):
            D.add(m - wait, "report_queue", a, boss, f"{S[boss]['title']}님 보고 대기 중입니다.", dur=wait)
        D.say(ask, "보고", f"{josa(S[a]['title'], '이', '가')} {S[boss]['title']} 보고를 앞두고 비서실에 {({'visit': '직접 찾아가', 'messenger': '메신저로', 'phone': '전화로'})[how]} 일정을 잡고 대기 후 들어갔다.", [a, sec, boss])


PROPOSALS = [  # 신종목발굴팀 후보군: 지금 분석 대상 종목에 없는 업종 (티커는 상장 거래소 기준)
    ("ASML", "ASML", "반도체 장비", "semi"), ("AVGO", "브로드컴", "통신 반도체·소프트웨어", "semi"), ("NFLX", "넷플릭스", "미디어 플랫폼", "bigtech"),
    ("JPM", "JP모건", "금융", None), ("UNH", "유나이티드헬스", "헬스케어 서비스", "health"), ("V", "비자", "결제 네트워크", None),
    ("ORCL", "오라클", "클라우드 데이터베이스", "bigtech"), ("NVO", "노보 노디스크", "비만·당뇨 치료제", "health")]


def hr_review(D):
    """HR(CPO)의 자율 인사: 매주 금요일 상태를 보고 자리 재배치, 업무 조정, 사수 배정을 정한다.
    조직 문화와 관련된 큰 결정은 연구소(심리·정치·지리학, 경영학 연구실)와 먼저 협의한다."""
    if D.wd != 4:
        return
    S, A, st = D.S, D.A, D.st
    acts = []
    for k, v in st["rel"].items():
        a, b = k.split("|")
        if v["riv"] >= 80 and v["aff"] <= 32 and S[a]["dept"] == S[b]["dept"]:
            v["riv"] = round(v["riv"] - 15, 1)
            acts.append(("자리 재배치", f"{S[a]['title']}와 {S[b]['title']}의 갈등이 깊어 같이 하는 일을 줄이고, 자리를 옮길지 이번 인사에서 본다.", [a, b]))
        if len(acts) >= 2:
            break
    tired = sorted((i for i in A if A[i]["stress"] > .62 and not S[i].get("branch")), key=lambda i: -A[i]["stress"])[:3]
    for i in tired:
        A[i]["stress"] = round(A[i]["stress"] - .18, 3)
        A[i]["mood"] = min(1, A[i]["mood"] + .05)
        acts.append(("업무 조정", f"{S[i]['title']}의 업무 부담이 커 이번 주 낮 심층 분석 배정을 줄였다.", [i]))
    weak = sorted((i for i in A if A[i]["no"] >= 6 and A[i]["no"] > A[i]["ok"] * 0.6 and S[i]["rel"]["mentor"]), key=lambda i: -A[i]["no"])[:2]
    for i in weak:
        m = S[i]["rel"]["mentor"]
        D.soc.bump(st, i, m, aff=3, why="HR 사수 면담 배정", day=D.day)
        acts.append(("사수 면담", f"{josa(S[i]['title'], '은', '는')} 반려가 잦아 {josa(S[m]['title'], '과', '와')} 주 1회 면담을 잡았다.", [i, m]))
    # 해외 순환 근무: 고생한 사람을 지사로 보내 쉬어 가며 일하게 하고, 그 자리는 지사 직원이 와서 본사를 겪는다. 누구를 어디로 보낼지는 CPO가 정한다
    rot = st.setdefault("rotations", [])
    nxt = D.day + dt.timedelta(days=3)  # 다음 월요일부터 2주
    busy = {t["who"] for t in rot if t["to"] >= D.day.isoformat()} | {t["with"] for t in rot if t["to"] >= D.day.isoformat()}
    if not any(t["to"] >= nxt.isoformat() for t in rot):
        pool = sorted((i for i in A if not S[i].get("branch") and i not in busy and S[i]["rank"] in ("애널리스트", "리서치 어시스턴트", "매니저", "연구원", "선임연구원") and not S[i].get("nights")
                       and A[i]["rep"] >= 55 and S[i]["joined"] < "2026-12"), key=lambda i: -(A[i]["stress"] * 60 + A[i]["ok"] * 1.5 + A[i]["rep"] * .2))
        hosts = [j for j in S if S[j].get("branch") and S[j]["rank"] == "현지 애널리스트" and j not in busy]
        if pool and hosts:
            i = pool[0]
            j = hosts[sum(map(ord, i + D.day.isoformat())) % len(hosts)]
            city = S[j]["title"].split(" ")[0]
            rot.append({"who": i, "with": j, "branch": S[j]["branch"], "city": city, "from": nxt.isoformat(), "to": (nxt + dt.timedelta(days=11)).isoformat(), "decided": D.day.isoformat()})
            A[i]["stress"] = round(max(0, A[i]["stress"] - .2), 3)
            A[i]["mood"] = min(1, A[i]["mood"] + .12)
            D.memo(14 * 60 + 34, "hr_0", i, f"{city} 지사 순환 근무", f"그동안 애쓴 것을 압니다. {nxt.month}월 {nxt.day}일부터 2주 동안 {city} 지사에서 일해 주세요. 그쪽 {S[j]['title']}가 그 기간 본사로 옵니다. 쉬어 가며 일하고, 현지에서 본 것을 돌아와 나눠 주세요.", cc=[S[i]["rel"]["mentor"]] if S[i]["rel"]["mentor"] else [])
            D.memo(14 * 60 + 41, i, "hr_0", f"Re: {city} 지사 순환 근무", habit(S[i], "감사합니다. 인수인계는 이번 주 안에 마치겠습니다."))
            acts.append(("해외 순환 근무", f"{josa(S[i]['title'], '을', '를')} {nxt.month}월 {nxt.day}일부터 2주 동안 {city} 지사로 보내고, {S[j]['title']}가 그 기간 본사에서 일한다.", [i, j]))
    if not acts:
        return
    big = any(k == "자리 재배치" for k, *_ in acts)
    if big and D.free("hr_0", 14 * 60, 14 * 60 + 25):
        att = [x for x in ("hr_3", "hr_4", "lab_7", "lab_3") if D.free(x, 14 * 60, 14 * 60 + 25)]
        if att:
            D.add(14 * 60, "meeting", "hr_0", "edu_room", "갈등 배치 문제, 연구소 의견부터 듣겠습니다.", dur=25, with_=att, title="HR·연구소 조직 협의", kind="수시",
                  dlg=[["A", "갈등 배치 문제, 연구소 의견부터 듣겠습니다."], [str(min(2, len(att) - 1)), "협업 빈도를 줄이면 경쟁이 성과로 갑니다."], ["A", "그 방향으로 정리하겠습니다."]])
    for kind, text, who in acts:
        D.say(14 * 60 + 30, "인사", f"[CPO 결정] {kind}: {text}", ["hr_0"] + who)
    D.notices.append({"t": at(D.day, 14 * 60 + 40), "cat": "인사", "title": f"[인사] 이번 주 CPO 인사 조정 {len(acts)}건", "body": " / ".join(f"{k}: {t}" for k, t, _ in acts)})
    st.setdefault("hr_actions", []).extend({"date": D.day.isoformat(), "kind": k, "text": t} for k, t, _ in acts)


def weekend_plan(D):
    """금요일에 HR이 주말 근무자를 정한다. 장은 쉬어도 이슈는 생기니, 이번 주에 크게 움직인 종목의 팀과 거시, 그리고 층마다·지사마다 한 명의 당직(duty.py)이 나온다.
    토요일은 이슈 팀 전원, 일요일은 그 팀의 수석만. 당직은 이틀을 나눠 선다. 나머지는 쉰다. 에이전트도 나온 사람만 돈다(agents.todo)."""
    if D.wd != 4:
        return
    S, st, k = D.S, D.st, D.day.toordinal() // 7
    chg = D.mk.get("chg") or {}
    hot = sorted((s for s in D.soc.stocks if s["ticker"] in chg), key=lambda s: -abs(chg[s["ticker"]]))[:2 if sum(b["kind"] == "주말" for b in st.get("board_hr", []) + st.get("wishes", [])) >= 3 else 3]  # 주말 근무가 힘들다는 말이 쌓이면 한 팀을 덜 부른다
    why, sun = {}, []
    for s in hot:
        for n, i in enumerate(x for a in s["team"] for x in (a, a + "_ra") if x in S and not S[x].get("away")):
            why[i] = f"{josa(s['name'], '이', '가')} 이번 주 마지막 거래일에 {chg[s['ticker']]:+.1f}% 움직였다"
            if n == 0:
                sun.append(i)
    mac = [i for i in sorted(S) if S[i]["room"] in ("macro_desk", "oil_desk") and not i.endswith("_ra") and S[i]["rank"] != "과장"]
    for i in (mac[k % len(mac)], mac[(k + 5) % len(mac)]) if mac else ():
        why[i] = "주말 사이의 금리·유가·환율 소식을 본다"
    sat, sund = D.day + dt.timedelta(days=1), D.day + dt.timedelta(days=2)
    team, taken = sorted(why), set(why)
    d1, d2 = watch_.pick(D, sat.isoformat(), taken), watch_.pick(D, sund.isoformat(), taken)
    duty = [*d1, *d2]
    why.update({**d1, **d2})
    st["weekend"] = {"days": {sat.isoformat(): sorted([*team, *d1]), sund.isoformat(): sorted({*sun, *mac[k % len(mac):k % len(mac) + 1], *d2})}, "why": why, "floors": True, "decided": D.day.isoformat()}
    teams = ", ".join(f"{s['name']} 팀({chg[s['ticker']]:+.1f}%)" for s in hot) or "이슈 종목 없음"
    D.memo(15 * 60 + 5, "hr_3", "hr_0", "주말 근무 편성안", f"이번 주에 크게 움직인 {teams}과 거시 2명, 층과 지사마다 하루 한 명씩 당직 {len(duty)}명으로 잡았습니다. 토요일 {len(team) + len(d1)}명, 일요일 {len(st['weekend']['days'][sund.isoformat()])}명이고 나머지는 쉽니다.")
    D.add(15 * 60 + 12, "approve", "hr_0", "hr_3", "비는 층이 없고, 당직도 하루씩만 서네요. 그대로 합시다.", dur=1)
    D.say(15 * 60 + 14, "인사", f"[CPO 결정] 주말 근무: 토요일 {len(team) + len(d1)}명, 일요일 {len(st['weekend']['days'][sund.isoformat()])}명. {teams}, 거시, 당직.", ["hr_0", "hr_3"] + sun)
    D.notices.append({"t": at(D.day, 15 * 60 + 20), "cat": "인사", "title": f"[인사] 이번 주말 근무 {len(why)}명", "table": weekend_table(D),
                      "body": f"장은 쉬지만 이슈는 이어진다. {teams}, 거시가 나오고, 층마다 지사마다 한 명이 당직을 선다. 이슈 팀은 09:10부터 11시 무렵까지, 당직은 18:00까지다(해외 지사는 현지 시각). 당직은 적게 선 사람부터 돌아가며 한 사람이 하루만 선다. 표에 없는 사람은 쉰다. 사정이 있으면 오늘 퇴근 전에 조직·배치 담당에게 알려 달라."})
    weekend_tell(D, why, sat.isoformat(), sund.isoformat())


def weekend_table(D):
    """주말 근무자 명단 표: 날마다, 팀마다 누가 나오는지."""
    S, W, rows = D.S, D.st["weekend"], []
    for day, who in sorted(W["days"].items()):
        lab, team = f"{int(day[5:7])}.{int(day[8:])} {'월화수목금토일'[dt.date.fromisoformat(day).weekday()]}", {}
        for i in who:
            s = next((s for s in D.soc.stocks if s["ticker"] in S[i]["cover"]), None) if i in S else None
            if i in S:
                team.setdefault(("당직 · 해외" if S[i].get("branch") else "당직 · 연구소" if S[i]["dept"] == "연구소" else "당직 · 본사") if watch_.is_duty(W["why"][i]) else f"{s['name']} 팀" if s else "거시", []).append(i)
        for k in sorted(team, key=lambda k: (k.startswith("당직"), k == "거시", k)):
            rows.append([lab, k, ", ".join(S[i]["title"].removeprefix(k.removesuffix("팀")).replace("리서치 어시스턴트", "RA").replace("담당 애널리스트", "담당").strip() for i in sorted(team[k], key=lambda i: (i.endswith("_ra"), not i.endswith("_sr"), not i.endswith(("_fin", "_fin_ra")))))])
    return {"head": ["날", "팀", "나오는 사람"], "rows": rows}


def weekend_tell(D, why, sat, sund):
    """명단이 나오면 HR이 한 사람씩 쪽지로 알리고, 팀의 수석에게는 자리로 가서 직접 말한다."""
    S, r, days, me = D.S, D.r, D.st["weekend"]["days"], "hr_3"
    if me not in S:
        return
    YES = ["확인했습니다. 시간 맞춰 나가겠습니다.", "네, 알겠습니다. 월요일 보고에 쓸 것까지 챙겨 보겠습니다.", "나가겠습니다. 볼 자료를 미리 내려받아 두겠습니다.", "확인했습니다. 일요일 점심 약속은 그대로 지킬 수 있겠네요.", "네. 끝나는 대로 당직에게 넘기고 들어가겠습니다."]
    for k, i in enumerate(x for x in sorted(why) if x != me):
        when = "토요일과 일요일" if i in days[sund] and i in days[sat] else "일요일" if i in days[sund] else "토요일"
        on = watch_.is_duty(why[i])
        D.memo(15 * 60 + 22 + k // 2, me, i, "주말 근무 안내", f"{when} {'현지 시각 ' if S[i].get('branch') else ''}09:10까지 나와 주세요. " + ("이번 주말 당직 차례입니다. 18:00까지 자리를 지키며 생기는 일을 먼저 봐 주시면 됩니다." if on else f"11시 무렵이면 끝납니다. 모신 까닭은 이렇습니다. {why[i]}.") + " 사정이 있으면 오늘 퇴근 전에 말씀해 주세요. 바꿀 사람을 찾겠습니다.", cc=["hr_0"] if k == 0 else [])
        if r.random() < .6:
            D.memo(15 * 60 + 30 + r.randint(0, 110), i, me, "Re: 주말 근무 안내", r.choice([x for x in YES if "일요일" not in x] if i in days[sund] else YES))
    for i in [i for i in days[sund] if i in days[sat] and i in S and i != me and (S[i]["cover"] or S[i]["room"] in ("macro_desk", "oil_desk"))]:  # 이틀 다 나오는 사람에게는 말로도 전한다
        m = next((m for m in range(15 * 60 + 40, 18 * 60, 4) if D.free(me, m, m + 3) and D.free(i, m, m + 3)), None)
        if m:
            D.add(m, "consult", me, i, "주말 근무 때문에 직접 왔습니다.", dur=3, tag="주말 근무 안내",
                  dlg=[["A", "쪽지 보셨죠? 이틀 다 부탁드리게 돼서 직접 말씀드리러 왔어요."], ["B", r.choice(["네, 봤습니다. 움직임이 컸으니 나와 봐야죠.", "봤어요. 일요일은 짧게 끝나는 거 맞죠?", "안 그래도 궁금해서 나오려고 했습니다."])],
                       ["A", "일요일은 확인할 것만 보고 들어가시면 됩니다. 힘드시면 지금 말씀하셔도 돼요."], ["B", r.choice(["괜찮습니다. 월요일 아침 보고에 바로 쓰겠습니다.", "할 만합니다. 대신 다음 주는 쉬겠습니다.", "괜찮아요. 팀원들은 토요일만 나오게 해 주세요."])]])
    D.say(15 * 60 + 34, "인사", f"조직·배치 담당이 주말 근무자 {len(why)}명에게 한 사람씩 쪽지를 보내고, 이틀 다 나오는 사람에게는 자리로 찾아가 알렸다.", [me])


def day_docs(iso):
    """그날 쓰거나 발행한 리포트와 진행 중인 문서."""
    docs = [x for x in (read_json(p) for d in ("daily", "quant", "trends", "notes", "research", "industry", "_flow", "_held") for p in sorted((DATA / "reports" / d).glob("*.json"))) if x]
    return [x for x in docs if x.get("date") == iso or any((z.get("at") or "")[:10] == iso for z in x.get("steps") or x.get("approval") or [])]


def weekend_off(D):
    """주말에 편성되지 않은 본사 사람은 쉰다. 아침판 결재에 걸린 사람은 그 일만 하고 들어간다."""
    if D.wd < 5:
        return
    iso = D.day.isoformat()
    crew = set((D.st.get("weekend") or {}).get("days", {}).get(iso, []))
    sign = {z["who"] for x in day_docs(iso) for z in x.get("steps") or x.get("approval") or [] if (z.get("at") or "")[:10] == iso}
    for i, s in D.S.items():
        if i not in crew and not s.get("branch"):
            D.mark([i], 9 * 60 + 30 if i in sign else 0, 1439)


def weekly_review(D):
    """금요일 오후: 한 주의 예측 가운데 크게 빗나간 것부터 본다."""
    if D.wd != 4 or not {"qh", "quant_1", "ta_0"} <= set(D.S):
        return
    m = next((m for m in (17 * 60 + 5, 16 * 60 + 40, 17 * 60 + 30) if D.free("qh", m, m + 30)), None)
    if m is None:
        return
    att = [i for i in ["quant_1", "ta_0"] + [s["senior"] for s in D.r.sample(D.soc.stocks, 3)] if i in D.S and D.free(i, m, m + 30)]
    if len(att) > 1:
        D.add(m, "meeting", "qh", "score_room", "오차가 큰 사례부터 봅시다.", dur=30, with_=att, title="주간 오차 분석 회의")


def weekend_work(D):
    """주말에 나온 사람의 일. 맡은 이슈를 자료에서 다시 보고 월요일에 쓸 것을 당직에게 넘긴다."""
    import council
    S, day = D.S, D.day.isoformat()
    if D.wd < 5:
        return
    W = D.st.get("weekend") or {}
    who = [i for i in W.get("days", {}).get(day, []) if i in S and not S[i].get("branch")]
    if not who:
        return
    duty = next((i for i in who if i.startswith("comp_")), who[0])
    got = 0
    hr_ = next((i for i in who if i.startswith("hr_")), None)
    if hr_:  # 당직 HR이 아침에 한 번 더 알리고, 다 나왔는지 본다
        D.dm(8 * 60 + 10, hr_, None, [(hr_, f"오늘 근무하시는 {len(who)}분, 09:10까지 자리에서 뵙겠습니다. 1층 정문은 열어 두었습니다."), (next(i for i in who if i != hr_), "네, 가는 길입니다.")], ch=f"grp:주말 근무-{day}", members=who)
        D.say(9 * 60 + 18, "근무", f"[출근 확인] {S[hr_]['title']}이 자리를 돌아 주말 근무자 {len(who)}명이 모두 나온 것을 확인했다.", [hr_])
        if "hr_0" in S:
            D.memo(9 * 60 + 20, hr_, "hr_0", "주말 근무 출근 확인", f"{len(who)}명 모두 나왔습니다. 11시 무렵 정리하고 당직만 남겠습니다.")
    for k, i in enumerate(who):
        m = 9 * 60 + 10 + (k % 6) * 4
        if watch_.is_duty(W["why"].get(i)) and W.get("floors") and "(" in W["why"][i]:  # 층 당직의 하루는 duty.work 가 짠다
            continue
        j = None if watch_.is_duty(W["why"].get(i)) else council.judge(D, i, set())
        D.add(m, "work_start", i, None, j["why"] if j else "당직 점검표를 돌립니다. 밤사이 들어온 소식과 발행 예정 문서를 봅니다.", dur=110, tag="주말 근무")
        if j and i != duty:
            D.memo(m + 115, i, duty, f"주말 확인: {j.get('subj', S[i]['title'])}", f"{j['why']} {j['pos'] if isinstance(j['pos'], str) else j['pos'][0]} 월요일 아침 보고에 넣겠습니다.")
            got += 1
    D.say(11 * 60 + 30, "근무", f"[주말 근무] {len(who)}명이 나와 {got}건을 확인해 당직에게 넘겼다.", who[:6])


def scout_review(D):
    """신종목발굴팀: 매달 첫 수요일 후보를 올리고, 실무자 회의 → 간부회의 → HR 인력 검토를 거쳐 편입 의견을 정한다.
    실제 편입(원장·종목팀 신설)은 오너 승인 뒤 클라이언트팀 절차로 한다(my-company.md §3-1)."""
    if not (D.wd == 2 and D.day.day <= 7):
        return
    S, r = D.S, D.r
    covered = {s["ticker"] for s in D.soc.stocks}
    pool = [p for p in PROPOSALS if p[0] not in covered]
    if not pool:
        return
    picks = r.sample(pool, min(2, len(pool)))
    names = ", ".join(f"{n}({t})" for t, n, *_ in picks)
    m = 11 * 60 + 20
    if D.free("scout_0", m, m + 30):
        att = [x for x in ("scout_1", "head_semi", "head_bigtech", "head_health", "reg_0") if D.free(x, m, m + 30)]
        D.add(m, "meeting", "scout_0", "f3_meeting", f"이번 달 편입 후보는 {names}입니다.", dur=30, with_=att, title="신종목 후보 실무자 검토", kind="정기",
              dlg=[["A", "이번 달 편입 후보 두 곳입니다."], ["0", "기존 종목과 논지가 겹치는지 봤어요."], ["1", "데이터는 무료로 받을 수 있나요?"], ["A", "시세는 받을 수 있습니다."]])
    votes = {t: (D.A["cio"]["view"] + D.A["vc"]["view"]) / 2 + r.uniform(-.3, .3) for t, *_ in picks}
    hr_ok = sum(1 for s in S.values() if s["rank"] == "리서치 어시스턴트") > 40
    decided = [(t, n, sec, v) for (t, n, sec, _), v in ((p, votes[p[0]]) for p in picks)]
    for t, n, sec, v in decided:
        verdict = "편입 추천" if v > -0.05 and hr_ok else "보류"
        D.say(m + 40, "신종목", f"{n}({t}, {sec}) 후보: 실무자 회의와 간부회의, HR 인력 검토를 거쳐 '{verdict}' 의견. 실제 편입은 오너 승인 뒤 진행한다.", ["scout_0", "cio", "hr_0"])
        D.st.setdefault("scout", []).append({"date": D.day.isoformat(), "ticker": t, "name": n, "sector": sec, "verdict": verdict, "status": "오너 승인 대기" if verdict == "편입 추천" else "보류"})
    D.notices.append({"t": at(D.day, m + 45), "cat": "신종목", "title": "[신종목] 이번 달 편입 후보 검토 결과", "body": " / ".join(f"{n}({t}): {'편입 추천 (오너 승인 대기)' if v > -0.05 and hr_ok else '보류'}" for t, n, sec, v in decided)})


def dawn(day):
    """서울의 그날 새벽 6시 기온과 전날 같은 시각의 기온, 밤사이 온 눈·비 (수집한 날씨 자료). 없으면 None."""
    w = ((read_json(DATA / "raw" / "weather.json") or {}).get("cities") or {}).get("SEL") or {}
    at6 = {x: k for k, x in enumerate(w.get("time", []))}
    k, p = at6.get(f"{day.isoformat()}T06:00"), at6.get(f"{(day - dt.timedelta(days=1)).isoformat()}T06:00")
    if k is None or p is None:
        return None
    night = [c for c, mm in zip(w["weather_code"][max(0, k - 7):k + 1], w["precipitation"][max(0, k - 7):k + 1]) if mm > 0]
    return {"temp": round(w["temperature_2m"][k]), "prev": round(w["temperature_2m"][p]), "snow": any(70 <= c < 80 or c in (85, 86) for c in night), "rain": any(50 <= c < 70 or 80 <= c < 83 for c in night)}


def frozen_inputs(D, cut=None):
    """그날의 바깥 소식(실제 수집 자료)은 미국 장 마감 뒤(06:30) 첫 실행 때 고정한다. 어젯밤 종가로 아침을 연다. 같은 날 다시 돌려도 이미 공개한 과거가 바뀌지 않게 하기 위해서다.
    shortcut: 낮에 새로 들어온 종가·보도는 다음 날 아침 소식으로 반영된다. 장중 수시 반영은 아직 없다."""
    p = ROOT / "inputs" / f"{D.day.isoformat()}.json"
    f = read_json(p)
    if f:
        D.items = f["items"]
        for it, owners in zip(D.items, f["owners"]):
            for o in owners:
                D.know.setdefault(o, set()).add(it["id"])
        D.mk.update({k: f[k] for k in ("chg", "macro") if k in f})
        D.mk["wx"] = f.get("wx")
        D.st["seen"] = {**D.st.get("seen", {}), **f.get("seen", {})}
        D.mk["briefing_frozen"] = f.get("briefing")
        return
    news_items(D)
    D.mk["wx"] = dawn(D.day)
    owners = [[o for o, ks in D.know.items() if it["id"] in ks] for it in D.items]
    briefing(D)
    if cut is None or cut >= 6 * 60 + 30:
        write_json(p, {"items": D.items, "owners": owners, "chg": D.mk.get("chg", {}), "macro": D.mk.get("macro", {}),
                   "seen": D.st.get("seen", {}), "briefing": D.mk.get("briefing"), "wx": D.mk["wx"]})
    D.mk["briefing_frozen"] = D.mk.get("briefing")
    D.E, D.notices, D.busy = [], [], {}  # 브리핑 내용만 고정하고, 게시 장면은 아래 일과에서 한 번만 만든다
    for it in D.items:
        it["reach"] = 0


def simulate(day, roster, stocks, cut=None):
    """day 하루를 시뮬레이션한다. (이벤트 목록, 하루 기록)을 돌려준다.

    - 끝난 날(cut=None): 하루 전체를 기록하고, 그날 저녁의 상태(관계·평판·기분)를 확정한다.
    - 진행 중인 날(cut=지금 분): 지금까지 일어난 일만 기록·공개한다. 상태는 하루가 끝난 뒤에만 확정한다.
      직원의 결정은 전날 상태와 그날 아침 고정한 소식에서 나오므로, 나중에 다시 돌려도 이미 공개한 과거는 그대로다.
    """
    roster = people.roster_at(roster, day)
    soc = Society(roster, stocks)
    p_state = ROOT / "state.json"
    st0 = read_json(p_state)
    iso = day.isoformat()
    if st0 and st0["through"] and st0["through"] >= iso:  # 이미 끝난 날
        rec = read_json(ROOT / "days" / f"{iso}.json")
        if rec and "events" not in rec:  # 기록연구팀이 겹친 이벤트를 data/events 로 정리했다
            rec["events"] = (read_json(DATA / "events" / f"{iso}.json") or {}).get("demo", [])
        return (rec or {}).get("events", []), rec
    base = soc.ensure(people.reseat(st0, day)) if st0 else soc.fresh()
    import copy
    st = copy.deepcopy(base)
    D = Day(soc, st, day, {})
    D.cut = cut
    frozen_inputs(D, cut)
    morning(D)
    base_ev = evmod.demo_day(day, D)
    D.work = base_ev
    for e in base_ev:  # 업무 일정이 잡힌 시간에는 다른 약속을 잡지 않는다
        D.mark([e["actor"]] + e.get("with_", []) + ([e["target"]] if e.get("target") in soc.S else []), evmod_min(e), evmod_min(e) + e.get("dur", 3))
    watch_.fill(D)
    weekend_work(D)
    watch_.work(D)
    watch_.ring(D)
    weekend_off(D)
    attend.step(D)
    if D.wd == 5:  # 토요일: 나온 사람들끼리 일하고 쉰다
        branches(D)
        report_line(D)
        socials(D)
        rest(D)
    if D.wd < 5:
        meetings(D)
        chains(D)
        branches(D)
        canteen_menu(D)
        report_line(D)
        records_routine(D)
        exec_people(D)
        hires(D)
        hr.arrivals(D)
        hr.listen(D)
        hr.retune(D)
        hr.review(D)
        intake(D)
        inquiries(D)
        facility(D)
        garden.build(D)
        works.step(D)
        altdesk(D)
        industry_work(D)
        teamwork(D)
        counsel(D)
        lab_hr(D)
        material(D)
        requests(D)
        rulebook.step(D)
        tf.step(D, room_busy)
        reform.step(D)
        orgnews.step(D)
        learn.review(D)
        learn.monthly(D, room_busy)
        party.step(D)
        miru(D)
        habits.daily(D)
        socials(D)
        rest(D)
        secretaries(D)
        hr_review(D)
        weekend_plan(D)
        weekly_review(D)
        goal.step(D)
        hr.friday(D)
        scout_review(D)
        briefing(D)
        training_and_notices(D)
        gossip(D)
        board(D)
        friction(D)
        rivalry(D)
        attend.overtime(D)
        works.away(D)  # 공사하는 방의 사람들은 빌린 방에서 일한다
    import night
    night.run(D)
    newyear(D)
    if D.wd < 5:
        occasions(D)
    aw = awards(D)
    moved = []
    for k, v in st["rel"].items():
        b = base["rel"].get(k, {"aff": v["aff"], "riv": v["riv"]})
        if abs(v["aff"] - b["aff"]) >= 5 or abs(v["riv"] - b["riv"]) >= 4:
            moved.append({"pair": k.split("|"), "aff": v["aff"], "riv": v["riv"], "d_aff": round(v["aff"] - b["aff"], 1), "d_riv": round(v["riv"] - b["riv"], 1), "why": (v.get("last") or [None, ""])[1]})
    moved.sort(key=lambda x: -(abs(x["d_aff"]) + abs(x["d_riv"])))
    for e in D.E:
        if "with_" in e:
            e["with_"] = [x for x in e["with_"] if x in soc.S]
    for n_ in D.notices:  # 공지에 달리는 직원들의 공감과 댓글
        if "likes" not in n_:
            r2 = rng("notice", iso, n_["title"])
            n_["likes"] = r2.randint(*{"식당": (30, 70), "포상": (70, 140), "인사": (20, 60), "HR": (25, 60), "교육": (8, 24)}.get(n_["cat"], (5, 30)))
    council.apply(D, base_ev + D.E, D.meetings)  # 회의마다 실제 자료로 판단과 이유가 오가는 대본
    work.save(D, cut)
    past = (lambda x: x["t"][11:16] <= f"{cut // 60:02d}:{cut % 60:02d}") if cut is not None else (lambda x: True)
    events = sorted((e for e in base_ev + D.E if past(e)), key=lambda e: e["t"])
    pick = lambda xs: sorted((x for x in xs if past(x)), key=lambda x: x["t"])
    own = {t for d in D.ai.values() for t in [d.get("meeting_line"), (d.get("dm") or {}).get("text"), *(x for _, x in (d.get("dm") or {}).get("lines") or []), *(x for c in d.get("chats", []) for _, x in c["lines"]), d.get("meeting_why")] if t} | {x for e in events if e.get("v") == 2 for _, x in e["dlg"]}
    own |= {x for p in D.products for x in (p["claim"], p["why"], p["flip"], p["word"])}  # 산출물의 문장은 사실이라 말투를 입히지 않는다
    events, D.msgs = voice.dress(events, D.msgs, soc.S, own, iso)  # 대본에서 나온 말에 사람마다 다른 말투를 입힌다
    events, D.msgs = voice.level(events, D.msgs)  # 한 사람이 존댓말과 글말을 섞지 않게 말끝을 맞춘다
    rec = {"date": iso, "label": "사내 시뮬레이션 (규칙 기반 에이전트). 시장 수치는 실제 수집 자료", "live": cut is not None,
           "as_of": f"{cut // 60:02d}:{cut % 60:02d}" if cut is not None else "24:00",
           "log": pick(D.log), "messenger": pick(D.msgs), "board": pick(D.board), "board_due": [p for p in D.board if not past(p)], "meetings": pick(D.meetings),
           "notices": pick(D.notices), "trainings": pick(D.trainings), "briefing": D.mk.get("briefing"),
           "items": D.items, "relations": moved[:24] if cut is None else [], "awards": aw if aw and past({"t": iso + "T16:00"}) else None,
           "dissent": D.mk.get("dissent"), "events": events,
           "ai": {"decided": len(D.ai), "used": D.ai_used, "by": "Claude Code agents" if D.ai else None},
           "intents": {i: d["intent"] for i, d in D.ai.items() if d.get("intent")}}
    began = lambda m: m.get("th", m["t"])  # 대화가 시작된 시각. 시작한 대화는 답장까지 끝을 본다
    rec["pending"] = [m for m in D.msgs if not past(m) and past({"t": began(m)})]
    # 오늘 중간에 에이전트 결정이 (몇 번이든) 새로 들어와도, 이미 공개한 과거는 그대로 두고 그 뒤부터 새 결정을 따른다
    old = read_json(ROOT / "days" / f"{iso}.json")
    import agents
    dec = agents.load(day)
    if old and old.get("live"):
        t0 = f"{iso}T{old['as_of']}"
        out_ = lambda t: t[:16] <= t0  # 이미 공개했나. 분까지만 견준다: 시간대 꼬리까지 견주면 바로 그 분의 글이 다음 계산에서 사라진다
        for k in ("log", "messenger", "board", "meetings", "notices", "trainings", "events"):
            rec[k] = sorted([x for x in old.get(k, []) if out_(x["t"])] + [x for x in rec[k] if not out_(x["t"])], key=lambda x: x["t"])
        # 이미 시작한 대화의 남은 답장은 이어서 내보내고, 새 일정에서 앞부분이 이미 지나간 대화는 토막이 되므로 뺀다
        flow_on = old.get("pending", []) + [m for m in D.msgs if not out_(m["t"]) and not out_(began(m))]
        rec["messenger"] = sorted([m for m in old["messenger"] if out_(m["t"])] + [m for m in flow_on if past(m)], key=lambda x: x["t"])
        rec["pending"] = [m for m in flow_on if not past(m) and past({"t": began(m)})]
        for n_ in rec["notices"]:  # 표 없이 먼저 나간 명단 공지에는 같은 공지의 표를 붙인다
            new = next((x for x in D.notices if x["title"] == n_["title"] and x.get("table")), None)
            if new and not n_.get("table"):
                n_.update(table=new["table"], body=new["body"])
        for k in TWICE:
            rec[k] = once(k, rec[k])  # 일정을 다시 짜면서 같은 일이 다른 시각에 또 잡힌 것을 뺀다
        mend(rec, D.ai)
        again(rec["events"], iso, t0, cut, [e for e in base_ev + D.E if e["type"] in ("report", "approve") and not past(e)])
        council.apply(D, rec["events"], rec["meetings"])  # 앞서 공개한 회의 가운데 판단 없이 요약만 있던 것도 대본을 채운다
        events = rec["events"]
    council.own_voice(rec["events"], soc.S)
    remarks.said(D, rec["board"])
    remarks.apply(D, rec["notices"], iso)  # 글에 맞는 댓글을 성격에 맞는 사람이 단다
    if dec:
        rec["ai"]["from"] = (old or {}).get("ai", {}).get("from") or dec["decided_at"]
        rec["ai"]["last"] = dec["decided_at"]
    write_json(ROOT / "days" / f"{iso}.json", rec)
    if cut is None:
        st["board_tail"] = (st.get("board_tail", []) + D.board)[-60:]
        st["through"] = iso
        write_json(p_state, people.reseat(st, day + dt.timedelta(days=1)))  # 내일 자리를 옮기는 사람의 기분과 관계는 사람을 따라간다
    return events, rec


TWICE = ("log", "messenger", "board", "meetings", "notices", "trainings", "events")


def once(k, L):
    """하루에 같은 일은 한 번만 적는다. L 은 시각순이고, 먼저 있었던 것을 남긴다."""
    seen, out = set(), []
    for x in L:
        if k == "log":
            key = ("갈등", *sorted(x.get("who", []))) if x.get("cat") == "갈등" else x["text"]
        elif k == "messenger":
            key = (x["ch"], x["from"], x["text"]) if len(x["text"]) > 14 else None  # "네, 확인했습니다" 같은 짧은 말은 여러 번 할 수 있다
        elif k == "events":
            key = (x["type"], x["actor"], x.get("target"), x["text"]) if x["type"] in ("coffee", "lunch", "dinner", "rest", "praise", "reprimand", "consult") else None
        elif k == "meetings":
            key = (x["title"], x["chair"])
        else:
            key = x["title"]
        if key is None or key not in seen:
            seen.add(key)
            out.append(x)
    return out


def heal(events, uni):
    """회의의 제목과 내용을 맞춘다. 종목 회의인데 그 종목 말이 없으면 녹화를 두지 않고, 과의 다른 종목부터 정했으면 과의 회의로 적는다.
    결정 문장이 중간에서 끊겼으면 그 회의에서 실제로 한 말로 되돌린다. 돌려주는 것: 고친 건수."""
    import council
    desk, dept, n = {s["name"]: s["desk"] for s in uni["stocks"] + uni.get("removed", [])}, {d["id"]: d["name"] for d in uni["desks"]}, 0
    for e in events:
        m = e["type"] == "meeting" and e.get("dlg") and re.match(r"(.+?) (심층 분석|긴급 점검 회의.*)$", e.get("title") or "")
        before = (e.get("title"), str(e.get("dlg")))
        if e["type"] == "meeting" and e.get("dlg"):
            said = [x for _, x in e["dlg"] if "첫째, " not in x]
            for d in e["dlg"]:
                if "첫째, " in d[1]:
                    a, _, b = d[1].partition("첫째, ")
                    parts = [x.strip() for x in re.split(r"둘째, ", b)]
                    whole = [next((council.polite(s) for s in said if len(x) > 12 and s[:12] == x[:12]), x) for x in parts]
                    d[1] = a + "첫째, " + " 둘째, ".join(x.rstrip(" .") + "." if x.rstrip(" .")[-1:] not in "?!…" else x.rstrip(" .") for x in whole)
        if m and m[1] in desk:
            say = [x for _, x in e["dlg"]]
            first = next((x for x in say if "첫째, " in x), "").split("둘째, ")[0]
            if sum(m[1] in x for x in say) < 2 and not (first and m[1] in first):
                e["dlg"], e["text"] = [], e["title"]
            elif m[2] == "심층 분석" and first and min((k for k in desk if k in first), key=first.index, default="") != m[1]:  # 맨 먼저 나온 종목이 이 회의의 종목이 아니다
                e["title"] = f"{dept[desk[m[1]]]}과 의견 회의"
        n += before != (e.get("title"), str(e.get("dlg")))
    return n


def again(E, iso, t0, cut=None, plan=()):
    """반려된 보고는 그날 안에 고쳐서 다시 올린다. 일정을 다시 짜면서 재보고가 빠진 것만 챙긴다: 오늘 일정(plan)에 아직 남아 있으면 그때를 기다린다.
    지금(cut)까지의 일만 넣는다. 재보고를 마친 뒤 오 분 뒤에 결재가 난다. 저녁이 다 됐으면 넣지 않는다 (다음 날의 일)."""
    mm = lambda t: int(t[11:13]) * 60 + int(t[14:16])
    at_ = lambda m: f"{iso}T{m // 60:02d}:{m % 60:02d}+09:00"
    end, now = min(17 * 60 + 40, cut if cut is not None else 1439), mm(t0) + 1
    busy = lambda i, a, b: any(i in (e["actor"], e.get("target"), *(e.get("with") or e.get("with_") or [])) and mm(e["t"]) < b and mm(e["t"]) + (e.get("dur") or 1) > a for e in [*E, *plan])
    for r in [e for e in E if e["type"] == "reject"]:
        a, b, m0 = r["target"], r["actor"], mm(r["t"])
        if any(e["type"] == "approve" and e["actor"] == b and e.get("target") == a and mm(e["t"]) > m0 for e in [*E, *plan]):
            continue
        rep = next((e for e in E if e["type"] == "report" and e["actor"] == a and e.get("target") == b and mm(e["t"]) > m0), None)
        if not rep:
            m = next((m for m in range(max(m0 + 40, now), end + 1) if not busy(a, m, m + 7) and not busy(b, m, m + 7)), None)
            if m is None:
                continue
            rep = {"t": at_(m), "type": "report", "actor": a, "target": b, "text": "지적하신 대목을 고쳐 왔습니다.", "demo": True, "sim": True, "dur": 5, "dlg": [["A", "지적하신 대목을 고쳐 왔습니다."], ["B", "바뀐 곳만 봅시다."], ["A", "여기입니다. 근거를 바꿨습니다."]]}
            E.append(rep)
        m = max(mm(rep["t"]) + 5, now)
        if m <= (cut if cut is not None else 1439):
            E.append({"t": at_(m), "type": "approve", "actor": b, "target": a, "text": "확인했습니다. 이대로 올리세요.", "demo": True, "sim": True, "dur": 1, "dlg": [["A", "확인했습니다. 이대로 올리세요."]]})
    E.sort(key=lambda e: e["t"])


def mend(rec, ai):
    """글자 수에 잘려 끝나지 않은 말을 그 사람이 쓴 온전한 말로 되돌린다 (2027-01-01 이전에 48자에서 잘린 것)."""
    full = {}
    old = read_json(DATA / "agents" / "decide" / rec["date"] / "_full.json") or []  # 앞선 실행에서 쓴 말 (뒤의 결정에 덮여 지금 결정에는 없다)
    for t in old + [t for d in ai.values() for L in [(d.get("dm") or {}).get("lines") or [], *(c["lines"] for c in d.get("chats") or [])] for _, t in L]:
        if len(t) > 48:
            cut = t[:48].rstrip()
            full[cut[-16:]] = t[len(cut):]
    fix = lambda t: t.rstrip() + full[t.rstrip()[-16:]] if len(t) >= 40 and t.rstrip()[-16:] in full else t
    heal(rec["events"], read_json(COMPANY / "universe.json"))
    for m in rec["messenger"]:
        m["text"] = fix(m["text"])
    for e in rec["events"]:
        e["text"] = fix(e.get("text") or "")
        if e.get("dlg"):
            e["dlg"] = [[w, fix(t)] for w, t in e["dlg"]]


def evmod_min(e):
    return int(e["t"][11:13]) * 60 + int(e["t"][14:16])


def chats_of(d):
    """그날 에이전트들이 쓴 메신저 대화 (검사를 거쳐 합친 것만 읽는다: 깨진 결정 파일이 갱신을 멈추지 않게)."""
    import agents
    try:
        P = (agents.load(dt.date.fromisoformat(d)) or {}).get("people") or {}
    except ValueError:
        return []
    return [{**p, "id": i} for i, p in P.items() if (p.get("dm") or {}).get("lines") and p["dm"].get("to")]


def refill(msgs, said, live):
    """기록에서 한 마디가 빠진 대화를 에이전트가 쓴 원문(said: [(말 건 사람, 상대, lines)])으로 채운다. 앞뒤가 남아 있는 대화만 채우고, 진행 중인 날의 끝말은 아직 오지 않은 것이라 두고 본다."""
    from difflib import SequenceMatcher
    bare = lambda s: re.sub(r"\W", "", s)
    same = lambda a, b: SequenceMatcher(None, bare(a), bare(b)).ratio() > .6
    mm = lambda t: int(t[11:13]) * 60 + int(t[14:16])
    for a, b, lines in said:
        ch, at_ = "dm:" + key(a, b), {}
        L = [(a if w == "me" else b, x) for w, x in lines]
        for k, (w, x) in enumerate(L):
            m = next((m for m in msgs if m["ch"] == ch and m["from"] == w and m.get("kind") != "memo" and same(m["text"], x)), None)
            if m:
                at_[k] = m
        if not at_ or len(at_) == len(L) or len({m.get("th") for m in at_.values()}) > 1:
            continue
        for k, (w, x) in enumerate(L):
            pre, post = next((at_[q] for q in range(k - 1, -1, -1) if q in at_), None), next((at_[q] for q in range(k + 1, len(L)) if q in at_), None)
            if k in at_ or not pre or (live and not post):
                continue
            t = (mm(pre["t"]) + mm(post["t"])) // 2 if post else min(1439, mm(pre["t"]) + 2)
            at_[k] = {**pre, "t": f"{pre['t'][:11]}{t // 60:02d}:{t % 60:02d}{pre['t'][16:]}", "from": w, "to": b if w == a else a, "text": x}
            msgs.insert(next(q for q, m in enumerate(msgs) if m is pre) + 1, at_[k])
    return msgs


def backfill(roster, stocks, until):
    """상태가 없으면 START부터 하루씩 쌓는다."""
    st = read_json(ROOT / "state.json")
    d = dt.date.fromisoformat(st["through"]) + dt.timedelta(days=1) if st else START
    while d < until:
        simulate(d, roster, stocks)
        d += dt.timedelta(days=1)


def export(api, roster, stocks):
    """사이트용 요약: 직원별 상태와 평판, 가까운 사람·경쟁 상대, 최근 하루 기록."""
    soc = Society(roster, stocks)
    st = read_json(ROOT / "state.json")
    if not st:
        return
    people = {}
    for i in soc.S:
        A = st["agents"].get(i)
        if not A:
            continue
        mine = [(next(x for x in k.split("|") if x != i), v) for k, v in st["rel"].items() if i in k.split("|")]
        people[i] = {"mood": A["mood"], "stress": A["stress"], "rep": round(A["rep"], 1), "view": A["view"], "ok": A["ok"], "no": A["no"],
                     "skill": [[k, round(v * 100)] for k, v in sorted((A.get("skill") or {}).items(), key=lambda kv: -kv[1])[:4] if v >= .05], "praise": A["praise"], "shared": A["shared"], "bonus": st["bonus"].get(i, 0), **({} if soc.S[i].get("branch") else {"ot": A.get("ot", 0), "leave": attend.left(A, soc.S[i], int(st["through"][:4]) if st.get("through") else 2027)}),
                     "close": [{"id": j, "aff": v["aff"], "riv": v["riv"], "tie": tie(v["aff"], v["riv"]), "why": (v.get("last") or [None, ""])[1]} for j, v in sorted(mine, key=lambda x: -x[1]["aff"])[:5]],
                     "rivals": [{"id": j, "riv": v["riv"], "aff": v["aff"], "tie": tie(v["aff"], v["riv"]), "why": (v.get("last") or [None, ""])[1]} for j, v in sorted(mine, key=lambda x: -x[1]["riv"])[:3] if v["riv"] >= 25],
                     "reputation": reputation(soc, st, i), "traits": {k: round(v, 2) for k, v in soc.tr[i].items()}}
    days = sorted(p.stem for p in (ROOT / "days").glob("*.json"))[-30:]
    last = read_json(ROOT / "days" / f"{days[-1]}.json") if days else {}
    for i, t in (last.get("intents") or {}).items():  # 오늘 각자 스스로 정한 생각 (Claude 에이전트)
        if i in people:
            people[i]["intent"] = t
    H = read_json(ROOT / "ranks.json") or {}  # 저녁마다의 [파워, 평판, 스트레스]. 전일 대비 순위 변동에 쓴다
    H[st["through"]] = {i: [soc.S[i]["power"], people[i]["rep"], round(people[i]["stress"] * 100)] for i in people}
    H = {k: H[k] for k in sorted(H)[-14:]}
    write_json(ROOT / "ranks.json", H)
    prev = next((k for k in sorted(H, reverse=True) if k < st["through"]), None)
    write_json(api / "society" / "people.json", {"through": st["through"], "prev": prev and {"date": prev, "v": H[prev]}, "people": people, "awards": st["awards"][-12:], "ai": last.get("ai"),
                                                 "note": "성격·관계·평판은 사내 시뮬레이션의 상태이며 회사 판단의 가중에 들어간다. 퀀트 기준 예측에는 들어가지 않는다."})
    write_json(api / "society" / "index.json", days)
    for p in (ROOT / "interviews").glob("*.json"):  # 면접 녹화: 사내 공지에서 이용자가 재생한다
        write_json(api / "interviews" / p.name, read_json(p))
    told = set()
    SPAN = {"검토": 5, "협조": 3, "결재": 3, "수정": 5}
    for d in days:
        rec = read_json(ROOT / "days" / f"{d}.json")
        rec["board"] = [p for p in rec.get("board", []) if not (p["title"] in told or told.add(p["title"]))]  # 에이전트가 붙기 전 대본이 같은 글을 되풀이한 날들이 있다: 처음 것만 보인다
        rec.pop("events", None)
        rec.pop("pending", None)  # 아직 오지 않은 답장과 아직 올리지 않은 글은 공개하지 않는다
        rec.pop("board_due", None)
        said = [(p["id"], p["dm"]["to"], p["dm"]["lines"]) for p in chats_of(d)]
        refill(rec.get("messenger", []), said, rec.get("live") and d == days[-1])
        busy = {}
        for l in sorted(rec.get("log", []), key=lambda l: l["t"]):  # 한 사람이 같은 분에 여러 건을 본 것으로 적힌 지난 기록: 한 건씩 차례로 본 시각으로 편다
            k = re.match(r"\[(검토|협조|결재|수정)\]", l["text"])
            if k and l.get("who"):
                m = max(int(l["t"][11:13]) * 60 + int(l["t"][14:16]), busy.get(l["who"][0], 0))
                busy[l["who"][0]] = m + SPAN[k[1]]
                l["t"] = f"{l['t'][:11]}{min(m, 1439) // 60:02d}:{min(m, 1439) % 60:02d}{l['t'][16:]}"
        rec.get("log", []).sort(key=lambda l: l["t"])
        voice.level([], rec.get("messenger", []))  # 이미 나간 날의 말끝도 지금의 기준으로 보인다
        for n in rec.get("notices", []):
            remarks.proper(n)
        for p in rec.get("board", []):
            p["comments"] = remarks.board(p, d)
            p.pop("said", None)
        write_json(api / "society" / f"{d}.json", rec)
