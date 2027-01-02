"""기록연구팀의 실제 작업: 기록 보존과 자료 정리. 정리 전후의 파일 수와 용량을 실제로 재서 보고한다.

지우지 않는 것 (사규): 예측 원장 data/forecasts, 리포트 data/reports, 이벤트 기록 data/events, 실행 기록 data/runs, 시세 원자료.
정리하는 것:
- 사내 시뮬레이션의 그날 소식 고정본(data/society/inputs): 진행 중인 날에만 필요하므로 지난 날 것은 지운다.
- 끝난 날의 하루 기록(data/society/days)에 겹쳐 들어 있는 이벤트 목록: 같은 내용이 data/events 에 있으므로 뺀다.
- 지난 날의 에이전트 brief(data/agents/brief): 직원 결정(data/agents/decide)은 기록으로 남기고 설명서만 지운다.
"""
import datetime as dt
from pathlib import Path

from common import DATA, now_kst, read_json, write_json


def size(p):
    p = Path(p)
    fs = [f for f in p.rglob("*") if f.is_file()] if p.exists() else []
    return len(fs), sum(f.stat().st_size for f in fs)


def run():
    today = now_kst().date().isoformat()
    before = size(DATA)
    removed, slimmed = 0, 0
    for f in sorted((DATA / "society" / "inputs").glob("*.json")):
        if f.stem < today:
            f.unlink()
            removed += 1
    import shutil
    for d in sorted((DATA / "agents" / "brief").glob("*")) if (DATA / "agents" / "brief").exists() else []:
        if d.is_dir() and d.name < today:  # 지난 날의 brief는 결정(decide)이 남아 있으므로 지운다
            shutil.rmtree(d)
            removed += 1
    for f in sorted((DATA / "society" / "days").glob("*.json")):
        if f.stem < today:
            rec = read_json(f)
            if rec and rec.get("events") and (DATA / "events" / f.name).exists():
                rec.pop("events")
                rec["events_in"] = f"data/events/{f.name}"
                write_json(f, rec)
                slimmed += 1
    after = size(DATA)
    out = {"date": today, "by": "records_2", "files_before": before[0], "files_after": after[0], "bytes_before": before[1], "bytes_after": after[1],
           "removed": removed, "slimmed": slimmed, "kept": ["예측 원장", "리포트", "이벤트 기록", "실행 기록", "시세 원자료"]}
    write_json(DATA / "records" / f"{today}.json", out)
    return out
