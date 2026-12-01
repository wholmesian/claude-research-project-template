# CLAUDE.md

Claude가 이 저장소에서 일할 때 **매 세션 읽는 규칙과 지도**다. 짧게 유지한다.
진행 상태·날짜·결과 수치처럼 바뀌는 내용은 여기 쓰지 않는다(→ `docs/STATUS.md`, `docs/decisions/`, `reports/`).
`{{...}}`는 아직 채우지 않은 자리다. 남아 있으면 추측으로 채우지 말고 사용자에게 묻는다.

## 프로젝트 개요

- **이름**: {{PROJECT_NAME}}
- **목적**: {{한 - 두 문장. 무엇을 위해, 누가 쓰나}}
- **성공 기준**: {{끝났다고 말할 수 있는 조건}}
- **비목표(하지 않는 것)**: {{범위 밖}}
- **현재 단계·다음 할 일**: `docs/STATUS.md`가 유일한 기준이다.
- **용어·데이터 정본**: {{예: `docs/CONTEXT.md`. 없으면 이 줄 삭제}}

## 저장소 구조

| 경로 | 내용 |
|---|---|
| `MEMORY.md` | 교정받은 한 줄 교훈 `[LEARN:분류]`. 매 세션 로드, 사용자 승인분만 |
| `docs/STATUS.md` | 단계별 진행 현황 표. **상태의 유일한 기준.** 단계를 마칠 때 같은 커밋에서 갱신한다 |
| `docs/decisions/` | 확정된 결정 기록(ADR). 한 건당 한 파일, `README.md`에 목록. "왜 이렇게 정했나"는 여기부터 본다. 사전등록 양식 `0000-TEMPLATE-PREREG.md` |
| `docs/specs/` | 명세(계획 전에 "무엇을" 확정). 작업 명세와 `/interview-me` 연구 명세, `**Status:** DRAFT/APPROVED` |
| `docs/plans/` | 작업 계획(plan mode 저장 위치). `YYYY-MM-DD_한국어-설명.md`, `**Status:** DRAFT/APPROVED/COMPLETED` |
| `docs/session_logs/` | 세션 로그. `*_auto.md`는 Stop hook 자동 기록(git 제외), 서술 로그는 `결정:`·`교정:` 줄 |
| `docs/checkpoints/` | 단계 중간 인수인계(`/checkpoint`). 새 세션에 hook이 한 번 넘긴다 |
| `docs/claims/` | 논문·공유 단계의 숫자 주장 장부(수직: 값↔출력, 수평: 원고 표지 `<!--C1-->`↔장부), 감사·검증 보고, 덧붙이기 전용 재현 로그. 편집 시 승인 |
| `docs/environment/` | 계산 환경 기록(`/capture-environment`), 날짜별 |
| `docs/literature/`, `docs/teaching/`, `docs/routines.md` | 문헌 조사·연구 아이디어 / 발표·강의 준비물 / 정기 작업 설정 |
| `paper/` | 논문 원고(LaTeX, XeLaTeX + kotex). 숫자는 `\claim{ID}{값}` 표지 |
| `Slides/`, `Quarto/`, `Figures/`, `Preambles/`, `Bibliography_base.bib` | 발표: Beamer가 원본, Quarto RevealJS는 파생(`.claude/rules/single-source-of-truth.md`). 참고문헌은 원고·발표 공용 |
| `site/` | 배포본(GitHub Pages 원본, `python tools/sync_to_site.py`). `docs/`는 배포하지 않는다 |
| `templates/`, `qa/` | TikZ 예시 모음 / 기계 QA 출력(git 제외) |
| `explorations/` | 탐색(가벼운 시도). 탐색별 README·`SESSION_LOG.md`, 졸업 체크리스트와 보관(`ARCHIVE/`)은 `.claude/rules/explorations.md` |
| `stages/` | 단계별 작업. 지시서는 `stages/` 바로 아래(`*_INSTRUCTIONS.md`), 코드·산출물은 `stages/<단계>/`, 재생성 가능한 캐시는 `stages/*/data/`(git 제외). 시도 기록부 `stages/trial_registry.csv`(덧붙이기만) |
| `reports/` | **사람이 읽는** 보고서만. 기술 산출물(코드·JSON·그림 원본)은 오지 않는다. 목록은 `reports/README.md` |
| `tools/` | 검증 도구. `lint_docs.py`(문서·무결성 린터), `check_numbers.py`(보고서·장부 수치 대조), `quality_check.py`(파일별 만듦새), `selftest.py`(검사 도구 자체 시험), `precommit.py`(커밋 전 점검), `fileaudit.py`(파일 변경 검증). 사용법은 `tools/README.md` |
| `.githooks/` | git pre-commit(선택 설치: `git config core.hooksPath .githooks`) |
| `.claude/skills/`, `.claude/agents/` | 반복 절차(스킬)와 검토 에이전트. 아래 "워크플로" 참고 |
| `.claude/rules/` | 범위 규칙: 해당 파일을 다룰 때만 읽힌다(분석 코드, 원천, 누출, 텍스트, 네트워크, 추론, LLM, 노트북, 보고서, ADR, 그림, 탐색). 목록은 `README.md` |
| `.claude/references/` | 자동으로 읽히지 않는 긴 참고 문서(에이전트 법칙 원문, `examples/`는 예시) |
| `.claude/settings.json` | 권한(deny: 비밀·원천 쓰기·강제 push·파괴적 git / ask: `config/`·ADR·시도 기록·통제 장치·이력 변경 git·`git push` / allow: 읽기 전용 git·점검 도구), 계획 저장 위치, hooks, 상태줄 |
| `config/` | 사용자가 확정한 연구 값(정의, 임계값, 표본 필터, 시드). 코드는 여기서 읽는다. 편집 시 승인 창 |
| `.claude/hooks/` | 세션 연속성(compact 전후 저장·복원, Stop 자동 로그, checkpoint 인수인계), 장부 STALE 알림, 알림·상태줄 |
| `.changelog/`, `CHANGELOG.md` | (fileaudit를 쓰면) 자동 생성. **직접 편집 금지**(deny) |
| `.env` / `.env.example` | 비밀은 `.env`에만(git 제외), 키 이름은 `.env.example` |
| {{프로젝트 고유 경로}} | {{내용}} |

## 절대 규칙

1. **비밀을 남기지 않는다.** 비밀번호·키·접속 정보는 stdout·로그·보고서·산출물·커밋 어디에도 쓰지 않는다. `.env`를 열어 읽지 않는다(코드가 환경변수로 읽는다).
2. **원천은 읽기만 한다.** {{원천 데이터·시스템 목록과 허용 동작. 예: DB는 SELECT만}}. 가공본은 새 파일로 쓴다.
3. **종결된 단계의 산출물과 보고서는 고치지 않는다.** 정정은 새 파일(또는 새 ADR)로 하고 옛 것에는 정정 표시만 남긴다.
4. **산출물은 지정된 위치에만 둔다.** 지시서가 정한 경로, 사람이 읽는 보고서는 `reports/`. 시험·임시 파일은 scratchpad나 `explorations/`에 두고 저장소 루트에 만들지 않는다(`.claude/rules/repo-hygiene.md`).
5. **실행 세션은 설계 판단을 하지 않는다.** 해석이 갈리는 지점은 "판단 필요"로 목록만 만들고 결론은 설계 세션 몫이다. 지시서의 "멈추고 보고할 지점"에 걸리면 그 자리에서 멈춘다.
6. **요청한 것만 한다.**
   - 연구 내용: 사용자 동의 없이 새 실험·범위 확장·정의/임계값 변경을 하지 않는다. 지시서에 없는 아이디어는 보고서 "새로 생긴 선택지"에 제안으로만 적는다.
   - 연구 외 작업: 요청하지 않은 스크립트·리팩터링·문서·패키지 설치·스타일 변경은 작은 것도 먼저 묻는다. 가치 있어 보이면 답변 끝에 제안으로 나열한다.
   - 예외(정합성 갱신): 바꾼 이름·경로·절 번호를 가리키는 문서와 규칙이 요구하는 기록(STATUS, 서술 로그, 목록 README)은 함께 고치고, 마지막 보고에 "함께 고친 곳"으로 적는다.
7. **확정된 결정(ADR)을 바꾸려면 사용자 확인 후 새 ADR을 쓴다.** 기존 ADR은 삭제·덮어쓰기 하지 않고 상태만 `대체됨`으로 고친다.
8. **자동 생성 파일(`.changelog/`, `CHANGELOG.md`)을 직접 편집하지 않는다.**
9. **git**: 커밋·푸시는 사용자가 요청할 때만(push는 요청받아도 승인 창을 거치고, 강제 push·원격 브랜치 삭제는 거부). 커밋은 현재 브랜치에 하고, 브랜치·PR은 사용자가 요청할 때만 만든다. 커밋 메시지는 "무엇을"과 "왜"를 둘 다 쓰고, 큰 결정이면 ADR 번호를 적는다. 승인 대상(ask) 파일(`config/`, ADR, `docs/claims/`, 시도 기록, `.claude/` 설정·hooks·rules, `.githooks/`)은 편집 도구로만 고치고 Bash로 우회하지 않는다. pre-commit이 막으면 고쳐서 다시 커밋한다. `--no-verify`는 사용자에게 묻지 않고 쓰지 않는다.
10. **보고서의 수치는 원시 산출물과 대조한 뒤 쓴다.** 부록 A 대조 표에 `경로#키`를 적고 `tools/check_numbers.py`를 통과시킨다. 대조하지 않은 수치는 "미검증"으로 표시한다. 실행 세션의 보고서에도 틀린 결론이 들어갈 수 있다. 결정이나 보고서에 들어가는 숫자는 그 숫자를 출력하는 명령·파일에서 가져온다(눈으로 읽은 터미널 값 금지). 대화 중 방향을 잡는 숫자는 예외.
11. **도메인 사실(컬럼 의미, 생성 규칙)을 데이터로 역추정하지 않는다.** 2 - 3회 확인해도 모르면 멈추고 질문 목록으로 보고한다.
12. **기존 코드를 재사용하면, 결과를 판정에 쓰기 전에 구현을 검수한다**(기존 결과 재현 또는 독립 재계산).
13. {{프로젝트 고유 규칙. 데이터 단위·금지 컬럼·쿼리 금지 시간대 등을 한 줄씩. 없으면 삭제}}

## 작업 단계별 절차의 무게

| 단계 | 위치 | Claude 재량 | 절차 |
|---|---|---|---|
| 탐색 | `explorations/` | 분석 시도는 자유(정의·임계값 시험 포함, 결과에 "탐색, 정의 X로 시험" 표시). 가설을 새로 세워 검정하지는 않는다 | 상태 보고, 탐색 README·SESSION_LOG. 계획 규칙 (b)·지시서·보고서·수치 대조 불요 |
| 가설 실험 | `stages/` | 지시서·명세대로 | 명세, 계획/지시서, 합격 기준, 보고서, 수치 대조, (필요하면) 사전등록 |
| 논문·공유 | 원고·발표 폴더 | 문장·형식만 | 위 절차 + 주장 출처·인용 검증 |

- 대화로 시킨 작업은 어느 단계인지 먼저 말하고 확인받는다.
- **상태 보고는 어느 단계에서도 생략하지 않는다.** 도달한 상태만 말한다: 수정됨(작업 트리) / 검증됨(검사를 **돌려서** 통과) / 커밋됨. "구현했으니 통과할 것"은 검증됨이 아니다. 돌리지 못한 검사는 통과가 아니다.
- **산출물이 올라가면 절차도 올라간다.** 탐색 결과가 보고서·논문·발표에 들어가려면 그 전에 가설 실험 절차(재현, 사용자 승인)를 거친다.
- `.claude/rules/`의 `검수: 미검수` 규칙은 **점검 질문으로만** 쓴다. 규칙을 근거로 방법을 정해 진행하지 않는다.

## 역할 분담

{{한 사람이 설계와 실행을 모두 하는 프로젝트면 이 절을 줄이되, 규칙 5(실행하다가 설계를 바꾸지 않는다)는 유지한다.}}

- **설계 세션(Cowork, 권장 Opus)**: 단계 계획, 자기완결적 지시서 작성, 결과 해석, 판정, ADR 작성, (fileaudit를 쓰면) `snapshot`·`diff --commit`.
- **실행 세션(Claude Code, 권장 Sonnet)**: 지시서대로 실행하고 산출물·보고서를 쓴다. 설계 판단 금지. (fileaudit를 쓰면) `record`만 한다.
- **사용자**: 실험·단계 진행 결정, 승인, 커밋·푸시.
- **한 단계 = 한 세션.** 단계를 마친 세션에서 다음 단계로 이어가지 않는다(대화 기록이 토큰을 먹고 맥락이 섞인다). 인수인계는 지시서·보고서·STATUS.md로 한다.

## 변경 이력

- 기본 기록은 git 이력과 Stop hook 자동 세션 로그다. `tools/fileaudit.py`("에이전트가 바꿨다고 말한 것 vs 실제로 바뀐 것" 검증)는 **선택**이다. 지시서 작업을 다른 세션·모델에 맡겨 검증하고 싶을 때 쓴다.
- 쓸 때는 `snapshot`·`diff --commit`은 설계 세션만, 실행 세션은 `record`만 한다(`snapshot`이 기준점을 덮어쓰기 때문). 절차는 `.claude/skills/fileaudit`.
- 결정은 ADR, 결과는 보고서, 상태는 STATUS.md. 한 사실을 여러 곳에 적지 않고 링크한다.

## 계획·세션 기록

- **계획**: 다음 작업은 plan mode로 계획을 세워 승인받는다. (a) 3개를 넘는 파일을 바꾸거나 산출물 내용을 바꾸는 작업, (b) 가설·모형 명세·표본·변수 정의·전처리 규칙·결과 해석을 건드리는 작업(파일 1개라도). 승인 뒤 계획 파일 이름을 `docs/plans/YYYY-MM-DD_한국어-설명.md`로 바꾸고 Status를 `APPROVED`로, 끝나면 `COMPLETED`로 고친다.
- **승인은 계획 범위까지만**: 실행 중 계획에 없던 연구 판단(정의, 임계값, 해석 등)이 생기면 멈추고 묻는다.
- **명세**: (b)에 해당하면서 요청이 모호하면 계획 전에 `docs/specs/`에 명세를 쓰고 승인받는다. 연구 설계 항목은 `ASSUMED` 없이 `CLEAR`/`BLOCKED`만(`docs/specs/README.md`). 연구 아이디어 전체를 정리할 때는 `/interview-me`.
- **세션 복구**: 새 세션이나 compact 뒤에는 최근 계획과 git 상태를 확인하고, 이해한 현재 작업을 먼저 말한다.
- **서술 로그**: 사용자가 결정하거나 교정하면 그 자리에서 `docs/session_logs/YYYY-MM-DD_한국어-설명.md`에 `- 결정: …` 또는 `- 교정: …` 한 줄을 덧붙인다(형식은 `docs/session_logs/README.md`). 자동 로그(`*_auto.md`)는 손대지 않는다.
- **기억**: 프로젝트 교훈은 `MEMORY.md`(아래에서 불러옴, 사용자 승인분만). Claude 자동 메모리에는 연구 판단(정의, 임계값, 해석)과 데이터 사실을 쓰지 않는다. 자동 메모리 내용이 지시서·ADR·`config/`와 다르면 그쪽을 따른다.
- **인수인계**: 단계 중간에 멈출 때는 `/checkpoint`(사용자만 실행, Claude는 제안만), 단계 종료는 보고서와 STATUS.md.
- hooks가 넣어 주는 복원·인수인계 내용은 과거 기록이다. 현재 파일·git 상태와 대조한 뒤 행동한다.
- 단계를 마칠 때 `python tools/lint_docs.py`(목록·상태·표기·무결성), `python tools/check_numbers.py reports/<보고서>.md`(수치 대조), 바꾼 코드·원고에 `python tools/quality_check.py <파일>`을 돌린다. pre-commit을 설치했으면 커밋 때 자동으로 돈다. `tools/`나 `.claude/hooks/`를 고쳤으면 `python tools/selftest.py`.

## 문서 표기 규칙 (사용자 지시, 모든 마크다운)

- 단순 범위는 " - "(예: 1 - 3, 5 - 30분), 날짜 기간은 " \~ "(예: 09-29 \~ 30, 2025-01 \~ 2025-12)로 쓴다. 이스케이프하지 않은 물결표(`~`)는 쓰지 않는다(마크다운 취소선 오작동 방지). 문서를 고쳐 쓸 때는 그 안의 물결표도 바꾼다.
- 수식은 LaTeX로 쓴다.
- 보고서 말투: 쉬운 말, 처음 나오는 전문 용어는 한 문장으로 풀이, 숫자에는 비교 기준을 함께 적는다.

## 워크플로 (스킬로 분리)

반복 절차는 여기 적지 않고 스킬로 둔다.

- **준비·기록**: `init-project`(1회 초기화), `checkpoint`(단계 중간 인수인계, 사용자 실행), `write-adr`, `write-report`, `fileaudit`, `capture-environment`(환경 기록), `learn`·`promote-memory`(교훈 → 스킬·`MEMORY.md`, 사용자 실행).
- **설계**: `interview-me`(사용자 생각 → 연구 명세), `research-ideation`(Claude가 가설·질문 제안, 채택은 사용자), `lit-review`(Zotero → 웹 문헌 조사), `challenge`(명세 반론), `preregister`(명세 → 사전등록 ADR), `power-analysis`, `simulation-study`.
- **실행·진단**: `run-stage-instructions`(지시서 실행), `diagnose`(틀린 숫자 원인 찾기), `differential-audit`(두 구현 비교).
- **검증**: `audit-claims`(숫자 장부), `verify-claims`(인용·사실), `check-writing`(문체·교정), `review-paper`(병렬 검토), `adjudicate-review`(받은 의견 판정).
- **원고·공유**: `respond-to-referees`, `replication-package`, `submission-disclosures`, `voice-profile`(문체 프로필), `deep-audit`, `oracle-review`(외부 모델 심사, 사용자 실행), `disclosure-check`(제한 데이터 출력 점검).
- **발표·강의**: `teach-from-paper`(논문 → 발표 설계), `create-lecture`(Beamer), `translate-to-quarto`, `compile-latex`(원고·발표), `qa-quarto`, `slide-excellence`, `visual-audit`, `pedagogy-review`, `new-diagram`, `extract-tikz`, `deploy`(→ `site/`), `verify-artifact`(보내기 전 확인), `syllabus`, `scaffold-exercises`, `respond-to-eval`.
- **운영**: `commit`(요청 시만, 브랜치 없음), `verify`(커밋 전 관문), `blast-radius`(공유 값·함수 변경의 영향 실행), `context-status`, `permission-check`, `new-skill`. 다른 하네스용 복사본은 `python tools/sync_agent_skills.py`(원할 때만).
- 에이전트(`.claude/agents/`): 연구 검토 `methods-reviewer`, `claim-verifier`, `python-reviewer`, `sim-reviewer`, `prose-reviewer`, `domain-reviewer` / 발표 `slide-auditor`, `pedagogy-reviewer`, `tikz-reviewer`, `quarto-critic`, `quarto-fixer`(배치·형식만 자동 수정, 숫자·주장은 보고만), `beamer-translator`, `verifier`.
- {{프로젝트 고유 스킬}}

## 프로젝트 기억

@MEMORY.md

# Compact instructions

Compact 시 **남길 것**: 현재 단계와 목표, 이번 세션에서 만들거나 고친 파일의 전체 경로, 확정된 결정과 "판단 필요"로 남은 미결 사항(설계 세션 몫인지 명시), 다음에 할 일(막힌 지점 포함).

Compact 시 **버릴 것**: 중간 탐색 로그(시행착오 쿼리·실패한 시도·디버깅 원시 출력), 정본 문서에 이미 있는 사실의 재서술(경로만 남긴다), 파일 전체 내용 재인용(경로와 줄 범위로 대체).
