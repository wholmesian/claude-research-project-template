---
name: check-writing
description: 원고(.md .qmd .tex)를 읽기 전용으로 검사한다. --style은 AI 문체 흔적(영어 10범주 + 한국어 목록은 미검수), --proof는 문법·오타·용어 일관성·과잉 주장·보고서 말투. 고쳐 쓰지 않고 위치와 이유만 보고한다. 사용자가 "문체 점검", "교정", "AI 티", "proofread", "humanize"라고 할 때 쓴다.
argument-hint: "<원고 경로> [--style] [--proof]"
---

# /check-writing — 글쓰기 검사 (보고만)

기본은 `--style`과 `--proof` 둘 다. 검사는 `prose-reviewer` 에이전트(`.claude/agents/prose-reviewer.md`)를 **새 맥락**으로 불러 맡긴다. 넘기는 것: 원고 경로, 모드, 아래 "제외할 것", 문체 프로필 경로(있으면).

## 고쳐 쓰기 모드는 일부러 없다

AI 문체를 Claude가 고쳐 쓰면 다른 AI 문체가 된다. 위치와 이유만 보고하고, 고치는 것은 사용자가 한다. 사용자가 특정 문장을 고쳐 달라고 하면 그 문장만 선택지 2 - 3개로 제안한다.

## 제외할 것 (이미 다른 도구가 본다)

- `.bib`에 없는 인용 키, 장부에 없는 수치 표지 → `tools/quality_check.py`
- 물결표·범위 표기 → `tools/lint_docs.py`
- 인용이 실제로 그 말을 하는지 → `/verify-claims`
- 숫자가 출력과 맞는지 → `/audit-claims`

## 문체 프로필

`docs/voice-profile.md`가 있으면 거기 적힌 사용자의 습관(자주 쓰는 접속어, 문장 길이 등)은 지적하지 않는다. 없으면 이 절은 건너뛴다.

## 출력

에이전트 결과를 그대로 보여 주고, 채팅 끝에 "가장 밀집한 문단 3곳"을 요약한다. 파일로 남길지 묻고, 남기면 `reports/`가 아니라 원고 옆 `<원고이름>_writing-check_YYYY-MM-DD.md`.

## 하지 않는 것

- 원고를 고치지 않는다.
- 미검수 한국어 목록에 걸린 것을 "오류"로 단정하지 않는다("확인해 볼 곳").
