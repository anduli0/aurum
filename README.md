# AURUM

지정 종목의 주가를 10개 지평으로 예측하고, 근거와 과거 성적을 함께 공개하는 AI 리서치 회사.
기획 문서: `../사이트 만들기_기획서/` (사이트설계/README.md부터).

## 실행

```
python scripts/run.py            # 시세 수집 → 기준 예측(원장 추가) → 채점·백테스트 → 퀀트 일보 → 이벤트 → site/api 내보내기
python scripts/run.py --offline  # 이미 받은 시세로만
python -m unittest tests.test_quant
node tests/sim_check.mjs          # 사무실 움직임 엔진 자체 검사
python scripts/verify_setup.py    # 종목·지평·명부 수, 필수 파일, 비밀값 검색
cd site && python -m http.server 8765   # http://localhost:8765
```

Python 3.11+ 표준 라이브러리만 쓴다. 사이트는 빌드 도구 없는 정적 페이지(ES 모듈).

## 지금 실제로 돌아가는 것과 아닌 것

| 구분 | 상태 |
| --- | --- |
| 시세 수집 (Yahoo Finance, 23종목) | 가동 |
| 퀀트 기준 예측 10개 지평, 추가 전용 원장, 안정화 | 가동 (`methodology/forecast.md`) |
| 만기 채점, 500거래일 소급 백테스트, 보정 곡선 | 가동 |
| 유가·금리·환율 시세 (Yahoo Finance), 주요 인사 보도 분류 (Google 뉴스 RSS, 제목·본문은 저장하지 않음) | 가동 |
| 리포트: 종목 노트 23건, AURUM 데일리, 유가·거시·발언, 퀀트 일보 (스크립트가 실제 수치로 작성) | 가동 |
| 직원 222명 명부(학력·경력·성격), 15개 층 평면, 출퇴근·보고·커피타임 연출 | 가동 |
| 종목팀·결재선·연구소 등 AI 부서 | 미가동. 화면에는 `시연` 표시 시나리오로만 보인다 |
| X·Threads 원문, SEC EDGAR, FRED, 실적 일정, 이메일, 텔레그램 | 미연동 |
| GitHub 저장소·Pages (https://anduli0.github.io/aurum/), `refresh.yml` 장전 갱신·배포, 종목 요청 양식 | 가동 |
| Secrets (알림 토큰 등) | 미등록 (알림 미연동) |

## 구조

```
company/    universe.json(종목), roster.json·floors.json(scripts/company.py가 생성)
scripts/    common(캘린더) · market(수집) · quant(예측·채점) · events(이벤트) · dialogue(대화 대본) · company(명부·층) · staffing(이력·외모·과 분위기) · feeds(유가·거시·보도) · reports(리포트) · run(한 번 실행)
data/       raw/ forecasts/ reports/ events/ runs/ status_log.jsonl
site/       index.html, css/, js/(app·util·sim·chars·building·office·views), api/(내보낸 JSON)
methodology/forecast.md
docs/       기획 문서 사본 · CLAUDE.md(사규 요약) · DESIGN.md(디자인 값)
.github/    workflows/ ISSUE_TEMPLATE/
```
