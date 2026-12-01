---
name: slide-excellence
description: 여러 에이전트로 슬라이드를 종합 검토한다(시각 + 교육 + 교정, 조건에 따라 TikZ·동등성·내용·코드). 필요한 렌즈만 띄우고 결과를 치명/주요/경미 목록으로 합친다. 사용자가 "전체 검토", "종합 점검", "다 검토해 줘", "발표 전 검토", "slide excellence"라고 하거나 강의·공개 전에 쓴다. 렌즈 하나만 필요하면 `/visual-audit`, `/pedagogy-review`, `/check-writing`.
argument-hint: "[QMD 또는 TEX 파일 이름] [--fast] [--skip-substance | --acknowledge-template-domain-reviewer]"
---

# /slide-excellence — 슬라이드 종합 검토

여러 에이전트가 파일을 따로 분석하고, 결과를 합친다.

> **어떤 슬라이드 검토 스킬을 쓰나?**
>
> - **`/slide-excellence`**(이것) — 여러 에이전트(시각 + 교육 + 교정, 조건부로 TikZ·동등성·내용). **강의 전·공개 전** 점검.
> - **`/visual-audit`** — 배치·넘침·글자·간격만. 빠르다.
> - **`/pedagogy-review`** — 이야기·선수 지식·풀이 예제·표기만.
> - **`/check-writing`** — 문법·오타·용어(`prose-reviewer --proof`).
> - **`/qa-quarto`** — Beamer↔Quarto 동등성 대립 점검(비평·수정 반복).
> - **`/challenge`** — 날카로운 반론 몇 개. 전체 검토가 아니다.

**중요:** 이 스킬은 **조건부로** 띄운다. 쓸모 있는 결과를 낼 수 있는 에이전트만 부른다. TikZ가 없는 파일에 `tikz-reviewer`를, 짝이 없는 덱에 `quarto-critic`을 돌리지 않는다.

## 1단계: 파일 정하기

`$ARGUMENTS`에서 파일 이름을 읽고 `Quarto/`나 `Slides/`에서 찾는다.

- `.tex` → Beamer
- `.qmd` → Quarto
- `.md` → 마크다운 슬라이드

## 2단계: 사전 점검 — 조건 감지

에이전트를 띄우기 전에 파일을 살핀다(Grep·Glob으로 한다).

- **TikZ 블록 수**: `\begin{tikzpicture}` 개수
- **`.qmd`의 짝 `.tex`**: `Slides/<이름>.tex`, `Slides/Lecture<이름>.tex` 순으로
- **`.tex`의 짝 `.qmd`**: `Quarto/<이름>.qmd`, 이름에서 `Lecture`를 뺀 `Quarto/<이름>.qmd` 순으로
- **Quarto 렌더 한 번 측정**: 파일이 `.qmd`면 그 파일, `.tex`면 짝 `.qmd`. `quarto render <대상>` 뒤 `"${SLIDE_QA_PYTHON:-python}" tools/slide_qa.py <대상>`. 종료 0(깨끗) 또는 1(발견: 넘침, 잘린 내용, 깨진 자산)이면 새 보고 `qa/slide-qa/<deck>/report.md`가 있다. 2면 실행 불가(이전 보고는 먼저 지워진다). 보고는 에이전트 A와 E에 넘긴다.
- **Python 코드**: ` ```{python} ` 청크나 참조된 `.py` 스크립트가 있는가

감지 결과를 알린다.

```
파일:        path/to/file.tex
종류:        Beamer (.tex)
TikZ 블록:   3
Quarto 짝:   Quarto/Lecture2.qmd (찾음)
Python:      없음
Slide QA:    qa/slide-qa/Lecture2/report.md (또는: 실행 불가 — 이유)
```

## 3단계: domain-reviewer 맞춤 확인 (`.tex`면 필수)

`.tex`에 내용 검토 에이전트를 띄우기 전에 `.claude/agents/domain-reviewer.md`가 이 프로젝트에 맞춰졌는지 확인한다. 배포된 상태의 domain-reviewer는 **틀**이라, 그대로 돌리면 "가정을 밝혔나?" 같은 일반론만 나온다.

다음 중 하나라도 있으면 아직 틀이다.

- 파일 어디든 `AUTO-DETECT-TEMPLATE-MARKER` 문자열(배포 틀에 있고 맞추면 지운다). 부분 문자열로 찾는다(줄에 걸칠 수 있음).
- `<!-- Customize: ... -->`나 `[Customize: ...]` 자리표시(둘 다 본다).

틀이면 다음을 돌려준다.

```
domain-reviewer.md가 이 분야에 맞춰지지 않았다.

배포 상태로 돌리면 분야별 검토가 아니라 일반 점검("가정을 밝혔나?")만 나온다. 선택지:

  1. .claude/agents/domain-reviewer.md를 맞춘다 — 다섯 렌즈를 이 분야 점검으로
     바꾼다(파일의 EXAMPLES 블록에 두 분야 예시가 있다).
  2. --skip-substance로 내용 검토 없이 진행한다. 다른 검토는 돈다.
  3. --acknowledge-template-domain-reviewer로 그대로 진행한다(일반적인 내용 검토를 받는다).
```

여기서 멈추고 선택지를 돌려준다. 틀 그대로의 `domain-reviewer`는 돌리지 않는다. 사용자가 고른 플래그로 다시 부른다.

## 4단계: 검토 에이전트 병렬 실행

조건이 맞는 에이전트만 띄운다. 에이전트는 읽기 전용이고, 이 스킬이 보고를 `qa/slide-excellence/<FILE>/`에 저장한다.

**슬라이드면 늘 (`.tex` 또는 `.qmd`):**

- **A: 시각 감사** (`slide-auditor`) — 넘침, 글자 일관성, 상자 피로, 간격, 이미지. `qa_report`가 있으면 넘긴다(측정된 넘침 + 스크린샷). slide-qa가 못 돌았으면 요약에 적는다. 저장: `visual_audit.md`.
- **B: 교육 검토** (`pedagogy-reviewer`) — 교육 패턴 13가지, 이야기, 속도, 표기. 저장: `pedagogy.md`.
- **C: 교정** (`prose-reviewer`, `--proof` 모드) — 문법, 오타, 일관성, 학술 품질, 인용. 저장: `proof.md`.

**조건부:**

- **D: TikZ 검토** (`tikz-reviewer`) — TikZ 블록이 있을 때만. 측정 기반 충돌 감사(Bézier, 간격, 경계, 여백). 저장: `tikz_review.md`.
- **E: 내용 동등** (`quarto-critic`) — 짝 파일이 있을 때만. frame 수 비교, 환경 동등, `.tex`↔`.qmd` 내용 어긋남. `qa_report`가 있으면 넘긴다. 저장: `parity.md`.
- **F: Python 코드 검토** (`python-reviewer`) — Python 청크·스크립트가 있을 때만. 저장: `python_review.md`.
- **G: 내용 검토** (`domain-reviewer`) — `.tex`면 필수, `.qmd`면 선택, 3단계 관문을 거친다. 다섯 렌즈 틀로 분야 정확성. 저장: `substance.md`.
- **H: 숫자 주장** (`claim-verifier`) — 슬라이드에 `\claim{...}`이나 `<!--C1-->` 표지가 있으면. 그리고 `python tools/check_numbers.py`를 돌려 결과를 붙인다. 저장: `claims.md`.

**중복 피하기:** 이번 세션에 같은 파일로 이미 보고가 나왔고(예: `/check-writing`을 먼저 돌림) 그 보고가 파일보다 새것이면 다시 쓰고, 다시 쓴 보고 목록을 적는다. 새로 돌리려면 옛 보고를 `qa/`에서 치우거나 덱을 새로 저장하고 다시 부른다.

## 5단계: 종합 (발견 목록 합치기)

각 에이전트의 발견을 치명/주요/경미로 쌓는다. 점수는 매기지 않는다. 조건부로 건너뛴 렌즈는 발견 0이 아니라 "실행 안 함"이다. 실제로 돈 에이전트의 절만 넣는다.

```markdown
# 슬라이드 종합 검토: [파일 이름]

**파일:** [경로]
**종류:** [Beamer / Quarto / Markdown]
**감지:** TikZ=N | 짝=[경로 또는 없음] | Python=[예/아니오]
**띄운 에이전트:** [A, B, C, D, G] (건너뜀: E [짝 없음], F [Python 없음])
**도구 결과:** slide_qa.py [종료 코드·보고 경로], quality_check.py [결과], check_numbers.py [결과]

| 렌즈 | 치명 | 주요 | 경미 |
|------|------|------|------|
| 시각·배치 | | | |
| 교육 | | | |
| 교정 | | | |
| TikZ (돌았으면) | | | |
| 내용 (돌았으면) | | | |

### 치명 (바로 고칠 것)
### 주요 (다음 수정)
### 다음 단계 권고
```

판정: 치명이 하나라도 있으면 막힘. 치명 0, 주요 0이면 발표 준비 됨. 치명 0, 주요 있음이면 주요부터 고친다.

## 6단계: 비용 알리기

```
에이전트 N개를 띄웠다[; 하네스가 알려 주면 실제 토큰 사용량].
비용을 아끼려면 렌즈별 스킬을 직접 돌린다(/check-writing, /visual-audit, /pedagogy-review).
```

## 플래그

| 플래그 | 효과 |
|---|---|
| `--skip-substance` | G(domain-reviewer)를 띄우지 않는다. 아직 맞추지 않았을 때 쓸모 있다. |
| `--acknowledge-template-domain-reviewer` | 맞추지 않은 domain-reviewer로 진행한다. 일반적인 내용 검토임을 받아들인다. |
| `--fast` | 병렬 에이전트 대신 파일을 직접 읽는 종합 에이전트 하나만 띄운다. 싸지만 덜 꼼꼼하다. |

## 왜 조건부로 띄우나

쓸모 있는 결과를 못 내는 검토자는 토큰과 신뢰를 쓴다. TikZ 없는 덱의 `tikz-reviewer`는 아무것도 못 내고, 짝 없는 `quarto-critic`은 비교할 것이 없고, 맞추지 않은 `domain-reviewer`는 사람들이 무시하게 되는 일반론을 낸다. 파일이 쓸 수 있는 렌즈만 띄운다.

## 발견 사항 형식과 확인

검토 에이전트는 읽기 전용이므로 **이 스킬이 파일을 쓴다.** 발견은 마크다운 표로 적는다.

| 심각도 | 위치(`파일:줄`) | 원문 인용 | 근거 규칙 | 실패 사례 |
|---|---|---|---|---|

- **근거 규칙** — 어긴 문서화된 규칙·기준. 규칙을 대지 못하는 발견은 의견이고, 판정을 막지 않는다.
- **실패 사례** — 주장이 깨지는 구체적 상황 또는 빠진 가정. "더 명확할 수 있다"는 발견이 아니다.
- **원문 인용 확인** — 보고마다 인용을 Grep으로 해당 파일에서 찾는다. 없는 인용의 발견은 버린다(경고로 낮추지 않는다). 인용 확인을 못 한 렌즈는 "빠짐"으로 보고하고 그 렌즈 없이 종합하지 않는다.
- 결과를 바꿀 수 없는 것(오타, 상호 참조, 형식, 라벨)만 기계적 수정이다. 추정 대상, 가정, 명세, 추론, 표본 정의, 보고 문장, 숫자는 연구자에게 돌려보낸다.
