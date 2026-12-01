---
name: power-analysis
description: 사전(ex ante) 검정력 분석. 최소 검출 효과(MDE), 필요 표본, 주어진 표본의 검정력을 statsmodels로 계산하고, 공식이 없는 설계(DiD, IV, 패널, 군집)는 시뮬레이션으로 구한다. LLM 주석 검증처럼 "비율·일치도를 ±폭으로 추정하려면 몇 개?"를 구하는 정밀도 모드도 있다. 효과 크기는 대신 정하지 않고, 사후 검정력은 거절한다. 사용자가 "검정력", "표본 크기", "MDE", "몇 개를 봐야 하나"라고 할 때 쓴다.
argument-hint: "[--mode mde|n|power|precision] [--design two-group|proportion|coef|cluster|sim] [--input docs/specs/명세.md]"
disable-model-invocation: true
---

# /power-analysis — 검정력과 표본 크기 (Python)

검정력은 **설계 단계의 약속**이다. 이 스킬은 사용자가 가정한 효과·표본의 **결과를 계산**한다. 효과 크기를 그럴듯하게 지어내지 않는다.

## 0. 설계 확인 (계산 전에, 빠진 것은 한 번만 묻는다)

- **추정 대상과 검정:** 주 결과변수, 평균 차이 / 비율 / 회귀계수 / 일치도, 한쪽·양쪽, α(기본 0.05)
- **세 값 중 두 개:** 효과 크기, N, 검정력(기본 0.80). 효과는 **원 단위와 표준화 단위**(Cohen's d = 효과 / SD)를 둘 다 적는다. 효과의 출처(이론, 파일럿, 선행연구, 메타분석, "실질적으로 의미 있는 최소 크기")를 적는다.
- 기준 평균·SD(또는 기준 비율), 배정 비율(기본 1:1. 불균등이면 검정력이 줄어든다고 적는다)
- **군집:** 처치·관측이 묶여 있으면(작가 안 작품, 학교 안 학생) 군집 크기 m과 군집 내 상관 ρ(ICC). 설계 효과 $\mathrm{DEFF} = 1 + (m-1)\rho$, 유효 표본 $N_{\text{eff}} = N / \mathrm{DEFF}$.
- **다중 비교:** 주 검정 개수와 보정(Bonferroni, Holm, 없음). 비교 단위 검정력인지 묶음 전체인지.

계산 전에 이 내용을 "설계 요약"으로 보여 준다. 추정 대상이나 SD 출처가 모호하면 멈추고 묻는다. 이 값들은 연구 판단이므로 Claude가 고르지 않는다.

## 1. 해석적 계산 (statsmodels)

계산은 일회성 숫자가 아니라 **스크립트로 저장**한다(`stages/<단계>/power_<이름>.py` 또는 `explorations/<폴더>/`). 아래 조각은 이 템플릿에서 알려진 값으로 검증했다(t검정 d=0.5, α=.05, 검정력 .8 → 집단당 63.77).

```python
from statsmodels.stats.power import TTestIndPower, NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize, samplesize_confint_proportion, proportion_confint
from scipy import stats

# 두 집단 평균 차이 (ratio = n2/n1)
TTestIndPower().solve_power(effect_size=0.5, alpha=0.05, power=0.8, ratio=1.0, alternative="two-sided")  # 필요 n1
TTestIndPower().solve_power(nobs1=100, alpha=0.05, power=0.8, ratio=1.0)        # MDE (표준화)
TTestIndPower().power(effect_size=0.5, nobs1=64, alpha=0.05, ratio=1.0)          # 검정력

# 두 비율: Cohen's h. 집단당 n = 2 (z_{1-α/2} + z_{1-β})^2 / h^2  (한 집단 공식과 2배 차이 주의)
h = proportion_effectsize(0.5, 0.4)
NormalIndPower().solve_power(effect_size=h, alpha=0.05, power=0.8, ratio=1.0)

# 회귀계수 (정규근사): MDE = (z_{1-α/2} + z_{1-β}) * SE(b)
z = stats.norm.ppf(1 - 0.05 / 2) + stats.norm.ppf(0.8)
mde = z * se_b      # se_b: 파일럿·선행연구·설계에서 얻은 계수 표준오차
```

- **함정:** `effect_size`는 표준화 값(d, h)이다. 원 단위를 넣지 않는다. `nobs1`은 **첫 집단 크기**이고 총 N이 아니다. `ratio`는 `n2/n1`이다.
- **군집:** 위 결과의 N에 DEFF를 곱한 것이 필요한 총 관측 수다(또는 $N_{\text{eff}}$로 검정력 계산). 군집 수가 적으면(대략 30 미만) 정규근사가 낙관적이므로 2절 시뮬레이션을 권한다.
- **다중 비교:** Bonferroni면 `alpha = α / m`(전부 대 대조군 $m = K-1$, 모든 쌍 $m = K(K-1)/2$)으로 다시 계산하고, 비교 단위와 묶음 검정력을 둘 다 적는다.
- 효과 × N 격자로 **검정력 곡선**과 **MDE 대 N 곡선**을 그린다(그림은 R11 규칙).

## 2. 시뮬레이션 검정력 (공식이 없는 설계)

DiD·사건 연구, IV, 계열상관 있는 패널, 적은 군집, 비정규 결과, 닫힌 형태 SE가 없는 추정량이면 시뮬레이션으로 한다. `/simulation-study`의 틀을 그대로 쓴다(DGP 함수, 참값은 모수에서, `SeedSequence.spawn`).

1. 가정한 효과를 심은 DGP와 **귀무 DGP**(효과 0)를 만든다. DGP는 사용자 설명에서 옮기고, 빈 곳은 묻는다.
2. 추정량은 **실제 데이터에 쓸 그것**(같은 표준오차 방식)으로.
3. **크기 먼저:** 귀무 DGP의 기각률이 α 근처인지 확인한다(예: 반복 2000번이면 0.05 ± 3 × 0.0049). 크기가 맞지 않으면 검정력을 믿지 않는다.
4. 검정력 = 대립 DGP에서의 기각률, **몬테카를로 표준오차** $\sqrt{p(1-p)/R}$를 붙인다.
5. N(또는 군집 수, 기간 수) 격자로 곡선을 그리고, 반복별 원자료를 저장한다.

MCSE나 크기 확인이 없는 시뮬레이션 검정력은 아직 답이 아니다.

## 3. 정밀도 모드 (`--mode precision`)

검정이 아니라 **추정의 정밀도**가 목적일 때(예: LLM 라벨과 사람 라벨의 일치율을 ±0.05로 알고 싶다, R7).

```python
samplesize_confint_proportion(0.5, 0.05, alpha=0.05, method="normal")  # p=.5, 반폭 .05 -> 384.1 -> 385개
proportion_confint(308, 385, alpha=0.05, method="wilson")              # 실제 표본으로 구간 확인
```

- 예상 비율을 모르면 0.5(가장 보수적)를 쓴다고 적는다.
- 층화 표본(범주별 일치율)이면 **층마다** 필요한 수를 따로 계산한다.
- Cohen's κ, Krippendorff's α처럼 닫힌 형태가 마땅치 않은 지표는 2절 방식(예상 혼동 행렬로 라벨을 시뮬레이션하고 구간 폭을 본다)으로 구한다.

## 4. 결과 문단

사전등록 ADR이나 명세에 붙일 문단을 쓴다. 담을 것: 설계, α·한쪽/양쪽, 효과 크기와 **그 출처**, 원 단위와 표준화 단위, N(군집이면 군집 수·m·ρ·DEFF), 검정력, 다중 비교 보정, 시뮬레이션이면 반복 수·크기 확인 결과·MCSE, 스크립트 경로.

## 하지 않는 것

- **사후 검정력**("얻은 추정치로 본 검정력")은 거절한다. p값의 함수일 뿐 정보가 없다.
- 효과 크기·α·보정 방법을 대신 정하지 않는다.
- 등록처에 제출하지 않는다.
