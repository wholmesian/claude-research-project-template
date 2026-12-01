---
name: compile-latex
description: Beamer 슬라이드(`Slides/*.tex`)나 논문 원고(`paper/*.tex`)를 XeLaTeX + kotex로 컴파일한다(3회 + bibtex 또는 biber). 사용자가 "컴파일", "슬라이드 빌드", "PDF 다시 만들어", "latex 돌려", "원고 컴파일"이라고 하거나 `.tex`가 PDF를 못 만드는 이유를 물을 때 쓴다.
argument-hint: "[.tex 뺀 파일 이름, 원고는 paper/main]"
---

# /compile-latex — LaTeX 컴파일

슬라이드나 원고를 XeLaTeX로 인용까지 풀어 컴파일한다. 한국어는 kotex(`Preambles/header.tex`와 `paper/main.tex`가 불러온다).

## 절차

0. **대상 정하기**: 인자가 `paper/`로 시작하면 원고(`paper/` 폴더), 아니면 슬라이드(`Slides/` 폴더). 아래 `<DIR>`은 그 폴더, `<NAME>`은 확장자 뺀 파일 이름이다. 참고문헌 도구는 원본 preamble을 보고 정한다: `biblatex`를 쓰면 **biber**, 아니면 **bibtex**.

1. **3회 컴파일**:

```bash
cd <DIR>
TEXINPUTS=../Preambles:$TEXINPUTS xelatex -interaction=nonstopmode <NAME>.tex
BIBINPUTS=..:$BIBINPUTS bibtex <NAME>        # biblatex면: biber <NAME>
TEXINPUTS=../Preambles:$TEXINPUTS xelatex -interaction=nonstopmode <NAME>.tex
TEXINPUTS=../Preambles:$TEXINPUTS xelatex -interaction=nonstopmode <NAME>.tex
```

PowerShell(Windows, 경로 구분자 `;`):

```powershell
cd <DIR>
$env:TEXINPUTS = "../Preambles;"; $env:BIBINPUTS = "..;"
xelatex -interaction=nonstopmode <NAME>.tex
bibtex <NAME>        # biblatex면: biber <NAME>
xelatex -interaction=nonstopmode <NAME>.tex
xelatex -interaction=nonstopmode <NAME>.tex
```

**대안(latexmk, bibtex·biber를 알아서 고른다):**
```bash
cd <DIR>
TEXINPUTS=../Preambles:$TEXINPUTS BIBINPUTS=..:$BIBINPUTS latexmk -xelatex -interaction=nonstopmode <NAME>.tex
```

2. **경고 확인:**
   - 출력·`.log`에서 `Overfull \hbox` 경고
   - `undefined citations`나 `Label(s) may have changed`
   - kotex 글꼴 경고(`Font ... not found`, 빠진 한글 글자 `Missing character`)
   - 찾은 문제를 보고한다

3. **PDF를 연다**(눈으로 확인):
   ```powershell
   Start-Process <DIR>/<NAME>.pdf      # Windows
   # open <DIR>/<NAME>.pdf             # macOS
   # xdg-open <DIR>/<NAME>.pdf         # Linux
   ```

4. **결과 보고:**
   - 컴파일 성공·실패
   - overfull hbox 경고 수
   - 정의 안 된 인용
   - PDF 페이지 수
   - 원고·슬라이드에 `\claim` 표지가 있으면 `python tools/check_numbers.py` 실행을 권한다(장부 대조)

## 왜 3회인가
1. 첫 xelatex: 인용 키가 든 `.aux`를 만든다
2. bibtex(또는 biber): `.aux`를 읽어 서식 갖춘 참고문헌(`.bbl`)을 만든다
3. 둘째 xelatex: 참고문헌을 넣는다
4. 셋째 xelatex: 최종 쪽번호로 상호 참조를 모두 푼다

## 중요
- **늘 XeLaTeX**, pdflatex는 쓰지 않는다(kotex·`header.tex`가 XeLaTeX를 요구)
- **TEXINPUTS**가 필요하다: Beamer 테마·preamble이 `Preambles/`에 있다
- **BIBINPUTS**가 필요하다: `Bibliography_base.bib`가 저장소 루트에 있다
- 빌드 부산물(`*.aux`, `*.log`, `*.bbl`, `*.bcf`, `*.run.xml` 등)은 git에 넣지 않는다
