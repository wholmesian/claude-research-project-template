---
paths:
  - "tools/**"
  - "explorations/**"
---

# 저장소 위생: 시도한 것이 본체가 되지 않게

검수: 대상 외(참고 저장소 이식). 범위는 `tools/`와 `explorations/`로 좁혔다(루트 글롭 `*.md`는 모든 깊이에 걸려 매 세션 읽힐 수 있다). 루트 허용 목록은 `tools/lint_docs.py`의 `ROOT-FILES`가 기계로 본다. CLAUDE.md 절대 규칙 4도 같은 원칙이다.

에이전트는 이것저것 시도한다. 한 문제에 다섯 접근을 해 보면 넷이 파일을 남긴다. **그 넷은 남지 않아야 한다.** 버린 시도를 모두 남겨 둔 저장소는 작업의 기록이 아니라 진짜 작업을 찾을 수 없게 만드는 잡음이다.

현재 기계 점검: `tools/lint_docs.py`의 `HYGIENE`(임시·시스템 파일, 큰 파일)와 `ROOT-FILES`(루트 허용 목록). 아래 나머지는 사람과 Claude가 지키는 규칙이다.

## 규칙

> **리뷰에서 변호하지 못할 것은 본체 파일로 커밋하지 않는다.**

모든 것은 셋 중 한 곳으로 간다.

| 갈 곳 | 무엇 | 커밋? |
|---|---|---|
| **임시 공간**(OS 임시 폴더, 세션 scratchpad, 또는 `explorations/`) | 되는지 모르는 시도 | 임시 폴더: 아니오. `explorations/`: 예(그 규칙 `.claude/rules/explorations.md`를 따르고, 탐색이 끝나면 정리) |
| **작업 트리**(`stages/`, `tools/`, `docs/`, `.claude/`, 원고 폴더) | 고른 접근, 변호할 수 있는 것 | 예 |
| **보관**(`explorations/ARCHIVE/`, 날짜 붙은 하위 폴더) | 대체됐지만 기록할 가치가 있는 것 | 예, **왜인지 적은 README와 함께** |

## 저장소 루트에 둘 수 있는 파일 (허용 목록)

루트는 처음 보는 사람이 먼저 봐야 할 것만 둔다. 이 템플릿이 가정하는 목록:

`CLAUDE.md`, `README.md`, `MEMORY.md`, `LICENSE`, `CHANGELOG.md`(fileaudit 자동 생성), `AGENTS.md`(`tools/sync_agent_skills.py`가 만들 때만), `.gitignore`, `.env.example`, `.env`(git 제외), 그리고 폴더. 프로젝트가 의존성 파일(`requirements.txt`, `pyproject.toml`, `environment.yml`)이나 빌드 설정(`_quarto.yml`)을 쓰면 그것도 둔다.

그 밖의 파일은 폴더 안에 둔다. 루트에 `test.py`, `notes.md`, `out.csv` 같은 것을 만들지 않는다.

## 파일 종류별 위치

이 템플릿의 기본(CLAUDE.md "저장소 구조"가 우선):

| 종류 | 위치 | 커밋? |
|---|---|---|
| 원자료 | 원천 그대로, 읽기만(`.claude/rules/raw-data.md`) | 이용 허가가 있을 때만. 제한 자료는 절대 아님 |
| 분석 코드 | `stages/<단계>/`, 탐색은 `explorations/` | 예 |
| 생성 결과 | `stages/<단계>/output/` | 표·그림·로그: 예(제한 자료면 `/disclosure-check` 뒤). 재생성 가능한 중간물(`.parquet` 등, `stages/*/data/`): 아니오 |
| 검증 도구 | `tools/` | 예 |
| 기계 QA 출력 | `qa/<대상>/` | 아니오 |
| 계획, 세션 로그 | `docs/plans/`, `docs/session_logs/` | 예(`*_auto.md` 제외) |
| 임시 | scratchpad, 또는 `explorations/` | scratchpad: 아니오 |

## 피할 것

- **루트 잡동사니.** 허용 목록에 없는 루트 파일.
- **초안 이름.** `untitled`, `tmp`, `temp`, `scratch`, `foo`, `bar`, `test123`. 이름 전체이거나 구분자로 끝나는 접두어(`scratch_x.py`, `tmp.py`). `scratchpad-notes.md`, `template.md`는 해당 없음.
- **대체된 사본.** `analysis_old.py`, `deck_backup.tex`, `notes_copy.md`. 남길 가치가 있으면 이유와 함께 보관하고, 아니면 지운다. **git에 이력이 있다.**
- **파일 이름 속 판 번호.** `model_v2.py`, `paper_final.tex`, `script_fixed.py`. 그것이 git의 일이고 `_final`은 결코 마지막이 아니다. *(예외: `explorations/`는 `_v1`/`_v2` 반복을 허용한다.)*
- **우연한 중복.** `notes.md`가 있는데 `notes 2.md`, `data(1).csv`.
- **대소문자·유니코드 정규형만 다른 경로.** `Notes.md`와 `notes.md`, 한글 파일 이름이 NFC와 NFD로 둘 다. git에는 둘이고 Windows·macOS에서는 하나라 체크아웃 때 하나가 조용히 사라진다.
- **추적되는 빌드 부산물.** `.aux`, `.log`, `.synctex.gz`, `.pyc`.
- **덧붙이기 전용 기록 편집.** `stages/trial_registry.csv`, `docs/claims/replication-log.md`의 커밋된 줄을 고치거나 지우지 않는다. 정정은 새 줄.
- **설명 없는 보관.** README 없는 보관 폴더는 버려진 잡동사니와 구별되지 않는다.

*번호 붙은 단계는 예외*: `01_load.py`, `02_clean.py`는 초안이 아니다.

## 지우지 말고 보관하기

대체됐지만 기록이 중요할 때(이전 명세, 흥미로운 이유로 실패한 접근):

1. **날짜 붙은** 하위 폴더로 옮긴다: `explorations/ARCHIVE/2026-08_did-alternative-weighting/`.
2. **세 줄** README: 무엇이었나, 왜 대체됐나, 무엇이 대신하나.
3. 다시 고치지 않는다. 바뀌는 보관은 보관이 아니다.

> **실패한 접근도 증거다.** 어느 길이 닫혔는지 다음 사람(대개 나 자신)에게 알려 준다. 다만 표시가 있을 때만. 표시 없는 막다른 길은 득보다 실이 크다.

## 에이전트에게

- 시험은 저장소가 아니라 **세션 scratchpad나 OS 임시 폴더**에 쓴다. 저장소 안에서 돌려야 하면 `explorations/` 아래에 두고 끝나면 지운다.
- 무언가를 시험하려고 `foo.py` 옆에 `foo_v2.py`를 만들지 않는다. `foo.py`를 고친다. git이 되돌리기다.
- 접근을 버리면 고른 접근을 넣는 **같은 커밋에서** 그 파일을 지운다(사용자가 커밋을 요청할 때).
- 임시인지 애매하면: 관문을 통과하기 전까지는 임시다.
