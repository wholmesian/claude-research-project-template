"""Stop hook: 응답이 끝날 때 작업 트리가 바뀌었으면 오늘의 자동 세션 로그에 덧붙인다.

- 기록 위치: docs/session_logs/YYYY-MM-DD_auto.md (git 제외, .gitignore 참고)
- 기록 내용: 시각, 바뀐 파일(git status, 최대 30개), 진행 중인 계획과 상태
- 같은 변경 묶음은 두 번 쓰지 않는다(해시 비교). git 저장소가 아니면 아무것도 하지 않는다.
- 컴파일 게이트: 원본(.tex/.qmd)이 산출물(.pdf/.html)보다 새로우면 로그에 표시한다.
  CLAUDE_COMPILE_GATE=block이면 응답 종료를 막고 컴파일을 요청한다. 기본은 표시만.
  대상 경로(COMPILE_RULES): paper/·Slides/의 .tex → .pdf, Quarto/의 .qmd → .html (J 결정).
"""
from __future__ import annotations

import hashlib
import os
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hooklib as H  # noqa: E402

# (폴더, 원본 확장자, 산출물 확장자)
COMPILE_RULES = [
    ("paper", ".tex", ".pdf"),    # 논문 원고(LaTeX)
    ("Slides", ".tex", ".pdf"),   # Beamer 발표(원본)
    ("Quarto", ".qmd", ".html"),  # Quarto RevealJS(Beamer 파생)
]


def porcelain_entries(status: str) -> list:
    """git status --porcelain -z 를 한 줄씩. 이름 바꾸기는 'R  새 <- 옛'으로 합친다."""
    fields, out, i = status.split("\0"), [], 0
    while i < len(fields):
        f = fields[i]
        i += 1
        if not f.strip():
            continue
        if f[:1] in "RC" or f[1:2] in "RC":
            if i < len(fields):
                f = f"{f} <- {fields[i]}"
                i += 1
        out.append(f)
    return out


def uncompiled(root: Path) -> list:
    flagged = []
    for folder, src_ext, out_ext in COMPILE_RULES:
        d = root / folder
        if not d.is_dir():
            continue
        for src in d.rglob(f"*{src_ext}"):
            out = src.with_suffix(out_ext)
            try:
                if not out.exists() or src.stat().st_mtime > out.stat().st_mtime:
                    flagged.append(f"{src.relative_to(root).as_posix()} → 최신 {out_ext} 없음")
            except OSError:
                continue
    return flagged


def main() -> int:
    inp = H.read_input()
    if inp.get("stop_hook_active"):
        return 0  # Stop hook 반복 방지
    root = H.project_root(inp)
    if root is None:
        return 0
    status = H.git(root, "-c", "core.quotepath=off", "status", "--porcelain", "-z")
    if status is None or not status.strip("\0 \n"):
        return 0  # git 저장소가 아니거나 바뀐 것이 없다

    state_path = H.state_dir(root) / "session-log-state.json"
    h = hashlib.md5(status.encode("utf-8")).hexdigest()
    if H.load_json(state_path).get("last_hash") == h:
        return 0

    logs = root / H.LOGS_DIR
    logs.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    log_file = logs / f"{now:%Y-%m-%d}_auto.md"
    changed = porcelain_entries(status)[:30]
    plan = H.active_plan(root)
    flagged = uncompiled(root)

    lines = []
    if not log_file.exists():
        lines.append(f"# 자동 세션 로그 — {now:%Y-%m-%d}\n")
        lines.append("_Stop hook이 변경이 있을 때마다 덧붙인다. git에 올리지 않는다. 결정·교정은 서술 로그에 쓴다._\n")
    lines.append(f"\n## {now:%H:%M} — 파일 {len(changed)}개 변경")
    if plan:
        lines.append(f"\n**계획:** {plan['path']} ({plan['status']})")
    lines.append("\n**변경:**")
    lines.extend(f"- `{c.strip()}`" for c in changed)
    if flagged:
        lines.append("\n**컴파일 안 된 산출물:**")
        lines.extend(f"- {x}" for x in flagged)
    try:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except OSError:
        return 0
    H.save_json(state_path, {"last_hash": h})

    if flagged and os.environ.get("CLAUDE_COMPILE_GATE") == "block":
        H.emit({"decision": "block", "reason": (
            "컴파일 안 된 산출물이 있다: " + "; ".join(flagged) +
            ". 컴파일하거나, 게이트를 끄려면 CLAUDE_COMPILE_GATE를 지운다.")})
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
