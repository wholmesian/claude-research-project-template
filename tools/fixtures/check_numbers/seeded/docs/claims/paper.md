# 장부: paper (오류를 심은 예제)

## 주장

| ID | 값 | 출처(경로#키) | 스크립트 | 허용 오차 | 상태 | 확인 날짜 | 메모 |
|---|---|---|---|---|---|---|---|
| C1 | 0.342 | `out/main.json#att` | | | PASS | 2000-01-01 | |
| C2 | 1205 | `out/main.json#n` | | exact | PASS | 2099-01-01 | |
| C3 | 44.1% | `out/main.json#share` | | | PASS | 2099-01-01 | |
| C4 | 0.50 | `out/main.json#att` | | | EXPLAINED | 2099-01-01 | 군집 자유도 보정 차이: 보정 시 0.50 |
| C5 | 0.1 | `out/missing.json#x` | | | | 2099-01-01 | |

## 표시

| ID | 파일 | 표시 자릿수 |
|---|---|---|
| C1 | `paper.md` | 3 |
| C1 | `slides.tex` | 2 |
| C2 | `paper.md` | 0 |
| C3 | `paper.md` | 1 |
