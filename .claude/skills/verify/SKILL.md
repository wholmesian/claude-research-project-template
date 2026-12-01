---
name: verify
description: 커밋하려는 작업에 이 저장소의 점검(lint_docs, 스테이징 파일의 quality_check, 주장 장부 대조, 도구를 고쳤으면 selftest)을 돌리고 하나라도 실패하면 커밋을 멈추게 한다. Claude Code가 커밋 직전에 `verify`라는 프로젝트 스킬을 돌리라고 안내할 때(문서만·시험만 바꾼 커밋은 제외), 그리고 사용자가 "verify", "점검 돌려", "커밋해도 돼?"라고 할 때 쓴다. 점검하고 보고만 한다. 커밋·push·수정은 하지 않는다.
---

# /verify — 커밋 전 점검

Claude Code는 커밋 직전에 `verify`라는 프로젝트 스킬을 돌리라고 Claude에게 안내한다(문서만, 시험만 바꾼 커밋은 제외). 이 스킬은 `/commit`과 `tools/precommit.py`가 쓰는 것과 같은 점검을 돌린다. 안내일 뿐 강제는 아니다. 강제하는 것은 git pre-commit 훅(`.githooks/pre-commit`, 설치는 `tools/README.md`)과 `/commit`이다. 이 스킬은 커밋, push, 스테이징, 수정을 **하지 않는다.**

## 절차

1. **훅이 이미 하는가?** `git config --get core.hooksPath`가 `.githooks`를 출력하고, `git status --porcelain -- .githooks`가 아무것도 출력하지 않으면(훅 파일을 고치지 않았으면) 커밋 때 훅이 같은 점검을 돈다. 한 줄로 그렇게 말하고 멈춘다. 두 번 돌리는 것은 시간만 든다. 아니면 2로 간다.
2. **문서 린터**: `python tools/lint_docs.py`. `[ERROR]`가 있으면 실패.
3. **파일별 만듦새**: `python tools/quality_check.py --staged`. `[치명]`이 있으면 실패. `[주요]`, `[경미]`는 보고만.
4. **주장 장부**: `docs/claims/`에 장부(`README.md`, `TEMPLATE.md`, `replication-log.md`를 뺀 `*.md`)가 있으면 `python tools/check_numbers.py docs/claims/<장부>.md ...`. `[FAIL]`이 있으면 실패, `[STALE]`은 경고. 장부가 없으면 건너뛴다고 적는다.
5. **자체 시험**: 스테이징된 파일(`git diff --cached --name-only`)에 `tools/`나 `.claude/hooks/` 아래 것이 있으면 `python tools/selftest.py`. 실패하면 실패.
6. **보고.** 점검마다 한 줄(`PASS` / `FAIL` / `건너뜀`, 실패면 그 점검의 출력 원문), 그리고 판정.
   - **FAIL**: 커밋하지 않는다. 무엇이 실패했고 무엇을 고치면 되는지 말한다.
   - **PASS**: 커밋해도 된다고 말한다.

비밀 패턴 검사는 `python tools/precommit.py`에 들어 있다. 2 - 5를 한 번에 돌리고 싶으면 스테이징 후 그 한 줄로 대신해도 된다.

`git commit --no-verify`는 제안하지 않는다.

## 이 스킬의 일이 아닌 것

실패한 것 고치기(고친 뒤 `/verify`를 다시 돌린다), 커밋 메시지 쓰기(`/commit`), 이 변경이 필요한지 판단하기(사용자). 인터프리터가 없거나 스크립트가 오류로 죽어서 **돌지 못한 점검은 실패**다. 통과가 아니다.
