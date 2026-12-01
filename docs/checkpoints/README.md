# Checkpoint (`docs/checkpoints/`)

단계 중간에 멈출 때 `/checkpoint`가 쓰는 상태 요약이다. 파일명은 `YYYY-MM-DD_한국어-주제.md`. git으로 추적한다.

새 세션을 열면 `.claude/hooks/session_handoff.py`가 7일 이내의 가장 최근 checkpoint를 한 번 넘긴다. 끄려면 환경변수 `CLAUDE_HANDOFF=off`를 둔다. 양식과 절차는 `.claude/skills/checkpoint/SKILL.md`에 있다.
