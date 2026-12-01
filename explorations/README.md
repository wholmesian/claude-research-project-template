# 탐색 (`explorations/`)

가볍게 시도해 보는 작업을 두는 곳이다. 여기서는 정의·임계값을 바꿔 시험해 볼 수 있지만, 결과는 "탐색"이고 보고서·논문에 바로 쓰지 않는다. 정식으로 쓰려면 졸업 체크리스트를 거쳐 `stages/`로 간다.

- 규칙 전체: `.claude/rules/explorations.md`(R12). 이 폴더의 파일을 다룰 때 Claude가 읽는다.
- 새 탐색: `YYYY-MM-DD_<이름>/` 폴더를 만들고 `TEMPLATE_README.md` → `README.md`, `TEMPLATE_SESSION_LOG.md` → `SESSION_LOG.md`로 복사한다. 아래 "진행 중" 표에 한 줄 넣는다.
- 끝낼 때: 졸업이든 포기든 사용자가 정한다. `ARCHIVE/graduated_YYYY-MM-DD_<이름>/` 또는 `ARCHIVE/abandoned_YYYY-MM-DD_<이름>/`으로 옮기고 아래 "보관" 표로 줄을 옮긴다. 보관한 폴더는 고치지 않는다.
- `python tools/lint_docs.py`가 표와 실제 폴더가 맞는지 확인한다(`EXPLORE-INDEX`).

## 진행 중

| 폴더 | 시작일 | 질문(한 줄) | 상태 |
|---|---|---|---|

## 보관

| 폴더 | 결과 | 한 줄 요약 |
|---|---|---|
