---
name: new-diagram
description: 조각 모음(`templates/tikz-snippets/`)에서 새 TikZ 도식을 만든다. 예방 규칙(명시적 노드 크기, 좌표 지도, 방향 있는 간선 라벨)을 미리 적용하고, 단독 컴파일 뒤 tikz-reviewer가 tikz-measurement 근거를 대며 검토하고 APPROVED까지 반복한다. 사용자가 "새 도식", "TikZ 그림 만들어", "new diagram"이라고 할 때 쓴다.
argument-hint: "[조각 이름] [output.tex] (둘 다 선택, 없으면 묻는다)"
disable-model-invocation: true
---

# /new-diagram — 새 TikZ 도식

`templates/tikz-snippets/`의 조각으로 도식을 만들고, 예방 규칙으로 점검하고, 단독 컴파일하고, 측정 근거를 대는 검토자를 돌리고, 통과할 때까지 반복한다. TikZ를 처음부터 쓰는 **대신** 쓴다. 조각에는 `tikz-prevention.md`가 요구하는 불변식이 들어 있다.

## 입력

- `$0`(선택) — 조각 이름(`.tex` 없이). `templates/tikz-snippets/`의 파일 이름 중 하나. 없으면 모음을 보여 주고 고르게 한다.
- `$1`(선택) — 출력 경로. 기본 `Figures/new_diagram.tex`. 이미 있으면 덮어쓰지 않도록 묻는다.

## 절차

### 1단계: 조각 고르기

Glob으로 `templates/tikz-snippets/*.tex`를 나열한다.

현재 모음(설명은 `templates/tikz-snippets/README.md`):

- `dag-basic` — 노드 3개 인과 DAG(X → Y, 교란 U)
- `dag-mediation` — X → M → Y와 직접 경로
- `did-two-period` — 2기간 이중차분
- `event-study` — 사건 시점 계수와 95% 신뢰구간
- `timeline` — 엇갈린 사건이 있는 가로 타임라인
- `regression-scatter` — 산점도 + OLS 적합 + 신뢰 띠
- `flowchart-3step` — 판단 마름모가 있는 세로 흐름도
- `supply-demand` — 수요 이동이 있는 수요·공급

`$0`이 이 중 하나가 아니거나 없으면 어느 것을 쓸지 묻는다.

### 2단계: 조각을 출력 경로로 복사

- `SRC = templates/tikz-snippets/$0.tex`, `DST = $1`(없으면 `Figures/new_diagram.tex`)
- `DST`가 이미 있으면 덮어쓸지 묻는다. **말없이 덮어쓰지 않는다.**
- 상위 폴더를 만들고 복사한다(Read 후 Write, 또는 `python -c "import shutil; shutil.copy(...)"`).

### 3단계: 내용을 사용자 의도에 맞게 고치기

도식이 무엇을 보여야 하는지 묻고, `Edit`으로 `DST`를 고친다.

1. 맨 위 주석의 **의도 문장**을 사용자 목표에 맞춘다.
2. 좌표가 바뀌면 **좌표 지도** 주석도 고친다.
3. 노드 이름과 라벨을 고친다. 뜻이 정말 바뀌지 않는 한 노드 스타일(`dag-node`, `flow-node` 등)은 그대로 둔다.
4. tikzpicture 옵션에 맨 `scale=X`를 **넣지 않는다.** 좌표는 줄고 글자는 안 줄어 충돌이 난다. 허용 형태: `scale=X, every node/.style={scale=X}` 또는 `scale=X, transform shape`. 전체 규칙은 `.claude/rules/tikz-prevention.md` P3, `scale=1.1` 관례는 `tikz-visual-quality.md`.
5. 새 간선 라벨에는 **모두** 방향 키워드(`above`, `below`, `left`, `right`, `above left` 등)를 붙인다. `midway`만으로는 위치일 뿐 방향이 아니다 — P4 위반.

### 4단계: 예방 사전 점검 (필수)

`/extract-tikz`와 같은 Python 점검기를 쓴다. P3·P4를 두 스킬에서 똑같이 강제하는 단 하나의 도구다.

```bash
python tools/check_tikz_prevention.py "$DST"
```

- 종료 `0` → 통과, 계속.
- 종료 `1` → 위반(stderr에 줄, 규칙, 조각). `DST`를 고치고 0이 될 때까지 다시 돌린다.
- 종료 `2` → 사용 오류(파일 없음 등).

grep으로 다시 구현하지 않는다. Python 점검기는 여러 줄에 걸친 `\begin{tikzpicture}[...]` 옵션과 `\draw ... node {...}`를 줄 단위 grep보다 정확히 본다.

### 5단계: 단독 컴파일

조각은 모두 `\documentclass[border=4pt]{standalone}`이라 Beamer frame이나 `Preambles/header.tex` 없이 컴파일된다. 라벨에 한국어가 있으면 조각 preamble에 `\usepackage{kotex}`를 넣는다.

```bash
mkdir -p qa
xelatex -interaction=nonstopmode -output-directory="$(dirname "$DST")" "$DST" > qa/tikz-compile.log 2>&1
```

종료 코드와 `*.pdf` 크기를 확인한다. 실패하면 로그를 읽고 `.tex`를 고친다.

### 6단계: tikz-reviewer로 시각 검토

`tikz-reviewer` 에이전트를 띄운다(Agent, `subagent_type=tikz-reviewer`). `.tex` 원본과 컴파일된 `.pdf` 경로를 넘긴다. 검토자는 치명·주요 발견마다 `.claude/rules/tikz-measurement.md`의 단계와 공식을 대야 한다. 막연한 보고는 받지 않는다.

반복:

1. `APPROVED` → 7단계.
2. `NEEDS REVISION`이나 `REJECTED` → `DST`를 고치고 4단계(예방 점검), 5단계(컴파일), 검토자 재호출.

**최대 5라운드.** 5라운드 뒤에도 치명 문제가 남으면 사용자에게 알린다. 조각이나 요청 내용을 다시 설계해야 할 수 있다.

### 7단계: (선택) Quarto용 SVG

Quarto 슬라이드에도 쓸 거면 PDF를 SVG로 바꾼다.

```bash
pdf2svg "${DST%.tex}.pdf" "${DST%.tex}.svg" 1
```

조각 도식은 한 페이지라 `.tex`와 같은 이름의 `.svg` 하나면 된다. `/extract-tikz`는 다르다: `Figures/LectureN/extract_tikz.tex`에서 여러 페이지 PDF를 만들고 `tikz_exact_00.svg, tikz_exact_01.svg, ...`로 이름 짓는다(파일 이름은 0부터, PDF 페이지는 1부터). 슬라이드별 등장용 여러 페이지가 필요하면 `/extract-tikz`를 쓴다.

### 8단계: 빌드 부산물 정리

`DST` 폴더의 `*.aux`, `*.log`, `*.out`, `*.synctex.gz`를 지운다. `.pdf`와 `.svg`(만들었으면)는 남긴다. 다음 도구가 쓰는 것이다.

### 9단계: 보고

- 쓴 조각 → 출력 경로
- 검토 판정과 라운드 수
- `.pdf` 크기와 페이지 수
- 만든 `.svg` 경로
- 대상 Beamer·Quarto 파일에서 `\input`이나 `\includegraphics`로 넣으라는 안내

## 왜 조각에서 시작하나

TikZ를 처음부터 쓰면 곡선과 라벨이 어디 떨어질지 눈으로 가늠할 수 없어서 충돌이 자주 난다. 조각에는 `tikz-prevention.md`가 요구하는 불변식(좌표 지도, 명시적 노드 크기, 방향 있는 간선 라벨)이 들어 있어서 처음부터 예방 점검을 통과한다. 조각에서 벗어나도 되지만 규칙은 그대로 적용된다.

## 함께 보기

- `.claude/rules/tikz-prevention.md` — P1 - P6 작성 규칙
- `.claude/rules/tikz-measurement.md` — 검토자가 인용하는 공식이 있는 6단계 측정 절차
- `.claude/rules/tikz-visual-quality.md` — 일반 시각 기준
- `/extract-tikz` — 새로 만들지 않고 기존 Beamer에서 TikZ를 뽑을 때
- `templates/tikz-snippets/README.md` — 모음 목록과 고쳐 쓰는 법
