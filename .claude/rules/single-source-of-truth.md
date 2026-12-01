---
paths:
  - "Figures/**/*"
  - "Quarto/**/*.qmd"
  - "Slides/**/*.tex"
---

# 단일 원천: 강제 절차

검수: 대상 외(참고 저장소 이식)

**Beamer `.tex` 파일이 모든 내용의 권위 있는 원천이다.** 나머지는 모두 거기서 파생된다.

## 원천 사슬

```
Beamer .tex (원천)
  ├── extract_tikz.tex → PDF → SVG (파생)
  ├── Quarto .qmd → HTML (파생)
  ├── Bibliography_base.bib (공유)
  └── Figures/LectureN/*.parquet 또는 *.csv → Python plotly 그림 (데이터 원천)

파생 산출물을 따로 고치지 않는다.
변경은 언제나 원천 → 파생 방향으로 전파한다.
```

그림 데이터는 `stages/<단계>/` 또는 `explorations/`의 Python 코드가 만든다. 숫자를 슬라이드에 옮길 때는 주장 장부 표지(LaTeX `\claim{C1}{0.342}`, Quarto `0.342<!--C1-->`)를 붙인다.

---

## TikZ 최신성 절차 (필수)

**Quarto 슬라이드에서 TikZ SVG를 쓰기 전에, 그것이 현재 Beamer 원천과 같은지 확인한다.**

### 차이 확인 절차

1. Beamer `.tex`에서 TikZ 블록을 읽는다
2. `Figures/LectureN/extract_tikz.tex`에서 대응 블록을 읽는다
3. 좌표, 라벨, 색, 불투명도, 기준점(anchor)을 하나하나 비교한다
4. 하나라도 다르면: Beamer에서 `extract_tikz.tex`를 갱신하고, 다시 컴파일하고, SVG를 다시 만든다
5. 그다음에야 QMD에서 SVG를 참조한다

### 다시 추출할 때

다음 경우에는 TikZ 그림을 모두 다시 추출한다.
- 마지막 추출 뒤 Beamer `.tex`가 바뀌었을 때
- 새 Quarto 번역을 시작할 때
- TikZ 관련 품질 문제가 보고됐을 때
- QMD 변경을 담은 커밋 전

---

## 환경 대응 (필수)

**번역을 시작하기 전에 Beamer의 모든 환경에 CSS 대응이 있어야 한다.**

1. Beamer 원천에서 사용자 정의 환경을 모두 찾는다
2. 각각을 테마 SCSS 파일과 대조한다
3. SCSS에 없는 환경이 있으면 번역 **전에** 만든다

---

## 내용 충실도 점검표

```
[ ] 프레임 수: Beamer 프레임 == Quarto 슬라이드
[ ] 수식: 모든 수식이 같은 표기로 나온다
[ ] 인용: 모든 \cite에 Quarto @key가 있다
[ ] 환경: 모든 Beamer 상자에 CSS 대응이 있다
[ ] 그림: 모든 \includegraphics에 SVG 또는 plotly 대응이 있다
[ ] 추가 없음: Beamer에 없는 슬라이드를 Quarto가 만들지 않는다
[ ] 누락 없음: Beamer의 모든 내용이 Quarto에 나온다
[ ] 숫자 표지: Beamer의 \claim 숫자가 Quarto에서 같은 값과 <!--C#--> 표지로 나온다
```
