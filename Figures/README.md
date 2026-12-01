# Figures

검수: 대상 외(참고 저장소 이식)

슬라이드(`Slides/`, `Quarto/`)와 원고(`paper/`)가 쓰는 그림 원본을 둔다. 강의별 하위 폴더(`Figures/Lecture1/`)를 쓰고, 그림을 그린 데이터(parquet 또는 CSV)는 그림 옆에 같은 이름으로 둔다. 정적 그림은 Python(matplotlib)으로, TikZ 도식은 `/extract-tikz`·`/new-diagram`으로 만든 SVG·PDF로 생성하며, 손으로 고친 그림 파일은 두지 않는다. `python tools/sync_to_site.py`가 이 폴더를 `site/Figures/`로 그대로 복사한다.
