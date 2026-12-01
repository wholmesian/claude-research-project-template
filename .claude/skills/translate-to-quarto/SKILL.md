---
name: translate-to-quarto
description: Beamer `.tex` 강의를 Quarto RevealJS `.qmd` 거울본으로 옮긴다. TikZ 추출 → 슬라이드별 번역 → 인용 변환 → 동등성 QA 자동 실행의 여러 단계. 사용자가 "quarto로 옮겨 줘", "revealjs로", "html 버전 만들어", "beamer를 quarto로"라고 하거나 Beamer 강의를 웹에 낼 준비가 됐을 때 쓴다. 결과는 `Quarto/`.
argument-hint: "[LectureN_Topic.tex]"
---

# /translate-to-quarto — Beamer → Quarto 번역

Beamer LaTeX 강의를 Quarto RevealJS HTML 슬라이드로 통째로 옮긴다.

**Beamer `.tex`가 원천이다.** `.qmd`는 거울이고, 번역 중 찾은 정정은 `.tex`로 되돌린다(10단계).

**숫자 표지:** `.tex`의 `\claim{C1}{0.342}`는 `.qmd`에서 `0.342<!--C1-->`로 옮긴다. 값과 ID는 바꾸지 않는다.

## 0단계: 사전 점검

### 0A. 환경 동등성
Beamer의 사용자 정의 환경을 모두 찾고, 테마 SCSS(`Quarto/theme-template.scss`)에 대응 CSS가 있는지 확인한다. 없으면 **먼저** 만든다.

### 0B. TikZ 최신성
`/extract-tikz`로 SVG가 현재 Beamer 원본과 맞는지 확인한다.

### 0C. 그림 데이터 목록
대화형 그림에 필요한 데이터 파일(parquet 또는 CSV, `Figures/` 옆)을 모두 적는다.

### 0D. 인용 키 대응
Beamer의 인용을 모두 뽑아 참고문헌 키와 맞춘다.

## 1단계: 번역 준비
- Beamer 원본 전체를 읽고 frame 수를 센다
- 그림 목록(TikZ → SVG, Python 그림 → plotly, 그 밖 → SVG)

## 2단계: QMD 파일과 YAML 머리
- 표준 RevealJS YAML(테마, 로고, 꼬리말, 참고문헌, `lang: ko`). 출발점은 `Quarto/TEMPLATE.qmd`
- 필요하면 데이터 읽기용 `{python}` 설정 청크

## 3단계: 슬라이드별 번역
- `beamer-translator` 에이전트에 맡긴다
- frame 하나 = 슬라이드 하나
- 수식은 글자 그대로, 환경 동등, 글자 크기 줄이지 않음

## 4단계: TikZ 도식
추출한 SVG를 0부터 세는 번호로 참조한다.

## 5단계: Python 그림 (plotly 우선)
데이터 파일에서 대화형 plotly(`{python}` 청크), TikZ·복잡한 그림은 정적 SVG.

## 6단계: 첫 렌더와 내용 충실도
렌더하고 슬라이드 수를 세고, **모든** 슬라이드를 보며 문제를 찾는다.

## 6.5단계: 교육 검토
시각 다듬기 전에 `pedagogy-reviewer`를 돌린다.

## 7단계: 시각 다듬기
의미 색, 전환 슬라이드, 틀 잡는 문장.

## 8단계: 교정
QMD 파일에 `/check-writing`(`prose-reviewer`, `--proof` 모드).

## 9단계: 마지막 확인
렌더한 뒤 결과를 직접 확인한다(렌더된 HTML, 사용자가 준 스크린샷이나 PDF 내보내기). 그림이 모두 있는지, 넘침이 없는지, 모든 환경에 스타일이 붙었는지.

## 10단계: Beamer 원본 동기화
찾은 정정을 Beamer 원본에 반영한다. 숫자·주장 문장 정정은 고치지 않고 사용자에게 보고한다.

## 11단계: 동등성 QA와 기록
새 거울본에 `/qa-quarto`를 돌린다. 그다음 세션 로그를 갱신하고, 커밋할 준비가 됐다고 사용자에게 알린다. 이 스킬은 커밋하지 않는다(커밋은 사용자가 요청할 때만).
