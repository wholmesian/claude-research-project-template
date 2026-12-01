---
paths:
  - "Slides/**/*.tex"
  - "Quarto/**/*.qmd"
---

# Beamer → Quarto 자동 동기화

검수: 대상 외(참고 저장소 이식)

**Quarto 짝이 있는 Beamer `.tex`를 고치면, 같은 작업 안에서 `.qmd`에도 같은 변경을 적용하고, 둘 다 빌드한 뒤에 완료를 보고한다.** 사용자는 두 파일이 함께 움직인다고 믿고, 따로 요청하지 않아도 되어야 한다. 어긋남을 고치지 않고 알리기만 하면 짝이 낡은 채 남는다. Quarto 쪽에만 있어도 되는 장식은 아래 "우선순위"를 본다.

## 강의 대응표

<!-- 강의에 맞게 이 표를 고친다 -->
| 강의 | Beamer | Quarto |
|---------|--------|--------|
| 1 | `Slides/Lecture1_Topic.tex` | `Quarto/Lecture1_Topic.qmd` |
| 2 | `Slides/Lecture2_Topic.tex` | `Quarto/Lecture2_Topic.qmd` |
<!-- 강의를 만들 때마다 행을 더한다 -->

## 작업 순서 (매번)

1. Beamer `.tex`에 수정을 적용한다
2. **곧바로** Quarto `.qmd`에 같은 수정을 적용한다
3. Beamer를 컴파일한다(XeLaTeX + kotex, 3회)
4. Quarto를 렌더링하고 배포 폴더에 반영한다(`python tools/sync_to_site.py LectureN`, 출력은 `site/slides/`)
5. 그다음에야 완료를 보고한다

## LaTeX → Quarto 번역 참조

| Beamer | Quarto 대응 |
| ------ | ----------------- |
| `\muted{text}` | `[text]{style="color: #525252;"}` |
| `\key{text}` | `[**text**]{.emorygold}` |
| `\textcolor{positive}{text}` | `[text]{.positive}` |
| `\textcolor{negative}{text}` | `[text]{.negative}` |
| `\item text` | `- text` |
| `\begin{highlightbox}` | `::: {.highlightbox}` |
| `\begin{methodbox}` | `::: {.methodbox}` |
| `$formula$` | `$formula$` (같음) |
| `\claim{C1}{0.342}` | `0.342<!--C1-->` |

## 동기화하지 않는 경우

- Quarto 파일이 아직 없을 때
- LaTeX 전용 기반 변경일 때(preamble, 테마 파일)
- Quarto 동기화를 건너뛰라는 지시를 받았을 때

## Quarto 파일에 번역 후 손으로 고친 부분이 있을 때의 우선순위

이 규칙(자동 동기화)과 [`single-source-of-truth.md`](single-source-of-truth.md)(Beamer가 권위)는 사람이 Quarto를 손으로 고친 뒤 충돌할 수 있다. 해결 방법:

1. **Beamer가 계속 권위를 가진다.** Quarto에 *내용*(새 슬라이드, 다른 수식)을 더한 손 수정은 단일 원천 위반이다. 먼저 Beamer로 옮기고 다시 아래로 동기화한다.
2. **표현만의 차이는 허용한다.** HTML 전용 장식(예: `.smaller`, `{.scrollable}`, plotly 삽입)은 Quarto에만 있어도 된다. Beamer 수정을 전파할 때 이것을 지우지 않는다. 덮어쓰기 전에 차이를 본다.
3. **애매하면 Beamer에서 Quarto를 다시 만든다**(예: `/translate-to-quarto [file]`을 임시 경로로 실행하고 기존 Quarto와 비교). 구조를 비교한 뒤 HTML 전용 장식을 살려 손으로 합친다.
4. **두 파일이 구조적으로 어긋났으면**(슬라이드 수 불일치, 절 순서 변경) 버그로 본다. Beamer를 먼저 고치고 `/translate-to-quarto`로 Quarto를 처음부터 다시 만든다.

## 이 표를 갱신할 때

새 Quarto 번역을 만든 뒤 위 대응표에 더한다.
