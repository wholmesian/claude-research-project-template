"""상태줄: 권한 모드, 모델·effort, 브랜치와 미커밋 파일 수, 진행 중인 계획 상태, 맥락 사용률.

Claude Code가 매 턴 세션 정보를 JSON으로 stdin에 넘긴다. 어떤 항목이 실패해도 줄 전체가 비지 않게 항목마다 따로 처리한다.
예: [AUTO]  Opus·high  @ main ±3  plan:DRAFT  ctx 41%
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hooklib import active_plan, git, read_input  # noqa: E402

MODE = {
    "bypassPermissions": "[BYPASS]",
    "auto": "[AUTO]",
    "acceptEdits": "[AUTO-EDIT]",
    "plan": "[PLAN]",
    "default": "[PROMPT]",
    "manual": "[PROMPT]",
}


def main() -> str:
    d = read_input()
    parts = []

    mode = d.get("permission_mode") or ""
    if mode:
        parts.append(MODE.get(mode, f"[{mode}]"))

    model = (d.get("model") or {}).get("display_name") or "?"
    effort = (d.get("effort") or {}).get("level") or ""
    parts.append(f"{model}·{effort}" if effort else model)

    cwd = (d.get("workspace") or {}).get("current_dir") or d.get("cwd") or os.getcwd()
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or cwd)

    try:
        branch = (git(root, "branch", "--show-current") or "").strip()
        if branch:
            status = git(root, "status", "--porcelain") or ""
            n = sum(1 for line in status.splitlines() if line.strip())
            parts.append(f"@ {branch}" + (f" ±{n}" if n else ""))
    except Exception:
        pass

    try:
        plan = active_plan(root)
        if plan:
            parts.append(f"plan:{plan['status']}")
    except Exception:
        pass

    pct = (d.get("context_window") or {}).get("used_percentage")
    if pct is not None:
        try:
            parts.append(f"ctx {int(float(pct))}%")
        except (TypeError, ValueError):
            pass

    return "  ".join(parts)


if __name__ == "__main__":
    try:
        line = main()
    except Exception:
        line = "?"
    sys.stdout.buffer.write(line.encode("utf-8"))
    sys.stdout.flush()
