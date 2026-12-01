---
paths:
  - "Slides/**/*.tex"
  - "Figures/**/*.tex"
  - "Preambles/**/*.tex"
---

# TikZ 예방 규칙

검수: 대상 외(참고 저장소 이식)

**처음부터 충돌할 수 없는 TikZ를 쓴다.** `tikz-visual-quality.md`(일반 기준)와 `tikz-measurement.md`(수리 때 쓰는 공식)를 보완한다. `\begin{tikzpicture}` 블록을 쓰거나 고칠 때 읽는다.

> Scott Cunningham의 `tikz_rules.md`([MixtapeTools](https://github.com/scunning1975/MixtapeTools))를 바탕으로 했다. 출처 표시 후 사용.

LaTeX 컴파일러는 라벨-화살표 겹침, 도형 경계를 넘는 라벨, 화살표끼리의 교차를 **경고하지 않는다.** 이런 버그는 모두 작성 때나 검토 때 잡아야 한다. 이 규칙은 잡는 시점을 앞으로 당긴다.

---

## 규칙 P1: **상자** 노드는 크기를 명시한다 (필수)

글자를 담은 *상자* 노드(`draw`, `fill`이 있거나, TikZ 스타일 모음의 사용자 정의 노드 스타일(예: `dag-node`, `flow-node`, `decision-node`)이거나, `draw`/`fill`을 쓴 `rectangle`, `diamond`, `circle` 같은 모양)는 크기를 명시한다. 크기를 암묵적으로 두면 글자가 상자 경계를 넘어도 아무도 모른다.

```latex
% 나쁨 — 글자 길이에 따라 노드가 조용히 커진다
\node[draw, rounded corners] (X) {Pre-trends assumption};

% 좋음 — 상자를 명시, 글자가 줄바꿈되거나 작성자가 알아챈다
\node[draw, rounded corners, minimum width=3.2cm, minimum height=1.0cm,
      text width=3.0cm, align=center] (X) {Pre-trends assumption};
```

둘 중 하나를 쓴다.

- `minimum width` + `minimum height`: 글자와 무관하게 크기가 정해진 상자.
- `text width` + `align=center`(또는 `left`): 글자에 따라 높이가 늘어나는 상자.

여러 줄 내용(`\\`가 들어간 것)에는 `text width`가 반드시 필요하다.

### 범위: P1이 다루지 **않는** 것

일반 라벨, 축 눈금, 축 제목, 떠 있는 주석(`\node[above] {label}`, `\node[below, font=\footnotesize] at (\x, -0.1) {\x}` 등)은 일부러 P1 대상에서 뺀다. 이들에게 크기를 강제하면 축 눈금마다 문법 부담이 생기고 스니펫 모음의 쓰임과도 충돌한다.

상자 없는 라벨의 정확성은 P4(방향 키워드)와 `tikz-measurement.md`의 측정 규칙(간격 계산, 경계 여유)이 맡는다.

---

## 규칙 P2: 좌표 지도 주석 (노드 3개 이상이면 필수)

노드가 셋 이상인 그림은 `\begin{tikzpicture}` 앞에 이름 붙은 좌표 목록과 의도를 한 줄로 적은 주석 블록을 둔다. 읽는 사람의 범례이자, 작성자가 상대 위치로 흘러가지 않고 절대 좌표로 생각하게 만든다.

```latex
% Diagram: Confounded DAG — X caused by U, Y caused by X and U.
% Coordinates: (x, y)
%   U at (3, 2)   -- confounder, top center
%   X at (0, 0)   -- treatment, lower left
%   Y at (6, 0)   -- outcome, lower right
\begin{tikzpicture}
  \node (U) at (3, 2) {U};
  ...
\end{tikzpicture}
```

---

## 규칙 P3: `scale=X`만 단독으로 쓰지 않는다. 노드도 함께 배율을 맞춘다

실제 실패 양상은 **비대칭 배율**이다. `scale=0.8`은 좌표는 줄이지만 글자는 *줄이지 않는다.* 2 cm 간격이 1.6 cm가 되고, 전에는 맞던 1.2 cm 라벨이 이제 겹친다. 측정 규칙이 막으려는 바로 그 충돌이 조용히 생긴다.

**금지.** 노드 배율 없이 `\begin{tikzpicture}[scale=X]`. 위험한 형태다.

**허용: 대칭 형태.** 좌표와 노드를 함께 줄여 간격·라벨 기하가 유지된다.

```latex
% 전체 폭 그림 — tikz-visual-quality.md의 권장 기본
\begin{tikzpicture}[scale=1.1, every node/.style={scale=1.1}]

% 또는 transform shape로 노드 내용도 좌표와 함께 줄인다
\begin{tikzpicture}[scale=0.85, transform shape]
```

이 형태를 지키면 `tikz-visual-quality.md`의 `[scale=1.1]` 관례도 괜찮다. 노드 배율 없이 맨 `scale=`을 쓰면 `/extract-tikz`의 예방 사전 점검(1단계)이 파이프라인을 멈춘다.

---

## 규칙 P4: 모든 선 라벨에 방향 키워드

선에 붙은 라벨은 모두 위치 키워드(`above`, `below`, `left`, `right` 또는 그 조합)를 가진다. 맨 `node {label}`은 글자를 화살표 *위에* 얹는다. 확실히 충돌하고, 조용히 컴파일된다.

```latex
% 나쁨 — 라벨이 화살표 선 위에 놓인다
\draw[->] (A) -- (B) node[midway] {confounded};

% 좋음 — 방향을 명시
\draw[->] (A) -- (B) node[midway, above] {confounded};
```

| 화살표 방향 | 권장 키워드 |
|-------------------|-------------------|
| 가로 | `above` 또는 `below` |
| 세로 | `left` 또는 `right` |
| 대각선 | 여백이 더 많은 쪽 |
| 곡선(`bend left/right`) | 굽은 쪽 바깥에 `above` |

평행 화살표는 라벨을 엇갈리게 둔다. 하나는 `pos=0.3`, 다른 하나는 `pos=0.7`로 하거나 `above`/`below`를 번갈아 쓴다.

---

## 규칙 P5: 표준 스니펫을 쓴다

`templates/tikz-snippets/`에는 흔한 학술 그림(DAG, DiD 그림, event study, 시간선, 흐름도, 수요-공급, 회귀 산점도, 매개)의 검증된 출발점이 있다. 스니펫마다 P1 - P4를 담고 좌표 지도를 포함한다.

권장 작업 순서:

1. `/new-diagram <snippet-name>`: `/new-diagram` 스킬이 모음에서 뼈대를 만든다.
2. 또는 스니펫을 손으로 복사한다: `templates/tikz-snippets/dag-basic.tex` → `Figures/LectureN/my-dag.tex`.
3. 노드 라벨과 좌표를 사례에 맞게 고친다. **좌표 지도도 최신으로 유지한다.**
4. 그다음에야 `/extract-tikz`나 LaTeX 컴파일을 한다.

새 그림을 처음부터 써도 되지만 P1 - P4와 `tikz-measurement.md`의 측정 규칙을 모두 지켜야 한다.

---

## 규칙 P6: tikzpicture 하나에 생각 하나

`\begin{tikzpicture}` 하나는 생각 하나를 담는다. 순서를 보여야 하면(DAG 단계적 공개, 전후 비교) 조건문이나 overlay 층을 잔뜩 얹은 tikzpicture 하나 대신 프레임·하위 그림마다 tikzpicture를 따로 쓴다.

그래야 각 그림이 측정 규칙을 적용할 수 있을 만큼 작다.

---

## 강제 방법

- `/extract-tikz`(1단계, 컴파일 전)와 `/new-diagram`(4단계, 단독 컴파일 전)은 같은 점검기 `python tools/check_tikz_prevention.py`를 돌린다. 줄 단위 grep이 아니라 여러 줄을 이해하는 Python 파서라서 두 스킬의 동작이 어긋날 수 없다. P3(노드 배율 없는 맨 `scale=`)과 P4(방향 키워드 없는 선 라벨)에서 멈추고 문제 파일, 줄, 코드 조각을 보고한다. P1, P2, P5 - P6은 검사하지 않는다. 이것들은 검토자 몫이며, `tikz-reviewer`가 시각 검토(`/extract-tikz` 8단계, `/new-diagram` 6단계)에서 P1(상자 노드 크기)과 P2(좌표 지도)를 지적한다.
- `tikz-reviewer`는 치명·주요 문제를 보고할 때 이 규칙을 이름으로 인용한다.
- 점수 체계는 없다. 실제 운영에 들어간 TikZ 라벨 겹침(대개 P1/P3/P4 위반의 증상)은 검토자의 발견 사항으로 치명/주요/경미 목록에 오른다.
