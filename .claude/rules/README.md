---
paths:
  - ".claude/rules/**"
---

# 범위 규칙 (`.claude/rules/`)

머리의 `paths:` 패턴에 맞는 파일을 Claude가 읽거나 고칠 때만 맥락에 들어오는 규칙이다. 항상 적용할 규칙은 여기 두지 않고 `CLAUDE.md`에 둔다.

| 파일 | 범위 | 검수 |
|---|---|---|
| `analysis-code.md` (R1) | 분석 코드 `*.py` | 대상 외(공학 규칙) |
| `raw-data.md` (R2) | 원천 데이터·코퍼스 | 대상 외 |
| `leakage.md` (R3) | 분석 코드 | 미검수 |
| `text-corpus.md` (R4) | 코퍼스·전처리 코드 | 미검수 |
| `network.md` (R5) | 네트워크 코드 | 미검수 |
| `inference-checklist.md` (R6) | 단계(가설 실험) 코드 | 미검수 |
| `llm-annotation.md` (R7) | LLM 호출·프롬프트 | 미검수 |
| `notebooks.md` (R8) | `*.ipynb` | 대상 외 |
| `reports.md` (R9) | `reports/**` | 대상 외 |
| `decisions.md` (R10) | `docs/decisions/**` | 대상 외 |
| `figures.md` (R11) | 그림 코드·그림 폴더 | 미검수 |
| `explorations.md` (R12) | `explorations/**` | 대상 외(절차 규칙) |
| `single-source-of-truth.md` (P1) | `Slides/`, `Quarto/`, `Figures/` | 대상 외(참고 저장소 이식) |
| `beamer-quarto-sync.md` (P2) | `Slides/`, `Quarto/` | 대상 외(참고 저장소 이식) |
| `no-pause-beamer.md` (P3) | `Slides/**/*.tex` | 대상 외(참고 저장소 이식) |
| `content-invariants.md` (P4) | 발표·원고·분석 코드 | 대상 외(참고 저장소 이식) |
| `knowledge-base-template.md` (P5) | `Slides/`, `Quarto/`, 그림 코드 — 사용자가 채우는 양식 | 대상 외(참고 저장소 이식) |
| `tikz-prevention.md` (P6) | TikZ 코드 | 대상 외(참고 저장소 이식) |
| `tikz-measurement.md` (P7) | TikZ·그림 코드 | 대상 외(참고 저장소 이식) |
| `tikz-visual-quality.md` (P8) | TikZ 코드 | 대상 외(참고 저장소 이식) |
| `model-routing.md` (O1) | `.claude/agents/`, `.claude/skills/` — 참고 지침, 기존 모델 배정을 바꾸지 않음 | 대상 외(참고 저장소 이식) |
| `repo-hygiene.md` (O2) | `tools/`, `explorations/` | 대상 외(참고 저장소 이식) |

## 규칙

- **검수 표시**: 방법에 닿는 규칙은 머리에 `검수: 미검수 (Claude 초안)` 또는 `검수: 사용자 YYYY-MM-DD`를 둔다. **미검수 규칙은 점검 질문으로만 쓴다**: "이 점을 정했는지 확인이 필요하다"고 묻고, 규칙을 근거로 방법을 정해 진행하지 않는다. 사용자가 읽고 고친 뒤 날짜를 적으면 지침이 된다.
- **방법론 규칙은 점검 목록 형태**로 쓴다("X를 하라"가 아니라 "X를 정했는지 확인하고, 안 정해졌으면 묻는다").
- `paths:`는 현재 폴더 구조(`stages/`, `explorations/`)와 파일 이름 관례(`*corpus*`, `*network*` 등)를 전제한다. 프로젝트 구조가 다르면 `init-project` 때 고친다.
- 안 쓰는 방법 규칙(R4 - R7)은 `init-project`가 연구 유형을 물어 지운다.
