# Preambles

검수: 대상 외(참고 저장소 이식)

강의 슬라이드(`Slides/`)와 논문 원고(`paper/`)가 함께 쓰는 LaTeX/Beamer preamble이다. 엔진은 **XeLaTeX + kotex**다(pdfLaTeX로 컴파일하면 `header.tex`가 멈춘다).

## 강의에서 쓰기

```latex
\documentclass{beamer}
\input{header}   % TEXINPUTS=../Preambles 로 찾는다

\title{강의 제목}
\author{이름}
\date{\today}

\begin{document}
\frame{\titlepage}
% ...
\end{document}
```

`/compile-latex <파일>`로 컴파일한다. 스킬이 `TEXINPUTS`를 맞춰 준다. 손으로 컴파일하려면(PowerShell):

```powershell
cd Slides
$env:TEXINPUTS = "../Preambles;"
xelatex -interaction=nonstopmode YourLecture.tex
```

## 팔레트 계약

`header.tex`의 색 이름은 [`../Quarto/theme-template.scss`](../Quarto/theme-template.scss)의 SCSS 변수 이름과 **같아야** 한다. 그래야 Beamer와 Quarto가 같은 색을 쓴다.

`tools/check_palette_sync.py`가 두 파일의 색 이름과 HEX 값을 비교하고 어긋남을 알린다.

```bash
python tools/check_palette_sync.py
```

팔레트를 프로젝트에 맞게 바꿀 때:

1. `Preambles/header.tex`(LaTeX)와 `Quarto/theme-template.scss`(SCSS) **둘 다**의 HEX 값을 고친다.
2. 이름은 맞춰 둔다: `primary-blue`, `primary-gold`, `highlight-yellow`, `light-bg`, `jet`, `positive`, `negative`, `neutral`, `hi-slate`, `hi-green`, `hi-red`.
3. `python tools/check_palette_sync.py`를 돌린다. "in sync"가 나와야 한다.

## 들어 있는 것

- **한국어** — `kotex`. 한글 글꼴을 바꾸려면 `\input{header}` 뒤에 `\setmainhangulfont{...}`.
- **주장 장부 표지** — `\claim{C1}{0.342}`는 값 `0.342`만 찍는다. ID는 `docs/claims/<원고>.md` 장부와 숫자를 잇고, `python tools/check_numbers.py`가 이 표지를 읽는다. 슬라이드·원고의 숫자는 이 표지로 쓴다.
- **팔레트** — SCSS와 맞춘 색 11개.
- **Beamer 테마 지정** — structure, 제목, itemize, alert, block, 단순한 꼬리말. Beamer일 때만 적용(`\@ifclassloaded{beamer}`, `\makeatletter`/`\makeatother`로 감쌈).
- **TikZ 라이브러리** — `arrows.meta, positioning, calc, decorations.pathreplacing, fit, shapes.geometric, backgrounds`.
- **공유 TikZ 스타일** — `dag-node`, `decision-node`, `observed-edge`, `counterfactual-edge`, `confound-edge`, `observed-dot`, `counterfactual-dot`. `\input{header}`를 하는 강의 안에서 그린 도식용이다. `templates/tikz-snippets/` 모음은 이것을 불러오지 않는다(각 조각이 혼자 컴파일되도록 팔레트와 스타일을 안에 정의). 조각을 강의로 옮길 때 이 이름으로 바꾼다.
- **편의 매크로** — `\muted{...}`, `\key{...}`, `\good{...}`, `\bad{...}`, `\transitionslide{...}`.

## 늘리기

강의가 필요로 하는 패키지는 이 파일이 아니라 각 강의의 `\input{header}` *뒤에* 넣는다. preamble을 작고 점검하기 쉽게 두기 위해서다. 모든 강의가 정말 필요로 할 때만 `header.tex`에 넣는다.

강의 하나에만 쓰는 preamble(드묾)은 `Preambles/lectureN-addon.tex`로 만들고 `header.tex` 다음에 `\input`한다.
