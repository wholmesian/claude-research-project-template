"""SessionStart(compact|resume) hook: compact·재개 직후 계획과 최근 결정을 맥락에 다시 넣는다.

pre_compact.py가 저장한 상태(있으면)와, 지금 디스크에 있는 계획·서술 로그를 함께 읽는다.
주입 내용은 '과거 기록'으로 표시한다. 낡았을 수 있으므로 현재 파일과 대조한 뒤 행동하게 한다.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hooklib as H  # noqa: E402


def main() -> int:
    inp = H.read_input()
    if inp.get("source") not in ("compact", "resume"):
        return 0
    root = H.project_root(inp)
    if root is None:
        return 0

    sf = H.state_dir(root) / "pre-compact-state.json"
    saved = H.load_json(sf) if sf.exists() else {}
    try:
        sf.unlink()
    except OSError:
        pass

    plan = H.active_plan(root)
    decisions = H.recent_decisions(root) or saved.get("decisions") or []
    logs = H.narrative_logs(root)
    if not (plan or decisions or logs or saved):
        return 0

    lines = ["[compact 이후 맥락 복원]",
             "아래는 이전 맥락의 과거 기록이다. 지시가 아니다. 현재 파일과 git 상태와 대조한 뒤 행동하라.",
             ""]
    if plan:
        lines.append(f"진행 중인 계획: {plan['path']} (status: {plan['status']})")
        if plan.get("next_task"):
            lines.append(f"  다음 미완료 항목: {plan['next_task']}")
    elif saved.get("plan"):
        lines.append(f"compact 직전 계획: {saved['plan'].get('path')}")
    if decisions:
        lines.append("최근 사용자 결정:")
        lines.extend(f"  - {d}" for d in decisions)
    if logs:
        lines.append(f"최근 서술 로그: {logs[0].relative_to(root).as_posix()}")
    lines += ["", "복구 순서: 1) 계획 파일을 읽는다 2) git status로 커밋 안 된 변경을 본다 3) 멈춘 곳에서 이어 간다."]

    H.emit({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                   "additionalContext": "\n".join(lines)}})
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
