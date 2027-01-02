"""설치 점검: 종목·지평·명부 수, 필수 파일, 비밀값 검색. 실패하면 종료 코드 1."""
import re, sys
from common import ROOT, COMPANY, HORIZONS, read_json

SECRET = re.compile(r"(ghp_[A-Za-z0-9]{20,}|github_pat_\w{20,}|(?<![A-Za-z])sk-(?!hynix-)[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|xox[bp]-[\w-]{10,}|\d{8,10}:[A-Za-z0-9_-]{35})")
SKIP = {".git", "__pycache__", "raw", "docs"}  # raw: 받은 시세 원본, docs: 기획서 사본


def checks():
    u = read_json(COMPANY / "universe.json")
    yield "종목 23", len(u["stocks"]) == 23
    yield "티커 중복 없음", len({s["ticker"] for s in u["stocks"]}) == 23
    yield "지평 10", len(HORIZONS) == 10
    staff = read_json(COMPANY / "roster.json")["staff"]
    ids = {s["id"] for s in staff}
    yield f"직원 {len(staff)}명, 전원 학력·경력·자리 있음", len(ids) == len(staff) and all(s["edu"] and s["career_list"] and s.get("seat") for s in staff)
    yield "애널리스트마다 어시스턴트 한 명", all(s["id"] + "_ra" in ids for s in staff if s["rank"] == "애널리스트")
    for f in ["CLAUDE.md", "DESIGN.md", "methodology/forecast.md", "site/index.html",
              ".github/workflows/refresh.yml", ".github/workflows/publish-only.yml", ".github/workflows/fix.yml"]:
        yield f"파일 {f}", (ROOT / f).exists()
    hits = [str(p.relative_to(ROOT)) for p in ROOT.rglob("*")
            if p.is_file() and not SKIP & set(p.relative_to(ROOT).parts) and p.stat().st_size < 2_000_000
            and SECRET.search(p.read_text("utf-8", "ignore"))]
    yield f"비밀값 검색 0건 {hits or ''}", not hits


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    bad = 0
    for name, ok in checks():
        print(("통과 " if ok else "실패 ") + name)
        bad += not ok
    sys.exit(1 if bad else 0)
