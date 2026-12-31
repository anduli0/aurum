#!/usr/bin/env bash
# main 에는 원장·리포트가 바뀔 때와 1시간마다만 커밋한다. 그 사이의 최신 상태는 이력 없는 live 가지에 있다. live 가 더 새것이면 가져온다.
set -e
at() { python3 -c 'import json,sys; print(json.load(sys.stdin)["generated_at"])'; }
git fetch -q --depth=1 origin live 2>/dev/null || exit 0
# 사람이 main 에 올린 커밋이 live 보다 새것이면 main 의 자료를 쓴다 (직접 고친 기록이 덮이지 않게)
if [ "$(git log -1 --format=%an HEAD)" != "aurum-bot" ] && [ "$(git log -1 --format=%ct HEAD)" -gt "$(git log -1 --format=%ct FETCH_HEAD)" ]; then echo "main 이 더 새것"; exit 0; fi
new=$(git show FETCH_HEAD:site/api/summary.json | at); old=$(at < site/api/summary.json)
[[ "$new" > "$old" ]] || exit 0
rm -rf data site/api
git checkout -q FETCH_HEAD -- data site/api
for p in data/agents data/reports/_flow/decide data/inquiries/decide data/sources/decide data/voices/decide; do  # 직원 에이전트가 main 에 올리는 결정
  if git cat-file -e "HEAD:$p" 2>/dev/null; then rm -rf "$p"; git checkout -q HEAD -- "$p"; fi
done
git reset -q
echo "live $new (main $old)"
