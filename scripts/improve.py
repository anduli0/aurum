"""스스로 고치기 (2026-12-31 오너 지시: 예측과 운영은 자체 데이터로 계속 개선하고 자동으로 굴린다).

예측
  1. diagnose.py 가 매일 어떤 조건에서 틀리는지 재고, 앞쪽 절반에서 찾은 보정이 뒤쪽 절반에서도 오차를 줄이는지 본다.
  2. 사흘 연속 통과하고 이득이 1% 이상, 유효 표본 60 이상인 후보만 절반 크기로 채택한다. 그 뒤 나오는 예측부터 적용하고, 지난 예측은 고치지 않는다.
  3. 채택한 보정도 매일 다시 검사해, 사흘 연속 통과하지 못하면 되돌린다.
회사 판단
  4. 만기가 온 의견이 30건을 넘으면 적중률에 맞춰 의견이 수치를 옮기는 폭을 0.25~1.5배로 조정한다.
한도: 보정은 한 조건에 0.25 시그마, 동시에 4개까지. 코드와 채점 방식은 스스로 바꾸지 않는다.
기록: data/improve/state.json, data/improve/log.jsonl(추가 전용)"""
import json

from common import API, DATA, now_kst, read_json, write_json

ROOT = DATA / "improve"
NEED, MIN_GAIN, MIN_N, SHRINK, CAP, MAX_ON = 3, 1.0, 60, .5, .25, 4


def state():
    return read_json(ROOT / "state.json") or {"streak": {}, "miss": {}, "active": {}, "tilt_scale": 1.0, "day": None}


def step(st, cands, settled, day):
    """하루치 판단. (새 상태, 바꾼 기록)"""
    log, now = [], {f"{c['hz']}|{c['feature']}|{c['bucket']}": c for c in cands if c["oos_gain_pct"] >= MIN_GAIN and c["n_eff"] >= MIN_N}
    st = {**st, "day": day, "streak": {k: st["streak"].get(k, 0) + 1 for k in now}, "miss": dict(st["miss"]), "active": dict(st["active"])}
    for k, c in sorted(now.items(), key=lambda x: -x[1]["oos_gain_pct"]):
        st["miss"].pop(k, None)
        if k not in st["active"] and st["streak"][k] >= NEED and len(st["active"]) < MAX_ON:
            z = round(max(-CAP, min(CAP, c["shift_sigma"] * SHRINK)), 3)
            st["active"][k] = {"shift": z, "since": day, "gain": c["oos_gain_pct"]}
            log.append({"day": day, "what": "보정 채택", "key": k, "text": f"{c['hz']} 기간, {c['feature']} {c['bucket']} 조건에서 중앙값을 {z:+.2f} 시그마 옮긴다. 표본 밖 오차가 {c['oos_gain_pct']}% 줄었고 {NEED}일 연속 통과했다."})
    for k in list(st["active"]):
        if k not in now:
            st["miss"][k] = st["miss"].get(k, 0) + 1
            if st["miss"][k] >= NEED:
                del st["active"][k], st["miss"][k]
                log.append({"day": day, "what": "보정 철회", "key": k, "text": f"{k.replace('|', ' ')} 보정이 {NEED}일 연속 검사를 통과하지 못해 되돌렸다."})
    if len(settled) >= 30:
        hit = sum(settled) / len(settled)
        new = round(max(.25, min(1.5, 1 + (hit - .5) * 4)), 2)
        if abs(new - st["tilt_scale"]) >= .1:
            log.append({"day": day, "what": "의견 반영 폭 조정", "key": "tilt_scale", "text": f"만기가 온 의견 {len(settled)}건의 적중률이 {hit * 100:.0f}%라 의견이 수치를 옮기는 폭을 {st['tilt_scale']}배에서 {new}배로 바꾼다."})
            st["tilt_scale"] = new
    return st, log


def run(settled=()):
    """하루에 한 번. 새로 정산된 의견(settled: 적중 여부)은 매번 모아 둔다."""
    day, st = now_kst().date().isoformat(), state()
    hits = st.pop("hits", []) + [bool(x) for x in settled]
    log = []
    if st["day"] != day:
        st, log = step(st, (read_json(DATA / "diagnostics" / "latest.json") or {}).get("candidates", []), hits, day)
    st["hits"] = hits[-400:]
    write_json(ROOT / "state.json", st)
    if log:
        with (ROOT / "log.jsonl").open("a", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in log)
    p = ROOT / "log.jsonl"
    rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []
    write_json(API / "improve.json", {"day": day, "active": [{"key": k, **v} for k, v in st["active"].items()], "watch": [{"key": k, "days": n, "need": NEED} for k, n in st["streak"].items() if k not in st["active"]],
                                      "tilt_scale": st["tilt_scale"], "settled": len(hits), "log": rows[-30:][::-1]})
    return len(log)


def shift(hz, now):
    """지금 조건(now: {이름: 구간})에 걸리는 채택된 보정의 합. (시그마, 적용한 것)"""
    on = [(k, v) for k, v in state()["active"].items() if k.split("|")[0] == hz and now.get(k.split("|")[1]) == k.split("|")[2]]
    return max(-CAP, min(CAP, sum(v["shift"] for _, v in on))), [k for k, _ in on]
