---
description: AURUM 직원 전원을 Claude 에이전트로 돌려 오늘 하루의 판단을 정하고 사이트에 반영한다
---
AURUM 직원 에이전트의 하루 판단을 돌린다. API가 아니라 이 Claude Code 세션의 에이전트로 한다.

1. `cd aurum && python scripts/run.py --offline` 로 오늘 소식(그날 아침 고정본)을 만든 뒤 `python scripts/agents.py brief` 로 팀별 brief 를 만든다.
2. `data/agents/brief/<오늘>/` 의 파일을 8묶음으로 나눠 general-purpose 에이전트 8개를 동시에 띄운다. 각 에이전트에게: 파일마다 brief 를 읽고, 그 안의 instructions 대로 직원 한 사람 한 사람이 되어 하루를 스스로 정해 `data/agents/decide/<오늘>/<같은 파일 이름>` 에 JSON으로 쓰게 한다. 시장 수치는 news_today 에 있는 것만, 말풍선 40자 이내, 직책으로 부르기.
3. 모두 끝나면 `python scripts/agents.py check` 로 형식을 검사한다. 문제가 있는 파일만 다시 맡긴다.
4. `python scripts/run.py --offline` 을 다시 돌려 결정을 반영하고, `node tests/sim_check.mjs` 로 확인한다. 이미 공개한 과거 시각의 일은 바뀌지 않는다.
5. 오늘 결정한 직원 수와 문제 건수를 한두 줄로 보고한다.
