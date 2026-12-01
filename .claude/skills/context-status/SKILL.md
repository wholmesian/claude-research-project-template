---
name: context-status
description: 현재 세션의 맥락 사용량과 상태를 보여 준다. 맥락을 얼마나 썼는지, 자동 compact가 가까운지, 진행 중인 계획과 최근 세션 로그·checkpoint가 무엇인지, compact 뒤에 무엇이 보존되는지 확인할 때 쓴다. 읽기 전용.
---

# /context-status — 세션 상태 확인

맥락 사용량, 진행 중인 계획, 보존 상태를 보여 준다. 아무것도 고치지 않는다.

## 보여 주는 것

1. **맥락 사용량**: Claude Code가 보고하는 맥락 창 사용 비율
2. **진행 중인 계획**: `docs/plans/`의 최근 계획 파일과 상태
3. **세션 로그·인수인계**: 최근 서술 로그와 checkpoint
4. **보존 상태**: compact 뒤에 무엇이 남는가

## 절차

### 1. 맥락 사용량

Claude Code가 직접 보고한다. 상태줄의 맥락 비율(`context_window.used_percentage`)이나 내장 `/context` 명령의 상세 내역에서 읽는다. 이 스킬은 추정하지 않는다.

### 2. 진행 중인 계획

```bash
ls -t docs/plans/*.md | head -3
```

각 파일의 `**Status:**` 줄(DRAFT / APPROVED / COMPLETED)과 체크되지 않은 첫 할 일을 읽는다.

### 3. 세션 로그와 checkpoint

```bash
ls -t docs/session_logs/*.md | head -2
ls -t docs/checkpoints/*.md | head -1
```

### 4. 보존 장치

`.claude/settings.json`의 `hooks`에서 PreCompact(compact 전 저장)와 SessionStart(compact 뒤 복원) 항목이 있는지 본다.

### 5. 보고

```
세션 상태
─────────────────────────────────
맥락 사용량:  XX% (상태줄 또는 /context)
자동 compact: [가까움 | 아직]

진행 중인 계획
파일:  docs/plans/YYYY-MM-DD_설명.md
상태:  [DRAFT | APPROVED | COMPLETED]
할 일: [체크되지 않은 현재 항목 또는 "없음"]

세션 로그·인수인계
서술 로그:  docs/session_logs/YYYY-MM-DD_설명.md
checkpoint: docs/checkpoints/...(있으면)

보존 점검
  - compact 전 저장 hook: [설정됨 | 없음]
  - compact 뒤 복원 hook: [설정됨 | 없음]
  - 현재 단계는 docs/STATUS.md에 있다
```

## 참고

- 맥락 비율은 Claude Code의 `context_window.used_percentage`에서 오고, 세션 초반에는 비어 있을 수 있다. 정확한 사용량은 내장 `/context`.
- compact는 Claude Code가 자동으로 일으킨다. 중간에 멈춰야 하면 `/checkpoint`를 제안한다(사용자 실행).
- 중요한 상태는 디스크에 있다: 계획, 서술 로그, STATUS.md, MEMORY.md.
