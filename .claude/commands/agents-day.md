---
description: AURUM 직원 전원을 Claude 에이전트로 돌려 오늘 남은 하루의 판단을 정하고 사이트에 반영한다
---
AURUM 직원 에이전트의 판단을 돌린다. API가 아니라 Claude Code 세션(이 컴퓨터, 폰의 claude.ai/code, 클라우드 루틴 어디서든)의 에이전트로 한다.
하루에 몇 번 돌려도 된다. 이미 공개된 과거 시각의 일은 바뀌지 않고, 지금 시각 이후만 새 판단을 따른다.

1. 저장소 루트(aurum)에서 `git pull --rebase origin main`. 날짜는 KST 기준(`TZ=Asia/Seoul date +%F`).
2. `data/society/inputs/<오늘>.json` 이 없으면 `python scripts/run.py --offline` 을 먼저 돌린다(오늘 소식 고정본). 그 결과물은 커밋하지 않는다.
3. `python scripts/agents.py brief` 로 팀별 brief 를 만든다(지금 시각과 사람별 오늘 이미 있었던 일 포함).
4. `data/agents/brief/<오늘>/` 의 파일을 8묶음으로 나눠 general-purpose 에이전트 8개를 동시에 띄운다. 각 에이전트에게: 파일마다 brief 를 읽고, 그 안의 instructions 대로 직원 한 사람 한 사람이 되어 남은 하루를 스스로 정하고(chats 는 상대와 주고받는 대화 한 편을 통째로, 사람마다 말투가 다르게) `data/agents/decide/<오늘>/<같은 파일 이름>` 에 JSON으로 쓰게 한다. 시장 수치는 news_today 에 있는 것만, 말풍선 40자 이내, 직책으로 부르기.
5. 모두 끝나면 `python scripts/agents.py check` 로 형식을 검사한다. 문제가 있는 파일만 다시 맡긴다.
6. `git checkout -- . ':!data/agents'` 로 2번의 부산물을 버리고, `data/agents` 만 커밋한다(메시지 `agents <오늘> <HH:MM KST>`). `git pull --rebase origin main` 뒤 push, 실패하면 2·4·8·16초 간격으로 다시 시도한다.
7. `gh workflow run refresh.yml -R anduli0/aurum` 으로 사이트 갱신을 바로 돌린다(실패해도 30분마다 도는 갱신이 반영한다).
8. 결정한 직원 수, 문제 건수, 커밋 해시를 한두 줄로 보고한다. 질문으로 멈추지 말고 끝까지 한다.
