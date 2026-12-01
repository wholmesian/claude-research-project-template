---
name: commit
description: 지금 작업을 현재 브랜치에 커밋한다. 먼저 `tools/precommit.py`와 같은 점검(비밀, lint ERROR, quality_check 치명, 주장 장부 FAIL, 도구를 고쳤으면 selftest)을 돌리고, 파일을 이름으로 골라 스테이징한 뒤 무엇이 참이 되었는지와 이유를 적은 메시지로 커밋한다. 브랜치·PR·merge는 하지 않고, push는 사용자가 같은 요청에서 push까지 시켰을 때만 한다. 사용자가 "커밋해", "commit", `/commit`이라고 분명히 말할 때만 쓴다. "다 됐다", "마무리" 같은 말에는 먼저 확인을 받는다. `--no-verify`는 쓰지 않는다.
argument-hint: "[커밋 메시지(선택)]"
disable-model-invocation: true
---

# /commit — 점검 후 커밋 (가벼운 판)

점검을 통과한 뒤 **현재 브랜치에 커밋 하나**를 만들고 멈춘다. 이 템플릿은 혼자 쓰는 저장소라 브랜치·PR 흐름이 없다(참고 저장소의 브랜치 생성, PR, merge 단계는 뺐다). `git push`는 사용자가 "push까지" 요청했을 때만 커밋 뒤에 `git push origin HEAD`로 한 번 한다(settings의 ask 승인 창을 거친다). 강제 push(`--force`, `-f`)는 settings가 거부하고 이 스킬도 쓰지 않는다. push가 거절되면(원격이 앞서 있음) pull·rebase로 맞추지 않고 멈춰서 보고한다.

**사용자가 커밋을 요청할 때만** 실행한다. 작업을 끝냈다고 스스로 커밋하지 않는다.

## 0. 점검 (pre-commit 훅이 없어도 같은 기준)

`.githooks/pre-commit`을 설치했으면 커밋할 때 `tools/precommit.py`가 자동으로 돈다. 설치 여부와 상관없이 **여기서 같은 점검을 먼저 돌린다.** 훅이 없는 컴퓨터(다른 기계에서 클론한 경우)에서도 기준이 같아야 하기 때문이다.

가장 간단한 방법은 스테이징을 마친 뒤(3단계 다음) 다음 한 줄이다.

```bash
python tools/precommit.py
```

`precommit.py`가 하는 일, 곧 이 스킬이 막는 것:

| 점검 | 막음(BLOCK) | 경고만 |
|---|---|---|
| 비밀: `.env`, `*.pem`, `*.key`, `credentials*` 파일, 스테이징된 내용의 키·토큰 패턴 | 예 | |
| `python tools/lint_docs.py` | `[ERROR]` | `[WARN]` |
| `python tools/quality_check.py --staged` | `[치명]` | `[주요]`, `[경미]` |
| `python tools/check_numbers.py docs/claims/<장부>.md ...`(장부가 있으면) | `[FAIL]` | `[STALE]` |
| `tools/`나 `.claude/hooks/`를 고친 커밋이면 `python tools/selftest.py` | 실패 | |
| 큰 파일(기본 50MB) | | 경고 |

`explorations/` 아래 파일은 quality_check가 치명을 경고로 낮춘다(문법 오류·비밀은 그대로 막는다).

- **BLOCK이 하나라도 있으면** 멈추고, 실패한 점검의 출력 원문을 보여 준 뒤 무엇을 고쳐야 하는지 말한다. 고친 뒤 다시 돌린다.
- 경고는 보고에 적고 진행한다. 장부 `STALE`은 "숫자가 바뀌었을 수 있음, `/audit-claims` 권장"으로 따로 알린다.
- 사용자가 "그래도 커밋"이라고 해도 BLOCK을 우회하는 방법은 `git commit --no-verify`뿐이고, **Claude는 이것을 쓰지 않는다**(CLAUDE.md 규칙). 우회는 사용자가 직접 정하고 직접 실행한다.

## 1. 현재 상태 확인

```bash
git status
git diff --stat
git log --oneline -5
```

브랜치는 바꾸지 않는다. 지금 브랜치 그대로 커밋한다.

## 2. 무엇을 넣을지 정한다

이번 작업에서 바꾼 파일만 고른다. 넣지 않는 것:

- `.claude/settings.local.json`, `.env`와 비밀이 든 파일
- 원자료, 재생성 가능한 대용량 데이터(`.gitignore` 대상)
- 이번 작업과 상관없는 변경(사용자에게 따로 커밋할지 묻는다)
- 버려진 시도의 흔적(scratch, `_v2`, `_old` 같은 파일). `.claude/rules/repo-hygiene.md` 참고

애매하면 목록을 보여 주고 사용자에게 묻는다.

## 3. 파일 이름으로 스테이징

```bash
git add <파일1> <파일2> ...
```

`git add -A`, `git add .`, `git add -u`는 쓰지 않는다. 의도하지 않은 파일이 섞인다. 스테이징 후 `git diff --cached --stat`으로 한 번 더 확인하고, 0단계의 `python tools/precommit.py`를 돌린다.

## 4. 커밋 메시지

`$ARGUMENTS`가 있으면 그대로 쓴다. 없으면 스테이징된 변경을 읽고 쓴다.

- **제목 줄은 커밋 뒤에 무엇이 참인지**를 쓴다. 읽는 사람이 가서 확인할 수 있는 문장이어야 한다. "리뷰 반영", "검사기 수정"은 아무것도 알려 주지 않는다. "check_numbers가 장부에 없는 주장 번호를 FAIL로 본다"는 확인할 수 있다.
- **본문에 이유**를 쓴다. 왜 바꿨는지, 무엇을 고려했는지.
- 관련 결정이 있으면 **ADR 번호**를 적는다(예: `ADR-0007에 따라`). `docs/decisions/`에서 확인한다.
- 작업 경위(몇 번째 시도인지, 누가 시켰는지)는 필요하면 본문에만.
- 사용자·세션 설정이 커밋 끝에 붙일 줄(예: `Co-Authored-By:` 같은 공동 작성자 표시)을 정해 두었으면 그것을 따른다. 정해 둔 것이 없으면 붙이지 않는다. 특정 사람 이름을 스킬이 임의로 넣지 않는다.

```bash
git commit -F - <<'EOF'
<제목: 커밋 뒤에 참인 것>

<본문: 이유, 관련 ADR>
EOF
```

pre-commit 훅이 커밋을 막으면 0단계의 BLOCK과 똑같이 다룬다. 고치고 다시 커밋한다(`--amend`가 아니라 새 커밋. 훅이 막았으면 커밋은 생기지 않았다).

## 5. 보고

- 커밋 해시와 제목, 현재 브랜치
- 점검 결과(통과, 경고 수와 내용)
- 스테이징하지 않고 남은 변경이 있으면 그 목록
- push 여부: 요청받아 push했으면 원격과 범위(`old..new`), 요청이 없었으면 "push하지 않았다".

## 하지 않는 것

- 브랜치 만들기, PR 열기, merge, rebase, 강제 push, 요청 없는 push
- `git add -A` / `.`, `--no-verify`, `--amend`(사용자가 요청하지 않는 한)
- 점검에서 걸린 내용을 Claude가 마음대로 고쳐 통과시키기. 특히 숫자·주장 문장(장부 FAIL)은 고치지 않고 보고한다
