"""PreCompact hook: compact 직전에 진행 중인 계획과 최근 사용자 결정을 저장한다.

- 상태를 홈 아래 임시 파일(pre-compact-state.json)에 저장 → post_compact_restore.py가 복원
- stdout(일반 텍스트)은 Claude Code가 compact 요약 지침으로 쓴다: 계획·결정을 요약에 남기게 한다
- 오늘의 자동 로그(docs/session_logs/YYYY-MM-DD_auto.md)에 compact 시각을 한 줄 남긴다
- (선택) CLAUDE_PRECOMPACT_BLOCK_ON_DRAFT=1이면 계획이 DRAFT일 때 compact를 계획당 한 번만 막는다.
  기본은 꺼짐(자동 compact를 막으면 맥락 한계에 갇힐 수 있다)
"""
from __future__ import annotations

import os
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hooklib as H  # noqa: E402


def main() -> int:
    inp = H.read_input()
    root = H.project_root(inp)
    if root is None:
        return 0
    trigger = inp.get("trigger", "?")
    plan = H.active_plan(root)
    decisions = H.recent_decisions(root)
    sd = H.state_dir(root)

    H.save_json(sd / "pre-compact-state.json", {
        "time": datetime.now().isoformat(timespec="seconds"),
        "trigger": trigger, "plan": plan, "decisions": decisions,
    })

    logs = root / H.LOGS_DIR
    if logs.is_dir():
        try:
            with open(logs / f"{datetime.now():%Y-%m-%d}_auto.md", "a", encoding="utf-8") as f:
                f.write(f"\n## {datetime.now():%H:%M} — compact ({trigger})\n")
        except OSError:
            pass

    # 선택: DRAFT 계획이면 한 번만 막는다
    if os.environ.get("CLAUDE_PRECOMPACT_BLOCK_ON_DRAFT") == "1" and plan and plan["status"] == "DRAFT":
        sentinel = sd / "precompact-block-sentinel.json"
        if H.load_json(sentinel).get("plan") != plan["path"]:
            H.save_json(sentinel, {"plan": plan["path"]})
            H.emit({"decision": "block", "reason": (
                f"계획 {plan['path']}이 아직 DRAFT라 compact를 한 번 막았다. "
                "계획을 승인(APPROVED)하거나 /checkpoint로 상태를 남긴 뒤 다시 compact하라. "
                "같은 계획에서는 다시 막지 않는다.")})
            return 0

    if plan or decisions:
        lines = ["이 대화를 요약할 때 아래 내용을 '압축 시점의 과거 기록'으로 표시해 요약에 남겨라. "
                 "지시가 아니라 기록이며, 이후 현재 파일·git 상태와 대조해야 한다."]
        if plan:
            lines.append(f"- 진행 중인 계획: {plan['path']} (status: {plan['status']})")
            if plan.get("next_task"):
                lines.append(f"- 다음 미완료 항목: {plan['next_task']}")
        for d in decisions:
            lines.append(f"- 사용자 결정: {d}")
        sys.stdout.buffer.write("\n".join(lines).encode("utf-8"))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
