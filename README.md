# AURUM

지정 종목의 주가를 10개 지평으로 예측하고, 근거와 과거 성적을 함께 공개하는 AI 리서치 회사.
기획 문서: `../사이트 만들기_기획서/` (사이트설계/README.md부터).

## 실행

```
python scripts/run.py            # 시세 수집 → 기준 예측(원장 추가) → 채점·백테스트 → 퀀트 일보 → 이벤트 → site/api 내보내기
python scripts/run.py --offline  # 이미 받은 시세로만
python -m unittest tests.test_quant
node tests/sim_check.mjs          # 사무실 움직임 엔진 자체 검사 (오늘 파일에 미래 이벤트가 없는지도 본다)
python scripts/verify_setup.py    # 종목·지평·명부 수, 필수 파일, 비밀값 검색
cd site && python -m http.server 8765   # http://localhost:8765
python scripts/invite.py new --to "김OO 님" --note "덧붙이는 한 줄"   # 초대 링크 발급 (코드는 이때 한 번만 보인다)
python scripts/invite.py list / revoke --to "김OO 님"
# 초대 서한 본문은 company/letter.md 를 고쳐 쓴다. 서명은 site/img/signature.png
# 초대장이 하나라도 있으면 사이트 입구에 관문이 생긴다. 정적 사이트의 화면 관문일 뿐 보안 장치는 아니다
```

Python 3.11+ 표준 라이브러리만 쓴다. 사이트는 빌드 도구 없는 정적 페이지(ES 모듈).

## 지금 실제로 돌아가는 것과 아닌 것

| 구분 | 상태 |
| --- | --- |
| 시세 수집 (Yahoo Finance, 23종목) | 가동 |
| 퀀트 기준 예측 10개 지평, 추가 전용 원장, 안정화 | 가동 (`methodology/forecast.md`) |
| 만기 채점, 500거래일 소급 백테스트, 보정 곡선 | 가동 |
| 유가·금리·환율 시세 (Yahoo Finance), 주요 인사 보도 분류 (Google 뉴스 RSS, 제목·본문은 저장하지 않음) | 가동 |
| 리포트: 종목 노트 23건, AURUM 데일리, 유가·거시·발언, 퀀트 일보. 실제 수치로 정리한 자료를 받아 담당 직원(Claude 에이전트)이 기안하고 검토·수정·협조·결재를 거친다. 에이전트가 돌지 않은 단계는 스크립트가 대신한다 (`scripts/flow.py`) | 가동 |
| 직원 323명 명부, 본사와 별관 18개 층(12F 구내식당·휴게실, 별관 A1~A4 연구소) + 해외 지사 13곳(지구본에서 진입), 남녀 화장실, 팀 파티션 | 가동 |
| 사내 시뮬레이션 (`scripts/society.py`, `chatter.py`) | 가동. 규칙 기반 직원 에이전트가 성격·관계(친밀도·경쟁심)·평판·기분·시장 관점을 가지고 하루를 스스로 정한다: 결재 통과 여부, 커피챗·점심·저녁·휴게, 정기·수시 회의, 연구소 보고선, 해외 지사 현지 일과, 메신저, 익명 게시판, 교육·공지, 월간 금은동상. 하루가 끝나야 상태를 확정하고, 오늘은 지나간 시각의 일만 공개한다. 화면에는 `시뮬레이션` 표시. 성격과 관계는 회사 판단의 가중에 비계량 요소로 들어가고, 퀀트 기준 예측에는 들어가지 않는다 |
| 직원 AI 판단 (`scripts/agents.py`, `/agents-day`) | 가동(수동). 팀별 brief → Claude Code 에이전트가 직원으로서 하루를 정함 → `check` → 시뮬레이션이 실행. API 키 없이 Claude Code 세션에서 돌린다. GitHub 자동 실행에서는 결정이 없으면 규칙으로 채운다 |
| 개인 리포트 (`reports.write_personal`) | 가동. 관점이 산식과 가장 벌어진 수석 3명이 낸다. 수치는 원장 그대로, 판단은 개인 의견(근거 등급 C), 금지 표현 검사와 결재 이력(시뮬레이션) 포함 |
| 오너의 종목 분석 지시 (`scripts/intake.py`) | 가동. 1F 창구에서 종목을 적어 올리면(저장소 주인의 종목 요청 이슈) 시세 제공처에서 확인한 뒤 담당 팀 5명을 신설하고, 자리가 모자라면 방을 새로 낸다. 미국·파리 상장만 받는다. 삭제 지시면 담당 팀의 자리를 정리하고, 원장은 남겨 만기까지 채점한다. 접수는 언제든, 처리는 창구 담당이 근무할 때 한다 |
| 필요와 요청 (`scripts/needs.py`), 특성의 행동화 (`scripts/habits.py`), 업무 분장 (`scripts/duties.py`) | 가동. 비어 있는 자리와 직원의 요청을 받는 부서가 실제 상태로 정하고, 프로필의 일하는 방식·강점·약점이 출퇴근 시각, 보고 방식, 어울림, 하루 일과로 나타난다 |
| 종목 자료철 (`scripts/evidence.py`) | 가동. 재무제표 수치(Yahoo Finance)와 최근 14일 보도 분류로 일곱 항목을 확인한다. 공시 원문이 필요한 항목은 '일부 확인'으로 적는다. 재무 근거가 없는 노트는 협조 단계에서 돌려보낸다 |
| 업무 산출물 (`scripts/work.py`, `coach.py`) | 가동. 보고 장면은 실제 자료로 낸 판단을 상사가 검사한 결과다. 상사마다 기준이 다르고, 부하는 결재 기록에서 그 상사의 지적을 배워 다음 기안에 미리 넣는다 |
| 자체 개선 (`scripts/improve.py`) | 가동. 표본 밖 검증을 사흘 연속 통과한 보정만 한도 안에서 채택하고, 통과하지 못하면 되돌린다 |
| 예측 오차 진단 (`scripts/diagnose.py`) | 가동. RSI(14)·모멘텀·변동성 국면·200일선 거리별 표준화 잔차와 표본 밖 개선 검증. 후보의 채택은 자체 개선이 맡는다 |
| X·Threads 원문, 공시 원문(SEC EDGAR), FRED, 실적 일정, 이메일, 텔레그램 | 미연동 |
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
