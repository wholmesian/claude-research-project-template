---
name: deploy
description: Quarto `.qmd` 슬라이드를 HTML로 렌더하고 배포 폴더 `site/`로 동기화한다(`python tools/sync_to_site.py`). `docs/`는 내부 문서라 절대 건드리지 않는다. 사용자가 "배포", "슬라이드 공개", "site에 올려", "렌더하고 내보내"라고 하거나 공개할 Quarto 수정 뒤 쓴다. 로컬 렌더만 할 때는 `quarto render`를 직접 쓴다.
argument-hint: "[LectureN 또는 'all'] [--with-code]"
---

# /deploy — 슬라이드를 site/로

Quarto 슬라이드를 렌더하고 모든 파일을 `site/`로 모은다. **`docs/`에는 아무것도 쓰지 않는다**(T의 `docs/`는 내부 문서).

## 절차

1. **동기화 스크립트 실행:**
   - `$ARGUMENTS`가 있으면(예: "Lecture4"): `python tools/sync_to_site.py Lecture4`
   - 없거나 `all`이면: `python tools/sync_to_site.py`(모든 강의)
   - 분석 코드도 공개하려면 사용자가 명시적으로 요청할 때만 `--with-code`를 붙인다

2. **배포 확인:**
   - `site/slides/`에 HTML이 있는지
   - `_files/` 폴더(RevealJS 자산)가 복사됐는지
   - `site/Figures/`가 `Figures/`와 같은지
   - `--with-code`를 썼으면 `site/files/code/`에 Python 스크립트가 있는지
   - `quarto`가 없다고 알렸으면 렌더하지 않은 것이다. 옛 HTML이 복사됐을 수 있다고 사용자에게 말한다

3. **대화형 그림 확인**(해당하면):
   - 렌더된 HTML에서 plotly 위젯 수를 Grep
   - 기대한 수와 맞는지

4. **TikZ SVG 확인**(해당하면):
   - 참조된 SVG가 모두 `site/Figures/LectureN/`에 있는지

5. **렌더 도장:** `python tools/stamp_render.py`(또는 강의 이름). site 사본이 방금 렌더한 파일과 다르면 거부한다 — 동기화를 다시 한다.

6. **브라우저로 확인:**
   - `Start-Process site/slides/LectureX_Name.html`(Windows), `open ...`(macOS), `xdg-open ...`(Linux)
   - 슬라이드가 렌더되고, 그림이 보이고, 넘기기가 되는지

7. **사용자에게 결과 보고.** 웹 공개(호스팅·푸시)는 사용자가 한다.

## 동기화 스크립트가 하는 일
- `Quarto/`의 모든 `.qmd` 렌더(`*_backup*` 건너뜀, `quarto`가 없으면 알리고 건너뜀)
- HTML과 `_files/` 폴더를 `site/slides/`로 복사
- `Slides/`의 Beamer PDF를 `site/slides/`로 복사
- `Figures/`를 `site/Figures/`로 미러(대상에만 있는 파일은 지움)
- `--with-code`일 때만 `stages/` 아래 `*.py`를 `site/files/code/`로 복사(슬라이드 옆에 공개)
