---
paths:
  - "Slides/**/*.tex"
  - "Figures/**/*.tex"
  - "Preambles/**/*.tex"
  - "Figures/**/*.py"
  - "stages/**/*fig*.py"
  - "explorations/**/*fig*.py"
---

# TikZ·그림 측정 규칙

검수: 대상 외(참고 저장소 이식)

**라벨 위치는 모두 계산한다. 곡선 화살표를 눈대중으로 두지 않는다.** TikZ 그림과, 곡선 주석이 있는 matplotlib 그림에 적용한다.

> Scott Cunningham의 `tikz_rules.md`([MixtapeTools](https://github.com/scunning1975/MixtapeTools))를 바탕으로 했다. 출처 표시 후 사용.

LaTeX와 Python은 겹치는 라벨과 화살표를 가로지르는 곡선을 경고 없이 그린다. 검토자(`tikz-reviewer`)나 그림을 보는 사람이 눈으로 잡지만, 나중에 고치는 비용은 크다. 위치를 미리 계산하는 비용은 작다.

그림을 쓰거나, 추출하거나(`/extract-tikz`), 검토할 때(`tikz-reviewer`) 이 파일을 참조한다. 검토자는 충돌을 보고할 때 해당 공식이나 표의 행을 인용한다.

---

## 여섯 단계 절차

모든 그림에 차례대로 적용한다. 첫 단계에서 멈추지 않는다. 뒤 단계가 앞 단계가 놓친 충돌을 잡는다.

### 0단계: 슬라이드 간 일관성

같은 그림, 순환, 시각 요소가 여러 슬라이드에 나오면:

1. **색이 같아야 한다.** 31번 슬라이드에서 `slate`인 "Inspect" 노드는 32번에서도 `slate`다.
2. **배치가 같아야 한다.** 같은 노드가 같은 위치, 같은 간격, 같은 글자 크기.
3. **의도한 변경만 변경이다.** 32번이 병목을 표시하려 빨간 강조를 더했다면 그것만 달라야 한다.

```bash
# 같은 노드 이름을 쓰는 프레임 찾기
grep -n "node.*<shared-name>" Slides/LectureN.tex
```

### 1단계: Bézier 곡선

```bash
grep -n "bend" Slides/LectureN.tex
```

곡선 화살표마다:

**1.** 끝점과 굽힘 각도를 찾는다.

**2.** 곡선의 최대 깊이를 계산한다.

$$\text{max depth} = \frac{\text{chord length}}{2} \times \tan\!\left(\frac{\text{bend angle}}{2}\right)$$

**3.** 안전 거리:

$$\text{safe distance} = \text{max depth} + 0.5\,\text{cm}$$

**4.** 기준선에서 (굽는 방향으로) 안전 거리 안에 있는 라벨은 **반드시** 옮긴다.

**5.** 다른 화살표가 곡선을 가로지르는가? 되돌아가는 곡선이 아래로 굽는데 세로 화살표가 가운데를 지나면 교차한다. 굽힘 방향을 뒤집거나(`bend right` ↔ `bend left`) 곡선을 돌아가게 한다.

#### 미리 계산한 굽힘 표

| 굽힘 각도 | `tan(angle/2)` | 반현(half-chord) 곱수 |
|------------|---------------|---------------------------|
| 20° | 0.176 | × 0.18 |
| 25° | 0.222 | × 0.22 |
| 30° | 0.268 | × 0.27 |
| 35° | 0.315 | × 0.32 |
| 40° | 0.364 | × 0.36 |
| 45° | 0.414 | × 0.41 |

**계산 예.** 8.4 cm에 걸친 `bend left=35` 화살표:

- 반현: 4.2 cm
- 깊이: 4.2 × 0.315 = **1.32 cm**
- 안전 거리: 1.32 + 0.5 = **1.82 cm**
- 라벨은 `y ≤ −1.82`에 있어야 한다(−1.2도, −1.5도 아님)

### 2단계: 노드 사이 라벨 간격

두 노드 사이에 놓인 라벨마다:

$$
\begin{aligned}
\text{available gap} &= \text{center-to-center} - \tfrac{1}{2}\text{width}(A) - \tfrac{1}{2}\text{width}(B) \\
\text{usable space} &= \text{available gap} - 0.6\,\text{cm} \quad \text{(양쪽 0.3 cm 여백)}
\end{aligned}
$$

글자 크기로 라벨 폭을 추정한다.

| 글자 크기 | 글자당 폭 |
|-----------|---------------------|
| `\scriptsize` | 0.10 cm |
| `\footnotesize` | 0.12 cm |
| `\small` | 0.15 cm |
| `\normalsize` | 0.18 cm |

굵게: +10%. 고정폭: +15%. 한글은 글자당 폭이 라틴 문자보다 넓다(대략 2배)는 점을 감안한다.

`label width > usable space`이면 충돌이 확실하다. 라벨을 위나 아래로 옮기거나 줄인다.

**계산 예: "via the terminal" 문제.** 중심이 `x = 0`, `x = 6.5`인 5 cm 상자 두 개:

- 가장자리 사이 간격: 6.5 − 2.5 − 2.5 = 1.5 cm
- 쓸 수 있는 폭: 1.5 − 0.6 = 0.9 cm
- 라벨 "via the terminal"(`\small` 16자): 16 × 0.15 = 2.4 cm
- 2.4 > 0.9 → 충돌 → 라벨을 두 상자 위로 옮긴다.

### 3단계: 화살표 라벨 위치

모든 화살표 라벨은 위치 키워드를 선언한다(`tikz-prevention.md` 규칙 P4가 강제).

- 가로 화살표: `above` 또는 `below`.
- 세로 화살표: `left` 또는 `right`.
- 대각선: 여백이 더 많은 쪽.
- 곡선: 굽은 쪽 *바깥*에 `above`.

### 4단계: 경계 규칙 (라벨 대 도형)

**라벨이 도형 경계와 부딪혀도 컴파일러는 경고하지 않는다.** 도형 근처의 라벨은 보기 좋게 맞춘 위치가 아니라 계산한 도형 경계와 대조한다.

**최소 여유: 0.4 cm**(바깥이든 안쪽이든).

#### 원

`\draw (cx, cy) circle (r);` → 경계는 `y = cy − r`부터 `y = cy + r`.

```latex
% 틀림 — y = 2.0 라벨이 위쪽 가장자리에 정확히 얹힘
\draw (4, 0.5) circle (1.5cm);   % top edge: 0.5 + 1.5 = 2.0
\node at (4, 2.0) {Sample};      % COLLISION

% 맞음 — 0.4 cm 여유
\node at (4, 2.4) {Sample};      % 2.0 + 0.4 ✓
```

#### 사각형 / `FancyBboxPatch`

왼쪽 아래 `(x, y)`, 폭 `w`, 높이 `h` → 위쪽 가장자리 `y + h`. 같은 0.4 cm 규칙.

**따름 규칙: 크기가 다른 도형끼리 y 좌표를 맞추지 않는다.** 한 도형에 안전한 `y`가 다른 도형과는 부딪힐 수 있다. 도형마다 경계를 계산한다.

#### matplotlib / Python 그림

같은 규칙이 적용된다. `va='center'`인 `ax.text()`는 기준점 위아래로 글자 높이의 절반쯤 뻗는다. `FancyBboxPatch`나 `Circle` 근처에 글자를 둘 때 이를 감안한다.

### 4b단계: matplotlib `arc3` 화살표

matplotlib의 `connectionstyle='arc3,rad=R'`에는 정확한 Bézier 대응이 있다. **라벨을 두기 전에 곡선이 지나는 곳을 반드시 계산한다.**

제어점:

```python
# 시작 (x1, y1), 끝 (x2, y2), 굽힘 매개변수 R
cx = (x1 + x2) / 2 + R * (y2 - y1)
cy = (y1 + y2) / 2 - R * (x2 - x1)
```

매개변수 `t ∈ [0, 1]`에서 곡선 위치:

```
B(t) = (1 - t)^2 * P0 + 2 * (1 - t) * t * P1 + t^2 * P2
```

복사해 쓰는 도우미 함수. `arc3`를 쓰는 Python/matplotlib 그림에 넣는다.

```python
import numpy as np

def arc3_control_point(x1, y1, x2, y2, rad):
    """Control point for matplotlib's arc3 connectionstyle."""
    dx, dy = x2 - x1, y2 - y1
    cx = (x1 + x2) / 2 + rad * dy
    cy = (y1 + y2) / 2 - rad * dx
    return cx, cy

def find_t_for_x(target_x, x1, cx, x2, num_samples=1000):
    """Bézier parameter t where x(t) ≈ target_x."""
    ts = np.linspace(0, 1, num_samples)
    xs = (1 - ts) ** 2 * x1 + 2 * (1 - ts) * ts * cx + ts ** 2 * x2
    return ts[np.argmin(np.abs(xs - target_x))]

def bezier_y_at_t(t, y1, cy, y2):
    """Y-coordinate of quadratic Bézier at parameter t."""
    return (1 - t) ** 2 * y1 + 2 * (1 - t) * t * cy + t ** 2 * y2
```

두 도형 사이 간격의 가운데에서 arc3 화살표에 라벨 붙이기:

```python
cx, cy   = arc3_control_point(x1, y1, x2, y2, rad)
t_mid    = find_t_for_x(gap_mid_x, x1, cx, x2)
curve_y  = bezier_y_at_t(t_mid, y1, cy, y2)
ax.text(gap_mid_x, curve_y + 0.35, label,
        ha="center", va="bottom",
        bbox=dict(facecolor="white", edgecolor="none", alpha=0.8, pad=1))
```

**띄우는 방향.** 곡선이 위로 굽으면 라벨은 위(`va="bottom"`). 아래로 굽으면 라벨은 아래(`va="top"`). 직선이면 위.

### 4c단계: 글자 쌍의 기준점 기반 가운데 맞춤

여러 줄 글자는 한 줄 글자보다 기준점에서 더 멀리 뻗는다. 그래서 대칭 y 좌표가 눈에는 비대칭 배치가 된다.

```python
# 틀림 — 좌표는 대칭, 눈에는 비대칭
title_y = box_mid_y + 0.7   # va='center'인 두 줄 제목 → 위가 무거움
math_y  = box_mid_y - 0.7   # va='center'인 한 줄 수식 → 너무 낮음

# 맞음 — 가운데에서 바깥으로 기준점 잡기
ax.text(x, box_mid_y + 0.15, "Title\nLine 2", va="bottom", ...)  # 위로 자람
ax.text(x, box_mid_y - 0.15, r"$\hat{\beta}$", va="top",    ...) # 아래로 자람
```

### 5단계: 여백 (필수)

서로 다른 시각 대상의 모든 쌍(라벨, 화살표, 상자, 축 선, 눈금, 곡선 끝점)은 눈에 보이는 여백을 가진다. 최소 여유:

| 대상 쌍 | 최소 여유 |
|---|---|
| 라벨 ↔ 라벨 | 0.3 cm |
| 라벨 ↔ 축 선 | 0.3 cm |
| 라벨 ↔ 화살표 | 0.3 cm |
| 화살표 시작점 ↔ 상자 가장자리 | 0.15 cm |
| 라벨 ↔ 도형 경계 | 0.4 cm (4단계) |
| 모든 대상 ↔ 슬라이드 가장자리 | 0.5 cm |

추가 점검:

- 여러 줄 노드: `align=center`인가?
- 슬라이드 가장자리에 잘린 노드가 없는가(0.5 cm 여백)?
- 배율을 줬다면 좌표만이 아니라 노드도 함께 줄었나(`tikz-prevention.md` P3)?
- 화살표 색과 stealth 크기가 덱 전체에서 일관적인가?

### 5b단계: 그린 곡선 (정규분포, 임의 함수)

TikZ `\draw plot`은 곡선을 그리지만 주변 대상과의 충돌은 전혀 검사하지 않는다.

**규칙.** 그린 곡선마다, 다른 대상이 있는 모든 x 좌표에서 곡선의 y 값을 계산한다. 0.3 cm 여유를 확인한다.

`plot ({A*\x}, {B + C*exp(-\x*\x/2)})` 꼴의 가우스 곡선:

- 꼭대기: `x = 0`에서 `y_peak = B + C`.
- TikZ x 좌표 X에서: `x_norm = X / A`, `y = B + C * exp(-x_norm^2 / 2)`.

**계산 예.** 곡선 `plot ({1.5*\x}, {0.3 + 2.0*exp(-\x*\x/2)})`:

- 꼭대기: 0.3 + 2.0 = 2.3
- `x = 1.5`(1 SD)에서: 0.3 + 2.0 × 0.607 = 1.51
- `x = 3.0`(2 SD)에서: 0.3 + 2.0 × 0.135 = 0.57
- `x = 0` 근처 `y = 3.0` 라벨은 꼭대기에서 0.7 떨어짐 ✓
- 아래 가장자리가 `y = 3.6`인 상자는 꼭대기에서 1.3 떨어짐 ✓

### 6단계: PDF를 열어 눈으로 확인

디버그용 경계 상자가 도움이 된다. 의심 가는 노드를 잠시 빨간 테두리(`draw=red, very thin`)로 감싸 실제로 그려지는 범위를 본다. 커밋 전에 지운다.

---

## 덱 전체 재감사

TikZ를 **하나라도** 고친 뒤에는 덱의 **모든** TikZ 그림을 다시 감사한다. 같은 코드 구조를 재사용하므로 같은 오류가 여러 슬라이드에서 반복된다. `grep -n "bend"`로 모든 곡선을 찾는다. 하나 확인에 2분이면 된다.

---

## 흔한 충돌 양상

1. **넓은 상자 사이 라벨** → 간격 초과 → 위·아래로 옮김.
2. **시대 라벨이 있는 시간선** → 이웃 라벨 겹침 → 위·아래 엇갈림.
3. **화살표가 많은 흐름도** → 라벨이 쌓임 → 자명하지 않은 전이에만 라벨.
4. **슬라이드 가장자리 근처 노드** → 글자가 경계 밖으로 → `text width` 명시, 0.5 cm 여백.
5. **세로 가지를 가로지르는 되돌이 화살표** → 곡선이 다른 화살표를 지남 → 굽힘 방향 뒤집기.
6. **곡선 화살표 경로 안의 라벨** → 기준선 "아래"에 두었지만 곡선이 쓸고 가는 범위 안 → 1단계 깊이 공식에 0.5 cm 안전 여유.

---

## 작업 흐름과의 연결

- **`/extract-tikz`와 `/new-diagram`**: 둘 다 컴파일 전에 [`tikz-prevention.md`](tikz-prevention.md) 규칙(P3 맨 `scale=`, P4 방향 키워드 누락)으로 예방 사전 점검을 한다(`/extract-tikz` 1단계, `/new-diagram` 4단계). 둘 다 같은 스크립트 `python tools/check_tikz_prevention.py`를 부르므로 동작이 어긋날 수 없다.
- **`tikz-reviewer` 에이전트**: 여기의 측정 단계(1단계 Bézier, 2단계 간격, 3단계 키워드, 4단계 경계, 4b arc3, 4c 글자 쌍, 5단계 여백, 5b 그린 곡선, 6단계 시각 확인)를 돌린다. 충돌을 보고할 때 해당 단계와 공식을 인용한다.
- **점수 체계 없음**: 라벨 겹침을 잡는 자동 검출기는 없다. 검토자의 발견 사항이 강제 수단이며, 치명/주요/경미 목록으로 보고한다. `python tools/quality_check.py`와 `tools/slide_qa.py`는 파일 만듦새와 넘침을 본다.
