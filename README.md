# claude-project-template

Claude Code로 **연구 프로젝트**(데이터 분석, 가설 실험, 논문, 발표)를 할 때 쓰는 작업 방식 템플릿이다. 연구의 결정권은 사용자에게 두고, Claude는 그 결정을 기록·실행·검증하는 쪽을 맡는다. Python 전용, 한국어 문서, 혼자 작업하며 git은 이력·보관용으로 쓰는 환경을 기준으로 만들었다.

> 이 README는 **템플릿 안내문**이다. 새 프로젝트로 복사한 뒤 `init-project` 스킬이 프로젝트용 README로 바꾼다.

**차례**
- 바로 쓰기: [1. 시작하기](#1-시작하기-초기-설정과-초기-선택) · [2. 일하는 법](#2-일하는-법-무엇을-말하면-되나) · [3. 꼭 알아 둘 점](#3-꼭-알아-둘-점)
- 자세히: [4. 연구 파이프라인](#4-연구-파이프라인) · [5. 단계별 기능과 도구](#5-단계별-기능과-도구) · [6. 산출물과 이력 관리](#6-산출물과-이력-관리) · [7. 참고](#7-참고)

---

## 1. 시작하기: 초기 설정과 초기 선택

### 1.1 복사

PowerShell에서(`<새프로젝트>`를 바꾼다. `robocopy`는 종료 코드 1이 "복사 성공"이다):

```
mkdir C:\Users\user\Desktop\<새프로젝트>
robocopy C:\Users\user\Desktop\claude-project-template C:\Users\user\Desktop\<새프로젝트> /E /XD .git .changelog qa
```

### 1.2 초기화 요청

새 폴더에서 `claude`를 실행하고 붙여넣는다. 아는 항목만 채우면 나머지는 Claude가 묻는다.

```
이 폴더는 claude-project-template을 복사한 새 프로젝트야.
init-project 스킬 절차대로 초기화해줘.

- 프로젝트 이름:
- 목적(한 - 두 문장):
- 성공 기준:
- 비목표(하지 않을 것):
- 읽기 전용으로만 다룰 원천 데이터·시스템(없으면 "없음"):
- 이 프로젝트 고유의 절대 규칙(알고 있는 것만):

비어 있는 항목은 추측하지 말고 물어봐. 커밋과 git init은 내가 시킬 때만 해줘.
```

### 1.3 `init-project`가 묻는 초기 선택

| 선택 | 선택지 | 영향 |
|---|---|---|
| 연구 유형(복수) | 텍스트, 네트워크, 인과·계량, LLM 주석 | 안 쓰는 방법 규칙(R4 - R7)을 지운다 |
| 설계·실행 세션 분리 | 나눈다(기본) / 한 세션 | 나누지 않으면 CLAUDE.md "역할 분담"을 줄인다(규칙 5는 유지) |
| 사전등록 | 쓴다(기본) / 지운다 | 가설 검정이 없으면 양식과 시도 기록부를 지울 수 있다. 쓸 절차 7개는 첫 `/preregister` 때 고른다 |
| `config/` 형식 | YAML / JSON / TOML | YAML이면 PyYAML 필요(없으면 사전등록 대조가 경고로 남음) |
| 원천 데이터 위치 | `data/raw/`(기본) / 다른 경로 | deny 규칙과 R2 규칙의 경로를 맞춘다 |
| 제한 데이터 여부 | 개인 정보, 행정 자료, 저작권 코퍼스 | 공개 전 점검(`/disclosure-check`), 재현 패키지에서 제외 |
| git | `git init` 할지 | 자동 세션 로그 hook은 git 저장소에서만 동작 |
| pre-commit | 설치할지(`git config core.hooksPath .githooks`) | 커밋 때 점검 자동 실행. **컴퓨터마다** 다시 설치 |
| 외부 도구 | Zotero MCP, `phd-skills`, `openalex`, XeLaTeX(kotex), Quarto, poppler, Playwright | 있는지 표로 보고, 원하면 설치. 없어도 템플릿은 동작 |
| 발표 사용 여부 | 쓴다 / 안 쓴다 | 안 쓰면 `Slides/`, `Quarto/`, `Preambles/`, `site/`, `templates/`와 발표 스킬을 지울지 묻는다 |
| fileaudit | 쓴다 / 안 쓴다(기본) | 위임 작업을 해시로 검증하고 싶을 때만 |
| `git push` | 요청 시 승인 후(기본) / 거부 | 막으려면 settings의 ask에 있는 `git push` 두 줄을 deny로 옮긴다. 강제 push는 항상 거부 |
| 안 쓰는 스킬 | 남김(기본) / 지움 | 지울 때는 묻는다 |

### 1.4 초기화 뒤 직접 확인

- `CLAUDE.md`를 읽는다. 개요·절대 규칙이 내 말과 맞는지, 150줄 안팎인지(길수록 매 세션 비용).
- `python tools/lint_docs.py`: 남은 `{{...}}`가 경고로 나온다. ERROR는 고친다.
- `python tools/selftest.py`: 점검 도구가 이 컴퓨터에서 동작하는지.
- 발표를 쓰면 `/compile-latex`로 `Slides/TEMPLATE.tex`, `paper/main.tex`가 컴파일되는지(**아직 실제 환경에서 시험하지 않았다**).
- `.claude/rules/`의 `검수: 미검수` 규칙(R3 - R7, R11)을 읽고, 맞게 고친 뒤 `검수: 사용자 YYYY-MM-DD`로 바꾼다. 그 전까지 이 규칙들은 점검 질문으로만 쓰인다.

---

## 2. 일하는 법: 무엇을 말하면 되나

설정이 끝나면 아래처럼 말로 시킨다. 스킬 이름을 몰라도 된다. 하고 싶은 일을 말하면 Claude가 맞는 절차를 고르고, 연구 판단이 필요한 곳에서 멈춰 묻는다.

### 2.1 상황별로 이렇게 말한다

| 지금 상황 | 이렇게 말한다 (예) | 남는 것 |
|---|---|---|
| 아이디어가 막연하다 | "이 주제로 연구 아이디어를 제안해줘" / "내 생각을 인터뷰로 정리해줘" | `docs/literature/` 아이디어 후보 / `docs/specs/` 연구 명세 |
| 선행연구를 확인하고 싶다 | "○○ 문헌 조사해줘(Zotero 먼저)" | `docs/literature/` 문헌 조사 |
| 설계를 굳히고 싶다 | "이 명세에 반론해줘" → "검정력 계산해줘" → "사전등록 초안 써줘" | 반론 목록, 검정력 문단, `docs/decisions/` 사전등록(제안) |
| 일단 데이터를 만져 보고 싶다 | "○○를 탐색해 보자" | `explorations/<날짜_이름>/` |
| 탐색 결과를 정식으로 쓰고 싶다 | "이 탐색을 졸업시키자" | 졸업 체크리스트 질문들(데이터 분리, `config/` 값, 명세) |
| 정해진 분석을 돌린다 | "다음 단계 지시서 써줘" → (새 세션) "이 지시서를 실행해줘" | `stages/` 지시서·코드·출력, `reports/` 보고서 |
| 숫자가 이상하다 | "왜 이 숫자가 바뀌었는지 찾아줘" | 원인 감사 표(고치는 것은 고른 것만) |
| 원고를 쓴다 | "이 숫자들을 장부에 묶어줘" → "원고 숫자 감사해줘" → "인용 확인해줘" | `docs/claims/` 장부·감사 보고 |
| 원고를 점검받고 싶다 | "원고 리뷰해줘" / "문체 점검해줘" | 검토 보고(판정 없이 질문·문제 목록) |
| 발표를 만든다 | "이 논문으로 20분 학회 발표를 준비해줘" → "Beamer로 만들어줘" | `docs/teaching/` 설계도, `Slides/` |
| 투고·공개한다 | "투고 공개 문구 써줘" / "재현 패키지 만들어줘" / "심사 답변서 써줘" | 공개 문구, 재현 패키지, 답변서 |
| 하루를 마친다 | `/checkpoint` | `docs/checkpoints/` (다음 세션에 자동 전달) |
| 저장하고 싶다 | "커밋해줘" | git 커밋(시킬 때만) |

### 2.2 한 단계를 돌리는 흐름 (가설 실험)

| 순서 | 할 말 (예) |
|---|---|
| 1 | "다음 단계(○○) 지시서를 양식대로 써줘. 멈춤 지점, 사전 정의값, 합격 기준, 소유 경로를 넣어줘." |
| 2 | (새 세션) "`stages/S1_..._INSTRUCTIONS.md`를 `run-stage-instructions`로 실행해줘." |
| 3 | "끝났으면 `write-report`로 보고서를 쓰고 `check_numbers.py`와 `lint_docs.py`를 통과시켜줘." |
| 4 | "S1 결과를 검증하고 '판단이 필요한 것'을 정리해줘." → 결정하면 "`write-adr`로 기록해줘." |
| 5 | "STATUS.md를 갱신해줘." → 필요하면 "커밋해줘." |

중간에 멈춰야 하면(하루 마감, 긴 계산, 모델 전환) `/checkpoint`.

### 2.3 Claude가 멈추고 물을 때

다음에서는 Claude가 진행하지 않고 선택지를 낸다. 고르면 그 결정이 기록된다(`- 결정:` 줄, 필요하면 ADR).

- 정의, 임계값, 표본, 모형 명세, 전처리, 해석을 정하거나 바꿔야 할 때
- 명세에 `BLOCKED` 칸이 남았을 때, 계획에 없던 연구 판단이 생겼을 때
- `config/`, ADR, 주장 장부, 시도 기록부, 설정 파일을 고치려 할 때(승인 창)
- 요청하지 않은 작업(새 스크립트, 패키지 설치, 리팩터)을 하려 할 때

---

## 3. 꼭 알아 둘 점

### 결정과 검증

- **Claude가 "검증됨"이라고 할 때는 검사를 돌린 결과여야 한다.** "통과할 것이다", "구현했으니 맞다"는 검증이 아니다. 돌리지 못한 검사(도구 없음, 컴파일러 없음)는 통과가 아니다.
- **"Claude 제안(미채택)"을 채택하는 것은 사용자다.** 가설·빈틈 제안이 명세에 그대로 들어가 있으면 누가 채택했는지 확인한다.
- **미검수 규칙은 지침이 아니다.** R3 - R7, R11과 한국어 AI 문체 목록은 Claude가 쓴 초안이다. 검수 전까지는 점검 질문으로만 쓰인다.
- **탐색에서 본 데이터로 같은 가설을 확인 검정하지 않는다.** 졸업 체크리스트 4번(데이터 분리)을 건너뛰면 검정 결과가 실제보다 강하게 나온다.
- **사전등록은 커밋해야 시점이 생긴다.** `확정`만 하고 커밋하지 않았으면 사전등록이 아니다.

### 점검 도구의 한계

- 모두 **점검이지 강제가 아니다.** 돌려야 효과가 있다. pre-commit을 설치하면 커밋 때 자동으로 돈다.
- `check_numbers.py`는 표·장부에 올린 숫자만 본다. 올리지 않은 숫자는 모른다. JSON·CSV만 읽는다(parquet·xlsx는 내보내서).
- `quality_check.py`의 시드·저장 점검은 흔적만 본다. 시드가 맞게 걸렸는지는 모른다.
- LLM이 판정하는 스킬(`/verify-claims`, `/review-paper`, `/check-writing` 등)은 selftest로 시험되지 않는다. 가끔 틀린 예를 심어 잡는지 직접 확인한다(각 스킬의 "검사기 점검" 절).
- 설정의 거부·승인 규칙은 실수를 막는 장치이지 보안 경계가 아니다. 셸 명령으로 우회하는 것까지는 막지 못하므로 CLAUDE.md 규칙(비밀, 승인 대상은 편집 도구로만)과 함께 쓴다.

### 환경

- **여러 컴퓨터:** 플러그인(`phd-skills`, `openalex`), Zotero MCP, pre-commit 설치, Claude 자동 메모리는 컴퓨터마다 다르다. `MEMORY.md`와 저장소 파일만 git으로 따라간다. 새 컴퓨터에서는 `init-project` 12 - 13단계(외부 도구, pre-commit)를 다시 한다.
- **Zotero에 서지만 있는 문헌**은 "원문 없음, 내용 미확인"으로 표시된다. 확인하려면 원문을 Zotero에 넣는다.
- **발표 도구는 아직 실제로 시험하지 않았다.** 이 템플릿을 만든 컴퓨터에 XeLaTeX·Quarto·Playwright가 없었다. 첫 발표 때 컴파일·렌더부터 확인한다.
- **GitHub Pages는 반드시 `site/`를 원본으로.** `docs/`로 설정하면 ADR, 세션 로그, 명세가 공개된다.
- **배포·공유 전 제한 데이터 확인.** 원문 코퍼스, 개인 정보가 든 출력은 재현 패키지·`site/`에 넣지 않는다.
- `.gitignore`는 `*.parquet`를 제외하되 `Figures/` 안의 그림 데이터는 예외로 추적한다.

### 비용

- **문서를 쓰는 비용이 든다.** 짧은 일에는 과하다. 탐색 폴더에서 가볍게 하거나, 안 쓰는 부분을 `init-project` 때 줄인다.
- **CLAUDE.md와 MEMORY.md는 매 세션 읽힌다.** 길어지면 비용이 커진다(lint가 150줄, 30항목에서 알린다).
- **검토 에이전트는 토큰을 많이 쓴다.** `/review-paper` 기본 2 - 3개, `--lenses 7`은 7개, `--peer --variance N`은 N+1개, `/promote-memory`는 후보마다 5개. 사용자가 부를 때만 돈다. 에이전트 모델은 대부분 `opus`이고, 쓸 수 없는 환경이면 `model:` 줄을 지우면 세션 모델을 따른다.
- **갱신을 거르면 낡는다.** STATUS.md, ADR 목록, 보고서 목록은 lint가 낡음을 경고할 뿐 갱신을 강제하지 않는다.

---

## 4. 연구 파이프라인

이 템플릿은 연구가 아래 순서로 흘러간다고 가정한다. 모든 단계를 다 거칠 필요는 없다. 탐색만 하다 끝나는 프로젝트도 있고, 발표만 하는 프로젝트도 있다.

```
 ① 아이디어·문헌 ─▶ ② 설계 ─▶ ③ 탐색 ─(졸업)─▶ ④ 가설 실험 ─▶ ⑤ 원고 ─▶ ⑥ 발표·강의 ─▶ ⑦ 투고·공유
       │              │         │                    │              │            │              │
   질문 정리       명세·사전등록  가벼운 시도          지시서·보고서     주장 장부     Beamer→Quarto   재현 패키지
                                                                                              심사 답변
```

| 단계 | 무엇을 하나 | 핵심 산출물 |
|---|---|---|
| ① 아이디어·문헌 | 막연한 관심을 연구 질문으로, 선행연구 확인 | 문헌 조사, 아이디어 후보, 연구 명세 |
| ② 설계 | 가설·추정 대상·표본·정의를 정하고 결과 전에 고정 | 승인된 명세, ADR, 사전등록, 검정력 계산 |
| ③ 탐색 | 정의·임계값을 바꿔 가며 가볍게 시도 | 탐색 폴더(README, 진행 기록) |
| ④ 가설 실험 | 정해진 설계대로 실행하고 결과를 검증 | 단계 지시서, 코드·출력, 보고서, 시도 기록 |
| ⑤ 원고 | 결과를 논문으로. 숫자와 인용을 출처에 묶음 | `paper/` 원고(LaTeX), 주장 장부 |
| ⑥ 발표·강의 | 논문을 발표·강의 자료로 | Beamer 슬라이드, Quarto 파생본 |
| ⑦ 투고·공유 | 제출, 심사 대응, 재현 자료 공개 | 공개 문구, 재현 패키지, 답변서 |

### 이 파이프라인을 받치는 원칙

- **연구 결정은 사용자가 한다.** 정의, 임계값, 표본, 모형 명세, 해석은 Claude가 정하지 않고 선택지와 장단점만 낸다. 가설·연구 질문·문헌의 빈틈은 Claude가 적극적으로 **제안**할 수 있지만, "Claude 제안(미채택)"으로 표시되고 사용자가 채택해야 명세·`config/`·ADR에 들어간다.
- **일의 무게에 맞춘 절차.** 탐색은 가볍게, 가설 실험은 명세·지시서·보고서·수치 대조를 거쳐, 논문·공유는 그 위에 주장 출처·인용 검증까지. 탐색 결과를 보고서·논문에 쓰려면 먼저 가설 실험 절차를 거친다.
- **주장보다 증거.** 숫자는 그 숫자를 출력한 파일에서 가져오고(눈으로 읽은 터미널 값 금지), 도구로 다시 대조한다. 상태는 도달한 것만 말한다: 수정됨 / 검증됨(검사를 **돌려서** 통과) / 커밋됨.
- **기록은 대화가 아니라 파일에.** 결정은 ADR, 결과는 보고서, 상태는 STATUS.md, 교훈은 MEMORY.md. 세션이 끝나거나 compact되어도 다음 세션이 이어 갈 수 있다.

---

## 5. 단계별 기능과 도구

`/이름`은 스킬(Claude에게 "…해줘"라고 하거나 `/이름`으로 부른다), *기울임*은 에이전트(스킬이 새 맥락으로 부르는 읽기 전용 검토자), `tools/`는 직접 돌리는 점검 스크립트다. "(사용자 실행)" 스킬은 Claude가 스스로 부르지 않고 제안만 한다.

### ① 아이디어·문헌

| 기능 | 하는 일 |
|---|---|
| `/research-ideation` | 주제·데이터·문헌 조사에서 연구 질문, 방향 있는 가설, 실증 전략 후보를 Claude가 제안. 각 후보에 실현 가능성·필요 데이터·위협·근거 문헌. 모두 "Claude 제안(미채택)" |
| `/lit-review` | 문헌 조사. 사용자 파일 → **Zotero**(전문 / 서지만 구분) → 웹(Zotero에 없는 것만, 놓친 선행연구). 독립 연구 수와 반대 방향 결과를 확인하고, 빈틈을 "문헌이 말한 것 / Claude 분석" 두 층으로 |
| `/interview-me` | 사용자의 생각을 질문으로 끌어내 연구 명세(`docs/specs/`)로 정리. 여기서는 Claude가 가설을 제안하지 않고 기록만 한다 |
| `/verify-claims` + *claim-verifier* | 인용 귀속·"선행연구 없음" 같은 사실 주장을 초안을 보지 않은 검증자가 확인 |

### ② 설계

| 기능 | 하는 일 |
|---|---|
| 명세(`docs/specs/`) | 무엇을 할지 계획 전에 확정. 연구 설계 항목은 `CLEAR`/`BLOCKED`만(Claude가 "가정"으로 채울 수 없음). `BLOCKED`가 남으면 승인 불가 |
| plan mode 계획(`docs/plans/`) | 3개를 넘는 파일 변경, 또는 가설·모형·표본·정의·전처리·해석을 건드리면(파일 1개라도) 계획을 승인받는다. 승인은 계획 범위까지만 |
| `/challenge` + *methods-reviewer* | 명세·사전등록에 대한 반론, 대안 설명, 강건성 질문 |
| `/power-analysis` | 검정력, 필요 표본, 최소 검출 효과(statsmodels). 공식 없는 설계는 시뮬레이션. LLM 주석 검증용 "정밀도 기반 표본 크기" 모드 |
| `/simulation-study` + *sim-reviewer* | 몬테카를로 시뮬레이션: 가정 체계 선언, 참값은 모수에서, 몬테카를로 표준오차, 실패 반복 집계 |
| `/preregister` | 승인된 명세 → 사전등록 ADR 초안. 결과가 든 설명은 거절, 가설 방향·추정량·표본 숫자·사전 제외·내적 일관성 점검. 선택으로 OSF·AsPredicted 양식 |
| `/write-adr` | 확정된 결정을 ADR로(번호, 목록, 옛 결정 대체) |
| `config/` | 사용자가 확정한 연구 값(정의, 임계값, 시드). 코드는 여기서 읽고, 편집하면 승인 창이 뜬다 |

### ③ 탐색 (`explorations/`)

| 기능 | 하는 일 |
|---|---|
| 탐색 폴더 `YYYY-MM-DD_<이름>/` | README(질문, 시험한 정의·값, 발견), `SESSION_LOG.md`(시도 → 결과). 계획·지시서·보고서 불필요 |
| 규칙 R12 | 사용자가 요청할 때 시작, 결과에 "탐색, 정의 X로 시험" 표시, 가설을 새로 세워 검정하지 않음, 막히면 보관할지 묻기 |
| 졸업 체크리스트 | 재현 확인, 정식 값 선택(`config/`), **데이터 분리**(보류 표본 / 새 데이터 / "확인 검정 아님" 명시), 명세, 사전등록 여부, 시도 수 요약 |
| `ARCHIVE/` | 졸업·포기한 탐색을 사유와 함께 보관(고치지 않음) |

### ④ 가설 실험 (`stages/`)

| 기능 | 하는 일 |
|---|---|
| 단계 지시서(`stages/TEMPLATE_INSTRUCTIONS.md`) | 사전 정의값(변경 금지), 멈출 지점, 합격 기준(명령 → 산출 파일 → 통과 조건), 소유 경로. 연구 내용은 실행자가 바꿀 수 없고, 공학적 수단만 바꿀 수 있다 |
| `/run-stage-instructions` | 지시서 실행: 시작 점검, 멈춤 지점, 마무리 체크리스트 |
| `stages/trial_registry.csv` | 돌린 모든 명세·시도(버린 것 포함)를 한 줄씩. 덧붙이기만 가능(lint가 확인) |
| `/diagnose` | 틀린 숫자의 원인 찾기: 계약 확인 → 재현 → 최소 예제 → 가설 → 계측. 원인을 말할 수 있을 때만 고친다 |
| `/differential-audit` | 두 구현 비교(탐색 코드 → 정식 재구현, 언어 이식, 리팩터). 입력 고정, 비교기 먼저 시험 |
| `/blast-radius` | 공유 값·함수·`config` 기본값을 바꾸기 전후에 쓰는 곳을 모두 찾아 실제로 돌림 |
| *python-reviewer* | 코드는 돌지만 결과가 틀리는 문제(추정 대상, 결측, 병합, 시드, 누출) 검토 |
| `/capture-environment` | 패키지, 한국어 형태소 분석기·사전, 모델, 데이터 해시, 시드 기록. 선택 Dockerfile |
| `/write-report` | 맥락을 모르는 사람이 읽을 보고서(`reports/`). 부록 A에 수치 출처 `경로#키` |
| 범위 규칙 R1 - R11 | 분석 코드, 원천, 누출, 텍스트, 네트워크, 추론, LLM 주석, 노트북, 보고서, ADR, 그림. 해당 파일을 다룰 때만 읽힌다 |

### ⑤ 원고 (`paper/`, LaTeX)

| 기능 | 하는 일 |
|---|---|
| 주장 장부(`docs/claims/`) | 원고의 숫자 하나하나를 출력 파일·스크립트에 묶는다. 원고에는 `\claim{C1}{0.342}` 표지 |
| `/audit-claims` | 장부 대조(값 ↔ 출력, 원고 표지 ↔ 장부, 출처가 바뀐 STALE), 장부 밖 숫자 후보, 재현 로그, 선택 재실행 |
| `/verify-claims` | 인용·부정 문헌·1차 텍스트 인용 검증 |
| `/check-writing` + *prose-reviewer* | AI 문체 흔적(영어 10범주 + 한국어 목록), 교정, 과잉 주장. 보고만, 고쳐 쓰지 않음 |
| `/voice-profile` | 이전 논문으로 문체 프로필을 만들어 `/check-writing`이 사용자 습관은 지적하지 않게 함 |
| `/review-paper` | 새 맥락 검토자 여럿이 병렬 검토(방법, 도메인, 코드, 문장). 선택: 7관점, 가상 심사(`--peer`), 승인 기반 수정 반복(`--loop`) |
| `/adjudicate-review` | 받은 검토 의견을 원문·계산으로 CONFIRMED / REFUTED / DOWNGRADED 판정 |
| `/deep-audit`, `/oracle-review`(사용자 실행) | 구성 요소별 회의적 감사 / 다른 회사 모델로 외부 심사(원고가 외부로 나감) |
| `/compile-latex` | XeLaTeX(+ kotex) 컴파일 |

### ⑥ 발표·강의 (`Slides/`, `Quarto/`)

Beamer `.tex`가 원본이고 Quarto RevealJS는 파생본이다. 슬라이드의 숫자도 원고와 같은 장부를 가리킨다.

| 기능 | 하는 일 |
|---|---|
| `/teach-from-paper` | 논문 → 발표 설계도(핵심 결과 3 - 5개, 슬라이드 뼈대, 예상 질문) |
| `/create-lecture` | Beamer 자료 작성(강의 지식 기반 규칙, 기호 일관성) |
| `/translate-to-quarto` + *beamer-translator* | Beamer → Quarto RevealJS |
| `/qa-quarto` + *quarto-critic*, *quarto-fixer* | 비평/수정 반복. 배치·형식만 자동 수정, 숫자·주장은 보고만 |
| `/slide-excellence`, `/visual-audit`, `/pedagogy-review` | 종합 점검 / 배치·넘침 / 흐름·전제·예제. *slide-auditor*, *pedagogy-reviewer*, *domain-reviewer* |
| `/new-diagram`, `/extract-tikz` + *tikz-reviewer* | TikZ 도표(예시 모음 `templates/tikz-snippets/`) |
| `tools/slide_qa.py`, `tools/beamer_qa.py` | 넘침 픽셀 측정(헤드리스 크롬) / PDF 쪽별 그림과 로그 경고 |
| `/syllabus`, `/scaffold-exercises`, `/respond-to-eval` | 강의계획서, 연습 문제와 풀이(분리), 강의 평가 → 개선 계획 |

### ⑦ 투고·공유

| 기능 | 하는 일 |
|---|---|
| `/submission-disclosures` | AI 사용 공개(학술지 현재 정책 확인), CRediT, 이해 충돌, 데이터 공개 문구 |
| `/replication-package` | 장부·환경 기록을 묶어 재현 패키지. 숫자 감사가 FAIL이면 멈춤 |
| `/disclosure-check` | 제한 데이터(개인 정보, 행정 자료, 저작권 코퍼스)로 만든 출력 공개 전 점검 |
| `/respond-to-referees` | 심사 의견 판정 → 반영 정도 → "고쳤다" 주장을 원고에서 확인한 답변서 |
| `/deploy`, `tools/sync_to_site.py`, `tools/stamp_render.py` | 발표를 `site/`로 배포(GitHub Pages), 배포본이 어느 원본에서 나왔는지 해시 기록 |
| `/verify-artifact` + *verifier* | 보내기 직전, 그 파일이 정말 맞는 파일인지 확인 |

### 모든 단계에 걸치는 것

| 기능 | 하는 일 |
|---|---|
| `/checkpoint`(사용자 실행) | 단계 중간에 멈출 때 상태 요약. 다음 세션에 hook이 한 번 넘겨 준다 |
| `MEMORY.md`, `/learn`, `/promote-memory` | 교정받은 한 줄 교훈(사용자 승인분), 여러 단계 교훈 → 스킬, 자동 메모리 → MEMORY.md 승격 |
| `/commit`, `/verify` | 요청할 때만 커밋(브랜치 없음), 커밋 전 관문 |
| `/context-status`, `/permission-check`, `/new-skill` | 맥락 상태, 권한 창이 뜨는 이유, 새 스킬 뼈대 |
| hooks | compact 전후 저장·복원, 자동 세션 로그, 인수인계, 장부 STALE 알림, 데스크톱 알림, 상태줄(7.3) |
| 정기 작업(`docs/routines.md`) | 매일 재현 표류 점검, 매월 메모리 승격 알림, 매주 문헌 변화(선택) |

---

## 6. 산출물과 이력 관리

### 6.1 단계별 산출물이 놓이는 곳

| 단계 | 산출물 | 위치 | 고칠 수 있나 |
|---|---|---|---|
| ① | 문헌 조사, 아이디어 후보 | `docs/literature/` | 예 |
| ①② | 연구·작업 명세 | `docs/specs/` | APPROVED 전까지 |
| ② | 계획 | `docs/plans/` | Status: DRAFT → APPROVED → COMPLETED |
| ② | 결정(ADR), 사전등록 | `docs/decisions/` | **아니오.** 바꿀 때는 새 ADR, 옛 것은 `대체됨`. 편집 시 승인 창 |
| ② | 확정 연구 값 | `config/` | 계획 승인 뒤에만. 편집 시 승인 창, 사전등록 값과 다르면 lint ERROR |
| ③ | 탐색 | `explorations/<날짜_이름>/`, 끝나면 `ARCHIVE/` | 진행 중만. 보관 후 고치지 않음 |
| ④ | 지시서 | `stages/S<N>_..._INSTRUCTIONS.md` | 실행 중에는 아니오 |
| ④ | 코드·출력 | `stages/<단계>/`(재생성 가능한 캐시는 `stages/*/data/`, git 제외) | 종결된 단계는 고치지 않는다 |
| ④ | 시도 기록 | `stages/trial_registry.csv` | 덧붙이기만 |
| ④ | 보고서 | `reports/YYYY-MM-DD_<설명>.md` + `reports/README.md` 목록 | 종결 후 고치지 않음(정정은 새 보고서) |
| ④⑤ | 계산 환경 | `docs/environment/` | 날짜별 새 파일 |
| ⑤ | 원고 | `paper/` | 예 |
| ⑤ | 주장 장부, 감사·검증 보고, 재현 로그 | `docs/claims/` | 편집 시 승인 창. 재현 로그는 덧붙이기만 |
| ⑥ | 발표 원본 / 파생 / 그림 | `Slides/` / `Quarto/` / `Figures/` | 원본만 고치고 파생은 다시 만든다 |
| ⑥ | 강의 준비물 | `docs/teaching/` | 예 |
| ⑦ | 배포본 | `site/` | 배포 스크립트로만 |
| 전체 | 기계 QA 출력(스크린샷, 비평 라운드) | `qa/` | git 제외 |

### 6.2 이력이 남는 곳

| 무엇을 | 어디에 | 누가 |
|---|---|---|
| 파일 변경 이력 | git(커밋은 사용자가 요청할 때만, 현재 브랜치에) | 사용자 / `/commit` |
| 무엇이 바뀌었나(세션별) | `docs/session_logs/YYYY-MM-DD_auto.md`(git 제외) | Stop hook 자동 |
| 사용자의 결정·교정 | `docs/session_logs/YYYY-MM-DD_<설명>.md`의 `- 결정:` / `- 교정:` 줄 | Claude가 그 자리에서 |
| 왜 그렇게 정했나 | `docs/decisions/` ADR | `/write-adr`(Claude는 `제안`까지, 확정은 사용자) |
| 지금 어디까지 왔나 | `docs/STATUS.md`(상태의 유일한 기준) | 단계를 마칠 때 |
| 단계 중간 인수인계 | `docs/checkpoints/` | `/checkpoint`(사용자 실행) |
| 무엇을 시도했나 | `stages/trial_registry.csv`, 탐색 `SESSION_LOG.md` | 실행 중 |
| 숫자가 어디서 왔나 | 보고서 부록 A, `docs/claims/` 장부, 재현 로그 | 작성·감사 때 |
| 교정받은 교훈 | `MEMORY.md` | Claude 제안, 사용자 승인 |
| 위임 작업 검증(선택) | `.changelog/`, `CHANGELOG.md`(직접 편집 금지) | `tools/fileaudit.py` |

**한 사실은 한 곳에.** 결정은 ADR, 결과는 보고서, 상태는 STATUS.md다. 다른 곳에는 다시 쓰지 않고 링크한다. `CLAUDE.md`에는 바뀌는 상태·날짜를 적지 않는다.

---

## 7. 참고

### 7.1 구성

```
claude-project-template/
├── CLAUDE.md, MEMORY.md               매 세션 읽는 규칙·지도 / 교정받은 교훈
├── .claude/
│   ├── settings.json                  권한(deny·ask·allow), 계획 저장 위치, hooks, 상태줄
│   ├── hooks/                         세션 연속성, 장부 알림, 데스크톱 알림, 상태줄
│   ├── rules/                         범위 규칙(분석 R1 - R12, 발표 P1 - P8, 운영 O1 - O2). 목록은 README.md
│   ├── references/                    자동으로 읽히지 않는 참고 문서(에이전트 법칙 원문, examples/)
│   ├── agents/                        검토 에이전트 13개(읽기 전용, quarto-fixer만 형식 수정)
│   └── skills/                        스킬 51개(5절)
├── config/                            확정 연구 값
├── explorations/                      탐색(README, 양식, ARCHIVE/)
├── stages/                            지시서 양식, 단계별 코드·출력, trial_registry.csv
├── reports/                           사람이 읽는 보고서
├── docs/                              STATUS, decisions, specs, plans, session_logs, checkpoints,
│                                      claims, environment, literature, teaching, routines.md
├── paper/                             논문 원고(LaTeX, XeLaTeX + kotex)
├── Slides/, Quarto/, Preambles/, Figures/, Bibliography_base.bib    발표와 공용 자원
├── templates/tikz-snippets/           TikZ 예시
├── site/                              배포본(GitHub Pages)
├── tools/                             점검·배포 스크립트(7.2)
└── .githooks/pre-commit               선택 설치
```

### 7.2 점검 도구 (`tools/`, 자세한 옵션은 `tools/README.md`)

| 도구 | 확인하는 것 |
|---|---|
| `lint_docs.py` | 문서 목록·상태·표기, 스킬·규칙·hook·에이전트 무결성, 링크, 저장소 위생·루트 파일, 명세 `BLOCKED`, 장부 STALE, `MEMORY.md` 형식, 탐색 목록, **사전등록 고정 값 ↔ `config/`**, **시도 기록부 덧붙이기만** |
| `check_numbers.py` | 보고서 부록 A·주장 장부의 숫자를 출력 파일과 대조, STALE. `--stale-only`는 예약 실행용 |
| `quality_check.py` | 파일별 만듦새: 코드(문법, 절대 경로, 시드, 저장, 박힌 연구 값), 노트북, 원고(인용, 표지), `.bib`. 탐색 폴더는 경고만 |
| `selftest.py` | 점검 도구 자체(오류를 심은 예제는 잡고 깨끗한 예제는 통과), hooks, pre-commit |
| `precommit.py` | 커밋 직전 묶음: 비밀·문법 오류·lint ERROR·장부 FAIL은 막고 나머지는 경고 |
| `slide_qa.py`, `beamer_qa.py` | 슬라이드 넘침 측정 / Beamer PDF 쪽별 점검 |
| `check_tikz_prevention.py`, `check_palette_sync.py` | TikZ 예방 규칙 / 색 팔레트 일치 |
| `sync_to_site.py`, `stamp_render.py` | `site/` 배포 / 배포본 출처 해시 |
| `sync_agent_skills.py` | 다른 하네스(Codex 등)용 스킬 복사본(원할 때만) |
| `fileaudit.py` | 바꿨다고 한 파일 vs 실제로 바뀐 파일(선택) |

### 7.3 hooks

| 장치 | 언제 | 하는 일 |
|---|---|---|
| `plansDirectory` | plan mode | 계획을 `docs/plans/`에 저장 |
| `pre_compact.py` / `post_compact_restore.py` | compact 직전 / 직후·재개 | 진행 중 계획과 `결정:` 줄을 저장하고 다시 넣음 |
| `session_log.py` | 응답이 끝날 때 | 변경을 자동 로그에 기록, 컴파일 안 된 산출물(`paper/`, `Slides/` → PDF, `Quarto/` → HTML) 표시 |
| `session_handoff.py` | 새 세션 시작 | 7일 안의 checkpoint를 한 번 넘김 |
| `claims_watch.py` | Write·Edit·Bash 직후 | 장부 STALE, 원고 표지와 장부 불일치 알림 |
| `notify.py` | 승인·입력 대기 | 데스크톱 알림 |
| `statusline.py` | 매 턴 | 권한 모드, 모델, 브랜치·미커밋 수, 계획 상태, 맥락 사용률 |

hooks가 넣어 주는 내용은 과거 기록이다. Claude는 현재 파일·git 상태와 대조한 뒤 행동한다. 환경변수: `CLAUDE_PRECOMPACT_BLOCK_ON_DRAFT=1`, `CLAUDE_COMPILE_GATE=block`, `CLAUDE_HANDOFF=off`, `CLAUDE_NOTIFY=off`, `CLAUDE_CLAIMS_WATCH=off`.

### 7.4 권한 설정

| 종류 | 대상 |
|---|---|
| deny(거부) | 비밀 파일(`.env` 계열, `*.pem`, `*.key`, `credentials*`) 읽기·쓰기(`.env.example`은 예외), `data/raw/**` 쓰기, `.changelog/`·`CHANGELOG.md` 직접 편집, 강제 push(`--force`, `-f`, `--mirror`)·원격 삭제(`--delete`), `reset --hard`·`clean`·`checkout .`·`restore .`, `add -A`/`--all`/`.` |
| ask(승인) | `config/**`, `docs/decisions/**`, `docs/claims/**`, `trial_registry.csv`, `.claude/settings.json`·`hooks/`·`rules/`, `.githooks/`, `git rebase`·`merge`·`pull`·`commit --amend`·`commit --no-verify`, `git push`(사용자가 요청할 때만, 승인 창) |
| allow(허용) | 읽기 전용 git, 점검 도구(`lint_docs`, `check_numbers`, `quality_check`, `selftest`, 슬라이드·TikZ·팔레트 점검) |

개인적으로 더 넓은 권한은 `.claude/settings.local.json`(git 제외)에.

### 7.5 선택적 외부 도구

| 도구 | 있으면 | 없으면 |
|---|---|---|
| Zotero MCP | 사용자 라이브러리로 인용 확인·문헌 조사 | 웹으로, 보고서에 "Zotero 연결 없음" |
| `phd-skills` 플러그인 | BibTeX 대조, `/review-paper`에 숫자·용어 점검 | 기본 절차 |
| `openalex` 스킬 | 문헌 검색·피인용 | 웹 검색 |
| XeLaTeX(`kotex`), `biber`/`bibtex`, `latexmk` | 원고·Beamer 컴파일 | 컴파일 게이트가 표시만 |
| Quarto | RevealJS 렌더, 배포 | Beamer PDF만 배포 |
| poppler, `pdf2svg`/`dvisvgm` | `beamer_qa.py`, `/extract-tikz` | PDF를 직접 읽어 점검 |
| Playwright(가상환경, `SLIDE_QA_PYTHON`) | 넘침 픽셀 측정 | 원본을 읽어 추정 |
| PyYAML | YAML `config/`의 사전등록 대조 | 대조가 경고로 남음(통과 아님) |

### 7.6 이 템플릿을 고칠 때

개선은 이 폴더에서 한다. 이미 만든 프로젝트에는 자동 반영되지 않으므로, 바뀐 파일(주로 `.claude/`와 `tools/`)을 프로젝트에 복사하고 그 프로젝트에 ADR 한 건으로 기록한다. 고친 뒤에는 `python tools/lint_docs.py`와 `python tools/selftest.py`를 돌린다.
