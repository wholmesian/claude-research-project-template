---
name: simulation-study
description: 재현 가능한 몬테카를로 시뮬레이션(Python). 가정 체계 선언과 확인 코드, 모수로 정한 DGP와 참값, 추정량 격자, SeedSequence로 나눈 반복, 편향·경험적 SE·RMSE·포함률·크기·검정력과 몬테카를로 표준오차, 수렴 실패 집계, 반복별 원자료 저장. 결과를 보이기 전에 sim-reviewer 에이전트로 검토한다. 사용자가 "시뮬레이션", "몬테카를로", "추정량 비교", "포함률 확인"이라고 할 때 쓴다.
argument-hint: "<무엇을 시험하나> [--reps R] [--input docs/specs/명세.md]"
disable-model-invocation: true
---

# /simulation-study — 몬테카를로 시뮬레이션 (Python)

**DGP, 참값, 유지하는 가정은 사용자가 정한다.** Claude는 사용자 설명을 코드로 옮기고, 빈 곳은 추측하지 않고 묻는다.

## 0. 설계 요약 (코드 전에)

```markdown
## 시뮬레이션 설계
- 질문: <무엇을 알고 싶나: 편향? 포함률? 두 추정량 비교?>
- 추정 대상(estimand): <정확히>
- 유지하는 가정: <전체 목록>
- 가정 체계: 가정 안(within) / 가정 하나를 푼 실행(out-of-assumption: 어느 가정, 강도 격자)
- DGP 모수 격자: <n, 효과, 상관 등>
- 추정량: <이름: 각각 무엇을 추정하나>
- 반복 수 R과 근거: 포함률 MCSE를 ±0.005로 원하면 R ≈ 0.95·0.05/0.005² ≈ 1900
- 시드: config/<파일>#<키>
- 저장 위치: stages/<단계>/ 또는 explorations/<폴더>/
```

사용자 확인을 받은 뒤 진행한다.

## 1. 계약 (반드시 지킨다)

- **가정 체계를 스크립트 머리에 선언**하고, 가정마다 **실제 확인 코드**를 넣는다(큰 표본에서의 assert, 조건수, 모수 범위 확인). 주석만 있으면 "주장"이지 "확인"이 아니다.
- **방화벽:** 가정을 푼 실행은 **정확히 한 가정만** 풀고 나머지는 고정하며, 강도를 격자로 키운다(극단값 하나가 아니라). 그 결과를 "가정이 성립할 때"의 주장(일치성, SE 타당성, 명목 포함률) 근거로 쓰지 않는다.
- **참값은 모수에서 계산**한다. 추정치에서 가져오지 않는다.
- 추정량마다 **추정 대상이 참값과 맞는지** 적는다. 맞지 않는 참값과 비교한 것은 발견이 아니라 버그다.

## 2. 코드 뼈대

```python
"""sim_<이름>.py
가정 체계: within | out-of-assumption(<푼 가정>, 강도 격자 <...>)
추정 대상: <...>
유지 가정과 확인:
  A1 <...>  -> check_A1()에서 확인
"""
import numpy as np, pandas as pd

def generate_data(n, params, rng):
    ...                                   # 모수로만 데이터를 만든다
    return df, true_value(params)         # 참값은 모수에서

def check_assumptions(params, rng):       # 시작할 때 한 번 실행, 실패하면 중단
    ...

def est_a(df):                            # 추정량: dict(est, se, ci_lo, ci_hi, converged)
    ...

def run(params, R, seed):
    children = np.random.SeedSequence(seed).spawn(R)   # 반복마다 독립 스트림
    rows = []
    for r, child in enumerate(children):
        rng = np.random.default_rng(child)
        df, truth = generate_data(params["n"], params, rng)
        for name, f in ESTIMATORS.items():
            try:
                out = f(df)
            except Exception as e:                       # 실패는 버리지 않고 센다
                out = dict(est=np.nan, se=np.nan, ci_lo=np.nan, ci_hi=np.nan, converged=False, error=type(e).__name__)
            rows.append(dict(rep=r, estimator=name, truth=truth, **params, **out))
    return pd.DataFrame(rows)
```

- 병렬이면 `children`을 작업 단위로 나눠 넘긴다(작업자마다 시드를 새로 만들지 않는다).
- 실수 비교는 `np.isclose`. 결측은 `skipna`를 명시한다.

## 3. 지표 (추정량 × 시나리오, 참값 기준)

수렴한 반복만으로 계산하고, **수렴 실패 수를 함께** 보고한다. $R$은 수렴한 반복 수.

| 지표 | 계산 | MCSE |
|---|---|---|
| 편향 | $\overline{\hat\theta} - \theta$ | $s_{\hat\theta}/\sqrt{R}$ |
| 경험적 SE | $s_{\hat\theta}$ | $s_{\hat\theta}/\sqrt{2(R-1)}$ |
| RMSE | $\sqrt{\overline{(\hat\theta-\theta)^2}}$ | (부트스트랩 또는 생략 표시) |
| 포함률 | $\overline{\mathbf{1}[\text{lo} \le \theta \le \text{hi}]}$ | $\sqrt{p(1-p)/R}$ |
| 크기·검정력 | 귀무·대립 DGP의 기각률 | $\sqrt{p(1-p)/R}$ |
| SE 비율 | 평균 추정 SE / 경험적 SE | |

- **모든 주요 지표 옆에 MCSE.** MCSE보다 작은 차이로 추정량 순위를 매기지 않는다.

## 4. 저장

- 반복별 원자료(위 `DataFrame`)를 `output/sim_<이름>_raw.parquet`(없으면 CSV)로, 요약표를 `output/sim_<이름>_summary.csv`로, 실행 정보(시드, R, 패키지 버전, 커밋)를 JSON으로 남긴다.
- 그림은 R11 규칙. 포함률 그림에는 명목 수준 선과 ±2 MCSE 띠를 그린다.

## 5. 검토 (결과를 보이기 전에)

Agent 도구로 **`sim-reviewer`** 에이전트를 새 맥락으로 부른다(스크립트 경로, 설계 요약, 결과 요약표 경로). 치명·주요 지적을 보고에 함께 올린다. 고칠지는 사용자에게 묻는다(DGP·가정에 닿는 수정은 연구 판단).

## 6. 보고

결과 요약표, 수렴 실패, 크기 확인(검정이 있으면), 방화벽 표시("가정 안 실행 / 가정 X를 푼 실행")를 함께 보여 준다. 탐색이면 "탐색" 표시, 가설 실험이면 보고서·장부 절차를 따른다.

## 하지 않는 것

- DGP·참값·가정을 사용자 확인 없이 정하지 않는다.
- 실패한 반복을 조용히 빼지 않는다.
- 가정을 두 개 이상 한꺼번에 풀지 않는다.
