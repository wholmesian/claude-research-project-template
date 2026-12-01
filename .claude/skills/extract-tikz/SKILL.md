---
name: extract-tikz
description: Beamer `.tex`의 TikZ 도식을 뽑아 단독 PDF로 컴파일하고 0부터 번호를 매긴 SVG로 바꾼다. 사용자가 "tikz 뽑아 줘", "도식 다시 만들어", "SVG 다시 생성", "tikz를 quarto와 맞춰"라고 하거나 Quarto 거울본이 있는 Beamer의 TikZ를 고친 뒤 쓴다.
argument-hint: "[LectureN, 예: Lecture2]"
---

# /extract-tikz — TikZ 도식을 SVG로

Beamer 원본에서 TikZ 도식을 뽑아 여러 페이지 PDF로 컴파일하고, 페이지마다 SVG로 바꿔 Quarto 슬라이드에서 쓴다.

> **기존 것을 뽑는 게 아니라 새로 만드나?** `/new-diagram`을 쓴다. `templates/tikz-snippets/`에서 예방 규칙을 미리 적용해 만든다.

## 절차

### 0단계: 최신성 확인 (필수)

**컴파일 전에 `extract_tikz.tex`가 현재 Beamer 원본과 맞는지 확인한다.**

1. Beamer 원본 찾기: Glob `Slides/$ARGUMENTS*.tex`
2. Beamer의 `\begin{tikzpicture}` 블록을 모두 뽑는다
3. `Figures/$ARGUMENTS/extract_tikz.tex`와 비교
4. 하나라도 다르면 Beamer 원본으로 `extract_tikz.tex`를 갱신
5. `extract_tikz.tex`가 없으면 새로 만든다

### 1단계: 예방 사전 점검 (필수 — 위반이면 멈춤)

컴파일 전에 `Figures/$ARGUMENTS/extract_tikz.tex`의 모든 `\begin{tikzpicture}` 블록이 `.claude/rules/tikz-prevention.md`의 예방 규칙을 지키는지 확인한다. `/new-diagram`과 같은 Python 점검기를 써서 두 스킬이 똑같이 강제한다.

```bash
python tools/check_tikz_prevention.py "Figures/$ARGUMENTS/extract_tikz.tex"
```

점검하는 것:

- **P3 — 노드 크기 조정 없는 `scale=X`.** 맨 `scale=`은 좌표만 줄이고 글자는 안 줄인다. 허용 형태: `scale=X, every node/.style={scale=X}` 또는 `scale=X, transform shape`. 여러 줄에 걸친 `\begin{tikzpicture}[...]` 옵션도 통째로 읽는다.
- **P4 — 간선 라벨의 방향 키워드.** `\draw` 안의 `node` 라벨은 모두 `above`, `below`, `left`, `right` 또는 그 조합(예: `above left`)을 가져야 한다. `midway`만으로는 위치일 뿐 방향이 아니다. `\draw ...;` 문장 전체를 보므로 다음 줄의 `node[...]{...}`도 이어서 본다.

이 점검이 강제하지 않는 것: P1(상자 노드의 명시적 크기)과 P2(좌표 지도 주석)는 구조 규칙이라 8단계의 `tikz-reviewer`가 잡는다.

종료 코드: `0` 모두 통과, `1` P3/P4 위반 하나 이상(stderr에 파일, 줄, 조각, 규칙), `2` 사용 오류.

0이 아니면 멈추고, 문제 줄을 보고하고, 사용자에게 Beamer 원본(단일 원천)을 고쳐 달라고 한다. 컴파일하지 않는다.

### 2단계: 강의 Figures 폴더로
```bash
cd Figures/$ARGUMENTS
```

### 3단계: extract_tikz.tex 컴파일
```bash
TEXINPUTS=../../Preambles:$TEXINPUTS xelatex -interaction=nonstopmode extract_tikz.tex
```
(PowerShell: `$env:TEXINPUTS = "../../Preambles;"` 뒤 `xelatex ...`. Windows에서 경로 구분자는 `;`)

### 4단계: 페이지 수 세기
```bash
pdfinfo extract_tikz.pdf | grep "Pages:"
```

### 5단계: 페이지마다 SVG로 — 0부터 번호

**중요: PDF 페이지는 1부터, 출력 SVG 파일은 0부터 센다!**

```bash
PAGES=$(pdfinfo extract_tikz.pdf | grep "Pages:" | awk '{print $2}')
for i in $(seq 1 $PAGES); do
  idx=$(printf "%02d" $((i-1)))
  pdf2svg extract_tikz.pdf tikz_exact_$idx.svg $i
done
```

### 6단계: site/로 동기화
```bash
cd ../..
python tools/sync_to_site.py $ARGUMENTS
```

### 7단계: SVG 확인
- SVG 2 - 3개를 읽어 올바른 SVG 마크업인지 확인
- 파일 크기가 적당한지(0바이트 아님)

### 8단계: 시각 품질 검토 (tikz-reviewer)

TikZ 원본 블록에 **tikz-reviewer** 에이전트(Agent, `subagent_type=tikz-reviewer`)를 띄워 라벨 겹침, 기하 오류, 시각 불일치를 잡는다. 검토자는 `.claude/rules/tikz-measurement.md`의 단계와 공식을 댄다. **NEEDS REVISION**이나 **REJECTED**면 반복한다.

1. 권고 수정을 Beamer `.tex` 원본(단일 원천)에 적용한다.
2. 고친 블록을 `extract_tikz.tex`에 다시 복사한다.
3. 예방 점검(1단계)과 컴파일을 다시 한다.
4. SVG를 다시 만들고 다시 동기화한다.
5. tikz-reviewer를 다시 부른다.

**APPROVED**가 나오면 멈춘다(최대 5라운드).

### 9단계: 결과 보고

## 원천 원칙
TikZ 도식은 반드시 Beamer `.tex`에서 먼저 고치고, 그다음 `extract_tikz.tex`에 글자 그대로 복사한다. `.claude/rules/single-source-of-truth.md` 참고.
