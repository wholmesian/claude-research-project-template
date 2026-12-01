# paper

검수: 대상 외(참고 저장소 이식)

논문 원고(LaTeX)를 둔다. `main.tex`는 최소 한국어 원고(XeLaTeX + kotex)다.

- 컴파일: `/compile-latex paper/main`(XeLaTeX 3회 + bibtex 또는 biber). 참고문헌은 저장소 루트 `Bibliography_base.bib`.
- 숫자는 `\claim{C1}{0.342}`처럼 주장 장부 표지로 쓰고, 장부는 `docs/claims/<원고>.md`다. 점검: `/audit-claims`, `python tools/check_numbers.py`.
- 그림은 `Figures/`에서 가져온다. 빌드 부산물(`*.aux`, `*.log`, `*.bbl` 등)은 git에 넣지 않는다.
