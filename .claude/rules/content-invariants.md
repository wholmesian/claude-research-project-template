---
paths:
  - "Slides/**/*.tex"
  - "Quarto/**/*.qmd"
  - "Quarto/**/*.scss"
  - "Preambles/header.tex"
  - "paper/**/*.tex"
  - "stages/**/*.py"
  - "explorations/**/*.py"
---

# 내용 불변 조건 (INV-1 - INV-12)

검수: 대상 외(참고 저장소 이식)

이 저장소에서 만드는 내용에 대한, 번호가 붙은 양보할 수 없는 규칙이다. 비평·검토·감사 에이전트는 문제를 지적할 때 번호로 인용한다(예: "INV-3 위반"). clo-author의 강제 방식을 바탕으로 했다.

`paper/**/*.tex`도 범위에 넣은 이유: INV-5(단일 참고문헌)와 INV-10(상대 경로)은 LaTeX 원고에도 그대로 적용된다. 슬라이드 전용 조건(INV-1 - INV-4, INV-6 - INV-8)은 원고에 적용하지 않는다.

## 슬라이드 불변 조건

- **INV-1: 색상표 동기화.** `Preambles/header.tex`의 색 이름은 `Quarto/theme-template.scss`의 SCSS 변수와 같아야 한다. `python tools/check_palette_sync.py`로 확인한다. 한쪽에 새 색을 더하면 다른 쪽에도 더한다.
- **INV-2: Beamer↔Quarto 표기 일치.** Beamer `.tex` 슬라이드의 모든 수학 기호, 변수 이름, 아래첨자는 Quarto `.qmd` 짝에 똑같이 나와야 한다. 두 파일의 표기 어긋남은 치명 버그다. 주장 장부 숫자(`\claim{C1}{…}` ↔ `…<!--C1-->`)도 같은 값이어야 한다.
- **INV-3: Quarto CSS 재정의 계약.** Bootstrap 기본값을 이겨야 하는 스타일(예: 인라인 코드 색, 코드 블록 배경)은 SCSS 파일이 아니라 `include-in-header`에 원시 `<style>` 태그로 둔다. SCSS는 Bootstrap의 cascade를 이길 필요가 없는 스타일에만 쓴다. 그렇지 않으면 Bootstrap 자체 선택자가 우선순위 싸움에서 이긴다.
- **INV-4: TikZ는 SVG로.** 브라우저는 PDF 이미지를 인라인으로 그리지 못한다. Quarto/HTML의 모든 TikZ 그림은 `/extract-tikz`로 만든 SVG여야 한다. `.qmd` 슬라이드에 `.pdf`를 넣지 않는다.
- **INV-5: 참고문헌은 하나.** `Bibliography_base.bib`가 정본 참고문헌이다. 강의별 `.bib`를 만들지 않는다. 모든 인용(슬라이드와 `paper/` 원고)은 이 한 파일에서 풀려야 한다.

## 슬라이드 설계 불변 조건

- **INV-6: `\pause`·overlay 금지.** Beamer `\pause`, `\only`, `\visible`, `\onslide` 명령은 금지다. 이유는 `.claude/rules/no-pause-beamer.md`.
- **INV-7: 슬라이드당 색 상자 최대 2개.** `keybox`, `definitionbox`, callout 환경을 남용하면 "상자 피로"가 생긴다. 슬라이드당 최대 두 개.
- **INV-8: 형식보다 동기 먼저.** 모든 정의 앞에는 동기를 주는 예, 직관, 현실 질문이 와야 한다. 동기 없는 수학은 없다.

## Python 그림·분석 코드 불변 조건

- **INV-9: 시드는 맨 위에서 한 번.** 난수를 쓰는 스크립트는 확률적 코드보다 앞, 맨 위에서 시드를 정확히 한 번 정한다(값은 `config/`에서 읽는다, `analysis-code.md` R1). 반복문·함수 안에서 다시 정하지 않는다.
- **INV-10: 상대 경로만.** 절대 경로(`C:\...`, `/Users/...`, 홈 디렉터리 확장)를 쓰지 않는다. 모든 경로는 저장소 루트 기준 상대 경로. 운영체제 간 호환을 위해 `pathlib.Path`를 쓴다.
- **INV-11: Beamer용 그림은 투명 배경.** Beamer 슬라이드용 그림을 만드는 모든 matplotlib `savefig()` 호출에 `transparent=True`를 넣는다.
- **INV-12: 모든 그림에 프로젝트 테마.** 모든 matplotlib 그림은 프로젝트의 사용자 정의 스타일(`figures.md` R11)을 쓴다. 커밋된 그림에 기본 스타일이 그대로 나오면 안 된다.
