# tools — 검증 도구

모든 도구가 Python 3.9+ 표준 라이브러리만 쓰며 Windows/Linux에서 같게 동작한다. 저장소 루트는 `tools/`의 부모이고 `--root`로 바꿀 수 있다. (Windows에서 `python`이 없으면 `py` 또는 `venv\Scripts\python.exe`.)
**전부 점검 도구다.** 단계 마무리 체크리스트(`stages/TEMPLATE_INSTRUCTIONS.md`)에 넣어 두었고, pre-commit을 설치하면 커밋 때 자동으로 돈다(아래 `precommit.py`).

| 도구 | 한 줄 | 담당 |
|---|---|---|
| `fileaudit.py` | 에이전트가 바꿨다고 한 파일 vs 실제로 바뀐 파일(**선택**: 위임 작업을 검증할 때) | 설계 세션 snapshot·diff, 실행 세션 record |
| `lint_docs.py` | 문서 목록·상태·표기의 정합성 | 단계 마무리 때 아무 세션 |
| `check_numbers.py` | 보고서 수치·주장 장부 vs 원시 산출물 | 보고서를 쓴 세션이 통과시키고, 설계 세션이 다시 돌린다. 장부는 `/audit-claims` |
| `quality_check.py` | 파일별 만듦새(코드·노트북·원고) | 바꾼 파일에 아무 세션, pre-commit |
| `selftest.py` | 검사 도구 자체 시험 | `tools/`·`.claude/hooks/`를 고친 세션, pre-commit |
| `precommit.py` | 커밋 전 점검 묶음 | git pre-commit(선택 설치) |
| `slide_qa.py` | Quarto RevealJS를 헤드리스 크롬으로 열어 슬라이드별 넘침 측정, 스크린샷(`qa/slide-qa/`). Playwright 필요 | `/qa-quarto`, `/visual-audit` |
| `beamer_qa.py` | Beamer PDF 쪽별 그림·프레임 대응·로그 경고(`qa/beamer-qa/`). poppler 필요 | `/visual-audit`, `/slide-excellence` |
| `check_tikz_prevention.py`, `check_palette_sync.py` | TikZ 예방 규칙, Beamer·Quarto 색 팔레트 일치 | `/new-diagram`, `/extract-tikz` |
| `sync_to_site.py`, `stamp_render.py` | `site/`로 배포(렌더 결과·PDF·그림, 코드는 `--with-code`일 때만), 배포본마다 원본·자기 해시 기록(`site/.render-stamps`) | `/deploy` |
| `sync_agent_skills.py` | 다른 하네스용 스킬 복사본(`.agents/skills/`)과 `AGENTS.md` 생성, `--check`로 낡음 확인 | 사용자가 원할 때 |

앞의 표준 라이브러리 원칙의 예외: `slide_qa.py`는 Playwright, `beamer_qa.py`·`/extract-tikz`는 외부 프로그램(poppler, `pdf2svg`)을 쓴다. 없으면 "실행 불가"(종료 코드 2)로 알리고 통과로 치지 않는다.

---

## fileaudit.py — 파일 변경 검증

여러 세션·서브에이전트에 작업을 맡긴 뒤, 실제로 디스크에서 무엇이 바뀌었는지를 **검증된 사실**로 남긴다. 에이전트가 "이 파일을 고쳤다"고 말하는 것과 실제로 파일 해시가 바뀐 것은 다르다. 이 도구는 후자만 "검증됨"으로 기록한다. 담당과 절차는 `.claude/skills/fileaudit`.

```
python tools/fileaudit.py snapshot
python tools/fileaudit.py diff --label "<라벨>" --actor "<누가>" --reason "<왜>"            # dry run
python tools/fileaudit.py diff --label "<라벨>" --actor "<누가>" --reason "<왜>" --commit   # 기록
python tools/fileaudit.py record --label "<라벨>" --actor "<누가>" --reason "<왜>" --files "a,b" --note "<메모>"
```

상태 파일(`.changelog/`)과 `CHANGELOG.md`는 이 도구가 쓴다. 직접 편집하지 않는다.

```
.changelog/
├── inventory.tsv         현재 baseline
├── inventory.prev.tsv    직전 baseline
└── runs/
    ├── <UTC>_<label>.json         diff --commit 결과 (kind: verified)
    └── <UTC>_<label>.claim.json   record 결과 (kind: claim, 에이전트 본인의 주장)
```

- 스캔 제외: `venv/`, `.git/`, `.changelog/`, `__pycache__/`, `node_modules/`, `.ipynb_checkpoints/`, `*.pyc`, `.DS_Store`, `Thumbs.db`, `.env`(`.env.example`은 포함).
- 8MB 이하 파일은 sha256, 초과 파일은 크기와 mtime만 기록한다.
- **한계**: 파일이 바뀌었는지만 확인한다. 내용이 옳은지는 확인하지 않는다(그건 `check_numbers.py`와 구현 검수 몫). 8MB 이하 파일은 전부 해시하므로 데이터 파일이 많은 폴더가 저장소 안에 있으면 스캔이 느려질 수 있다. 큰 데이터는 저장소 밖에 두거나 `EXCLUDED_DIR_NAMES`에 추가한다.

---

## lint_docs.py — 문서 정합성 린터

```
python tools/lint_docs.py [--root DIR] [--strict] [--stale-days N] [--only CODE[,CODE...]] [--json]
```

한 건당 한 줄 `[ERROR|WARN|INFO] 코드 경로:줄 메시지`로 나오고 마지막에 요약이 붙는다. 종료 코드: ERROR가 있으면 1(`--strict`이면 WARN도 1), 정상 0, 사용법 오류 2. `--stale-days`는 낡음 허용 일수(기본 3).

| 코드 | 수준 | 무엇을 잡나 |
|---|---|---|
| `TILDE` | ERROR | 이스케이프하지 않은 물결표(`~`). 코드 블록·코드 스팬·`\~`는 제외 |
| `PLACEHOLDER` | WARN (`{{미정 ...}}`은 INFO) | 채우지 않은 `{{...}}`. `.claude/`, 파일명에 `TEMPLATE`가 든 파일은 제외 |
| `ADR-INDEX` | ERROR | ADR 파일이 `docs/decisions/README.md` 목록에 없거나, 목록 행의 파일이 없음 |
| `ADR-DUP` / `ADR-GAP` | ERROR / WARN | ADR 번호 중복 / 번호 빠짐 |
| `ADR-STATUS` | ERROR | 파일의 `- 상태:`와 목록의 상태가 다름(앞 토큰 기준. `대체됨(→ NNNN)`은 번호까지) |
| `ADR-SUPERSEDE` | ERROR | `대체됨(→ NNNN)`의 대상 ADR이 없음(`저장소명:NNNN`은 제외) |
| `ADR-LONG` | WARN | 목록 한 줄이 220자 초과(목록은 결정 한 문장) |
| `RPT-NAME` / `RPT-INDEX` | WARN / ERROR | 보고서 파일명 규칙 위반 / `reports/README.md` 목록과 실제 파일 불일치(양방향) |
| `STALE-STATUS` | WARN | `docs/STATUS.md`의 "최종 갱신"이 가장 새로운 보고서 파일명 날짜·ADR 날짜·`.changelog` 기록 시각보다 `--stale-days` 넘게 이전 |
| `STALE-CHANGELOG` | WARN | `.changelog/runs`에서 claim(`record`)이 검증 기록(`diff --commit`)보다 `--stale-days` 넘게 새롭거나 검증 기록이 0건 |
| `CLAUDE-LEN` / `CLAUDE-DATE` | WARN | CLAUDE.md가 150줄 초과 / 날짜가 적힌 줄이 있음("# Compact instructions" 절 제외) |
| `ENV-IGNORE` | ERROR | `.gitignore`가 없거나 `.env` 줄이 없음 |
| `ENV-EXAMPLE` | WARN | `.env.example`에 값이 든 줄(출력에는 키 이름만 나온다) |
| `SKILL-INDEX` | WARN / ERROR | 스킬 폴더 이름이 CLAUDE.md에 없음 / CLAUDE.md 목록(`- **`이름`**`)의 스킬 폴더가 없음 |
| `RULE-PATHS` / `RULE-REVIEW` / `RULE-INDEX` | ERROR / WARN / WARN·ERROR | 규칙에 `paths:` 없음 / `검수:` 표시 없음 / `rules/README.md` 표와 파일 불일치 |
| `HOOK-FILE` | ERROR | `settings.json`에 등록된 hook 스크립트가 없음, JSON 오류 |
| `LINK` | ERROR | 깨진 상대 링크(`tools/fixtures/`, `.claude/references/` 제외) |
| `HYGIENE` | WARN | 임시 파일, 50MB 넘는 파일 |
| `SPEC-BLOCKED` | ERROR | `APPROVED` 명세에 `BLOCKED` 칸이 남음 |
| `CLAIMS-STALE` | WARN | 주장 장부의 출처·스크립트가 확인 날짜 뒤에 바뀜 |
| `MEMORY-FORMAT` | WARN / INFO | `[LEARN:분류]` 분류·`→`·끝 날짜 형식 / 항목 30개 초과 |
| `EXPLORE-INDEX` | WARN | `explorations/README.md` 표와 탐색 폴더 불일치, 보관 이름이 `ARCHIVE/` 밖에 있음 |
| `PREREG-CONFIG` | ERROR / WARN | `확정` 사전등록 ADR의 "고정 값"이 `config/` 실제 값과 다르거나 키·파일이 없음 / 읽지 못함(YAML인데 PyYAML 없음, TOML인데 Python 3.11 미만) — 대조하지 못한 것은 통과가 아님 |
| `SKILL-SPEC` / `AGENT-SPEC` | ERROR / WARN | 스킬·에이전트 머리말: `name`이 폴더·파일 이름과 다름, 형식 위반, `description` 없음·1024자 초과 / 본문 500줄 초과, 읽히지 않는 필드, 에이전트 `tools` 없음 |
| `ROOT-FILES` | WARN | 저장소 루트에 허용 목록 밖 파일(`.claude/rules/repo-hygiene.md`) |
| `REGISTRY` | ERROR / WARN | `trial_registry.csv`의 커밋된 줄이 바뀌거나 지워짐(덧붙이기만 허용) / 머리 행·열 수·상태 값(kept·dropped·failed)이 표준과 다름 |

**한계**: 마크다운 파서가 아니라 줄 단위 규칙이다. 들여쓴 코드 블록·HTML 주석 안의 `~`·`{{`는 구분하지 못하고, 코드 스팬 안의 `|`는 표 칸을 가른다. 문서 내용이 옳은지, STATUS.md의 상태 값이 사실인지는 확인하지 못한다.

---

## check_numbers.py — 보고서 수치를 원시 산출물과 대조

```
python tools/check_numbers.py [보고서.md ...] [--root DIR] [--require-all] [--no-coverage] [--json]
```

보고서 부록 A("수치 대조") 표를 읽어, 각 행이 가리키는 원시 산출물을 다시 읽고 보고서에 적힌 수와 맞는지 확인한다. 보고서를 지정하지 않으면 `reports/`의 날짜 붙은 `*.md`를 전부 본다. 종료 코드: 불일치·원천 오류가 있으면 1, 정상 0, 사용법 오류 2. `--require-all`이면 미검증·파싱 불가·표 없음도 1.

**표 형식** (`reports/TEMPLATE.md` 부록 A):

| 보고서 수치 | 원시 산출물(경로, 키) | 대조 결과 |
|---|---|---|
| 0.044 | `stages/s1/outputs/summary.json#main.beta[0].t` | |
| 44.4% | `stages/s1/outputs/x.csv#mean[group=KW]` | |

- **보고서 수치**: 첫 숫자 하나만 본다. 유니코드 마이너스(`−`), 천 단위 쉼표, `+`, `%`, 과학 표기(`4.4e-6`)를 읽는다. 소수점 자릿수가 허용 오차를 정한다(0.044는 ±0.0005).
- **원시 산출물**: `경로#키`. JSON은 점과 `[번호]`로(`a.b[0].c`, 점이 든 키는 `["a.b"]`), CSV·TSV는 `열[행]`(행은 0부터 센 번호 또는 `다른열=값`). 경로는 `/`와 `\` 모두 받는다. 단위가 다르면 뒤에 ` *100`(또는 ` /100`). 칸이 비었거나 `-`이거나 대조 결과가 `미검증`이면 미검증이다.
- **`%`가 붙은 수치**에 곱셈 표시가 없으면 원값과 100배 값 중 맞는 쪽을 받고 어느 쪽이 맞았는지 적는다.

**판정**: `일치` / `불일치`(두 값을 함께 표시) / `원천 오류`(파일 없음, 키 없음, 숫자 아님, 루트 밖 경로, 행이 둘 이상 해당) / `미검증` / `파싱 불가`. 사람이 대조 결과 칸에 `일치`라고 썼는데 실제로 불일치면 "보고서의 대조 결과 주장과 다름"으로 따로 표시한다.

**COVERAGE 경고**: "한 줄 요약"부터 다음 `## ` 제목 전까지(핵심 표 포함)에 나온 의미 있는 수치(소수점 또는 `%`가 있거나 4자리 이상)가 대조 표에 없으면 알려 준다. 연도·날짜·ADR 번호(0042 같은 앞자리 0)·코드 스팬·파일명·링크 주소 안의 숫자는 제외한다. `--no-coverage`로 끈다.

**한계**: 표에 올린 수치만 본다(중요한 수치를 표에 안 올리면 COVERAGE는 요약·핵심 표 범위에서만 잡는다). 해석이 맞는지는 모른다. JSON·CSV·TSV만 읽는다(parquet·xlsx는 내보낸 파일을 가리킨다). 한 칸에 수치가 여러 개면 첫 숫자만 본다.

---

### 주장 장부 모드

`docs/claims/*.md` 장부(형식은 `docs/claims/README.md`, `TEMPLATE.md`)를 주면, 또는 인자 없이 돌리면 장부도 본다.

```
python tools/check_numbers.py docs/claims/paper.md      # 수직·수평·STALE
python tools/check_numbers.py --stale-only               # 값은 읽지 않고 STALE만, 있으면 종료 코드 1(예약 실행용)
```

- **수직**: 주장 표의 값을 출처 `경로#키`와 대조. 허용 오차 칸이 비면 값의 자릿수, `exact`면 0, 숫자면 그 절대 오차. `%` 처리는 부록 A와 같다.
- **수평**: 표시 표의 파일에서 표지(`0.342<!--C1-->`, `\claim{C1}{0.342}`)를 찾아, 그 표시의 자릿수로 장부 값과 비교. 표지가 없으면 FAIL(NOT_FOUND). 장부에 없는 표지는 WARN.
- **STALE**: 출처 파일이나 스크립트의 수정 시각이 확인 날짜(그날 끝)보다 나중. 경고이고, `--stale-only`에서만 실패.
- **EXPLAINED**: 수직 FAIL이면서 장부 상태 칸이 `EXPLAINED`이고 메모가 있을 때만. 수평 FAIL과 원천 오류는 EXPLAINED가 되지 않는다.
- 종료 코드: FAIL이 있으면 1(`--require-all`이면 UNVERIFIED도).

---

## quality_check.py — 파일별 만듦새

```
python tools/quality_check.py [FILE ...] [--staged] [--json]
```

점수·문턱 없이 문제 목록과 심각도(치명·주요·경미)를 낸다. 치명이 있으면 종료 코드 1. 파일을 주지 않으면 저장소의 추적·미추적 파일 전체(`tools/fixtures/`, `.claude/`, `docs/claims/` 제외).

| 대상 | 코드 | 심각도 | 근거 |
|---|---|---|---|
| `.py` | SYNTAX 문법 오류 | 치명 | |
| | ABS-PATH 절대·홈 경로 | 주요 | R1 |
| | NO-SEED 난수를 쓰는데 시드 흔적 없음 | 주요 | R1 |
| | NO-SAVE `stages/` 스크립트가 결과를 파일로 저장하지 않음 | 경미 | R1, 법칙 18 |
| | HARDCODED `threshold=0.35`처럼 연구 값으로 보이는 숫자 인자 | 경미 | R1 |
| `.ipynb` | NB-ORDER 실행 순서 뒤섞임, NB-ERROR 오류 출력 | 주요 | R8 |
| `.md` `.qmd` `.tex` | CITE `.bib`에 없는 인용 키(`[@key]`, `\cite{}`) | 치명(`.bib`가 없으면 주요) | |
| | MARK 장부에 없는 표지 | 치명 | `docs/claims/` |
| `.bib` | BIB-DUP 중복 키 | 주요 | |
| (공통) | 파일 이름에 `TEMPLATE`가 든 양식과 `templates/`는 전체 실행에서 제외. LaTeX 주석(`%`) 속 표지·인용은 세지 않음 | | |
| | BIB-FIELD 항목 종류별 필수 필드 없음(article: author·title·journal·year 등) | 경미 | |
| | BIB-UNUSED 어느 원고도 인용하지 않음 | 경미 | |

`explorations/` 아래 파일은 치명을 주요로 낮춘다(SYNTAX 제외, R12). 비밀 점검은 pre-commit이 따로 하므로 탐색 폴더에서도 막힌다.

한계: 휴리스틱이다. 시드·저장 점검은 흔적을 찾을 뿐 옳은지 모른다. 컴파일은 하지 않는다.

---

## selftest.py — 검사 도구 자체 시험 (가벼운 vaccinate)

```
python tools/selftest.py [-v]
```

검사기를 믿기 전에 검사기를 시험한다. `tools/fixtures/<도구>/seeded`에는 오류를 일부러 심고, `clean`에는 깨끗한 예제를 둔다. 심은 오류를 모두 잡고 깨끗한 것은 통과시켜야 PASS다. 함께 보는 것: hooks의 fail-open(깨진 입력에도 종료 코드 0)과 발동(`claims_watch`, `statusline`), `settings.json`에 등록된 hook 파일 존재, pre-commit의 비밀 차단(값을 출력하지 않는지), 한글·공백 경로·CRLF·BOM.

- **언제**: `tools/`나 `.claude/hooks/`를 고친 뒤. pre-commit이 그런 커밋에서 자동으로 돌린다.
- 검사 항목을 늘리면 예제에도 그 오류를 하나 심는다(심지 않은 오류는 시험되지 않는다).
- LLM 기반 검사(`/verify-claims`)는 여기서 시험하지 않는다. 스킬 문서의 "검사기 점검" 절차를 따른다.

---

## precommit.py — 커밋 전 점검

설치(컴퓨터마다 한 번, 선택): `git config core.hooksPath .githooks`. `.githooks/pre-commit`이 `python3` 또는 `python`으로 이 파일을 부른다.

| 막음(종료 코드 1) | 경고만 |
|---|---|
| 비밀 파일(`.env` 계열, `*.pem`, `*.key`, `credentials*`; `.env.example` 제외)·비밀 패턴(개인 키, AWS·Anthropic·OpenAI·GitHub·Slack·Google 키 모양, 코드에 박힌 password·token). 값은 출력하지 않는다 | 장부 STALE |
| `lint_docs.py` ERROR | 50MB 넘는 파일(`PRECOMMIT_MAX_MB`로 조정) |
| 스테이징된 파일의 `quality_check.py` 치명 | lint WARN, quality 주요·경미 |
| 장부 FAIL | |
| `tools/`·`.claude/hooks/`를 고친 커밋에서 `selftest.py` 실패 | |

우회는 `git commit --no-verify`뿐이다. Claude는 사용자에게 묻지 않고 쓰지 않는다(`settings.json` ask). 한계: 비밀 검사 외의 점검은 작업 트리 기준이라, 스테이징하지 않은 변경까지 함께 본다.

---

## 새 도구를 추가할 때

- 표준 라이브러리만 쓰고 Windows/Linux에서 같게 동작하게 한다.
- 이 파일에 한 단락 추가하고, 누가 언제 돌리는지 단계 마무리 체크리스트(`stages/TEMPLATE_INSTRUCTIONS.md`)나 `.claude/skills/`에 적는다.
- "에이전트의 주장"과 "도구가 확인한 사실"을 출력에서 구분한다.
- 비밀 값은 출력하지 않는다(키 이름만).
