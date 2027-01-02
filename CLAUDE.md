# CLAUDE.md — AURUM

기획 문서는 `docs/` (읽는 순서: docs/README.md). 디자인 값은 `DESIGN.md`, 예측 계약은 `methodology/forecast.md`.

## 사규 요약 (docs/my-company.md, docs/about-me.md)
- 없는 기록을 만들지 않는다. 안 돌아가는 것은 `미가동`, 연결 안 된 것은 `미연동`으로 보인다.
- 예측 원장(`data/forecasts/*.jsonl`)은 추가 전용. 지난 줄을 고치거나 지우지 않는다.
- 시연 이벤트는 반드시 `demo` 표시. 실제 실행 기록만 `real`.
- 비밀값은 GitHub Secrets에만. 저장소에 토큰·개인 연락처를 적지 않는다 (`python scripts/verify_setup.py`가 검사).
- 문체는 docs/voice-style.md. 모든 공개물에 면책 문구.
- 공개 범위·저장소 설정·비밀값·돈이 드는 외부 서비스는 오너 승인. 그 밖의 조직·공간·제도는 회사(에이전트)가 간부회의 의결로 스스로 바꾸고 기록을 남긴다 (2027-01-02 오너 지시). 예측 산식은 모델 검증을 통과한 것만 바꾼다.

## 실행
- 한 번 돌리기: `python scripts/run.py` / 점검: `python scripts/verify_setup.py` / 테스트: `python -m unittest tests.test_quant`
