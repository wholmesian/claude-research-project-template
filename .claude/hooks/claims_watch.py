"""PostToolUse(Write|Edit|Bash): 주장 장부(docs/claims/)가 가리키는 파일이 바뀌면 한 줄로 알린다.

- 수직: 장부의 출처 파일·스크립트가 확인 날짜 뒤에 바뀌었으면 STALE. Bash로 스크립트를 돌려 출력이
  다시 만들어진 경우도 잡는다(수정 시각만 본다). 같은 파일의 같은 수정 시각은 한 번만 알린다.
- 수평: 원고·슬라이드(표시 파일)를 Write/Edit로 고친 직후, 그 파일의 표지 숫자를 장부와 비교해 다르면 알린다.
- 상태는 바꾸지 않는다. 장부가 없으면 아무것도 하지 않는다. 오류는 조용히 넘어간다(fail-open).
끄기: 환경변수 CLAUDE_CLAIMS_WATCH=off
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hooklib import emit, load_json, project_root, read_input, save_json, state_dir  # noqa: E402


def _norm(root: Path, p: str) -> str:
    try:
        q = Path(p)
        q = q if q.is_absolute() else root / q
        return q.resolve().relative_to(root.resolve()).as_posix()
    except Exception:
        return p.replace("\\", "/")


def main() -> None:
    if os.environ.get("CLAUDE_CLAIMS_WATCH", "").lower() == "off":
        return
    data = read_input()
    root = project_root(data)
    if root is None:
        return
    cdir = root / "docs" / "claims"
    if not cdir.is_dir():
        return
    for tools in (root / "tools", Path(__file__).resolve().parents[2] / "tools"):
        if (tools / "check_numbers.py").is_file():
            sys.path.insert(0, str(tools))
            break
    import check_numbers as cn  # type: ignore

    ledgers = [p for p in sorted(cdir.glob("*.md")) if p.name not in cn.LEDGER_SKIP and cn.is_ledger(cn.read_lines(p))]
    if not ledgers:
        return
    tool = data.get("tool_name", "")
    edited = ""
    if tool in ("Write", "Edit", "MultiEdit"):
        edited = _norm(root, str((data.get("tool_input") or {}).get("file_path", "")))

    sid = str(data.get("session_id") or "nosession")
    state_path = state_dir(root) / "claims-watch.json"
    state = load_json(state_path)
    seen = state.get(sid, {})
    loader = cn.Loader(root)
    stale_msgs, drift_msgs = [], []

    for led in ledgers:
        lrel = led.relative_to(root).as_posix()
        r = cn.check_ledger(led, root, loader, stale_only=True)
        for c in r["claims"]:
            if c["status"] != cn.STALE:
                continue
            key = "%s#%s" % (lrel, c["id"])
            note = c["note"]
            if seen.get(key) != note:
                seen[key] = note
                stale_msgs.append("%s %s(%s)" % (lrel, c["id"], note))
        if edited and not edited.startswith("docs/claims/"):
            full = cn.check_ledger(led, root, loader)
            for d in full["displays"]:
                if d["file"] == edited and d["status"] == cn.FAIL:
                    drift_msgs.append("%s %s: %s" % (edited, d["id"], d["note"]))
            for u in full["unknown_marks"]:
                if u["file"] == edited:
                    drift_msgs.append("%s: 장부에 없는 표지 %s" % (edited, u["id"]))

    state[sid] = seen
    save_json(state_path, state)
    if not stale_msgs and not drift_msgs:
        return
    parts = []
    if stale_msgs:
        parts.append("주장 장부 STALE %d건: %s" % (len(stale_msgs), "; ".join(stale_msgs[:5])))
    if drift_msgs:
        parts.append("표시 불일치 %d건: %s" % (len(drift_msgs), "; ".join(drift_msgs[:5])))
    ctx = (" / ".join(parts) + ". 작업은 계속하되, 이번 턴 마지막 보고에 이 건수와 "
           "`python tools/check_numbers.py` 재실행 필요를 적는다. 장부 상태는 고치지 않는다(감사 때 사용자와).")
    emit({"systemMessage": " / ".join(parts)[:300],
          "hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": ctx}})


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
