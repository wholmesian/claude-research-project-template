"""세션 hooks 공용 함수. Python 3.9+ 표준 라이브러리만 쓴다.

설계 참고: pedrohcgs/claude-code-my-workflow (MIT)의 pre-compact / post-compact-restore /
log-reminder / session-handoff hooks. 이 템플릿의 경로와 규칙에 맞춰 다시 썼다.

모든 hook은 fail-open이다. 어떤 오류가 나도 종료 코드 0으로 끝나 작업을 막지 않는다.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Optional

PLANS_DIR = Path("docs") / "plans"
LOGS_DIR = Path("docs") / "session_logs"
CHECKPOINTS_DIR = Path("docs") / "checkpoints"

# 계획 파일의 상태 필드. 예: "**Status:** APPROVED" (본문 속 단어가 아니라 필드만 읽는다)
STATUS_RE = re.compile(
    r"^\s*[*_]*\s*status\s*[*_]*\s*:\s*[*_]*\s*(draft|approved|completed|in[ -]?progress)",
    re.IGNORECASE | re.MULTILINE,
)
# 서술 세션 로그의 사용자 결정 줄. 예: "- 결정: 불용어 목록은 v2를 쓴다"
DECISION_RE = re.compile(r"^\s*(?:[-*]\s*)?(?:\*\*)?결정\s*:\s*(?:\*\*)?\s*(.+?)\s*$")


def read_input() -> dict:
    """hook 입력(JSON)을 UTF-8로 읽는다. Windows 기본 코드페이지로 읽지 않는다."""
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def project_root(hook_input: dict) -> Optional[Path]:
    d = os.environ.get("CLAUDE_PROJECT_DIR") or hook_input.get("cwd") or ""
    p = Path(d) if d else None
    return p if p and p.is_dir() else None


def state_dir(root: Path) -> Path:
    """프로젝트별 임시 상태 폴더 (홈 아래, git 밖)."""
    h = hashlib.md5(str(root.resolve()).encode("utf-8")).hexdigest()[:8]
    d = Path.home() / ".claude" / "sessions" / h
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_json(p: Path) -> dict:
    try:
        v = json.loads(p.read_text(encoding="utf-8"))
        return v if isinstance(v, dict) else {}
    except Exception:
        return {}


def save_json(p: Path, obj: dict) -> None:
    tmp = p.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, p)
    except OSError:
        pass


def read_text(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _md_files(d: Path) -> list:
    if not d.is_dir():
        return []
    files = [f for f in d.glob("*.md") if f.name.lower() != "readme.md"]
    return sorted(files, key=lambda f: f.stat().st_mtime, reverse=True)


def active_plan(root: Path) -> Optional[dict]:
    """최근 계획 3개 가운데 COMPLETED가 아닌 가장 최근 것."""
    for p in _md_files(root / PLANS_DIR)[:3]:
        text = read_text(p)
        m = STATUS_RE.search(text)
        v = m.group(1).lower() if m else "in-progress"
        if v.startswith("completed"):
            continue
        status = "APPROVED" if v.startswith("approved") else ("DRAFT" if v.startswith("draft") else "IN-PROGRESS")
        next_task = None
        for line in text.splitlines():
            if "- [ ]" in line:
                next_task = line.replace("- [ ]", "").strip()[:150]
                break
        return {"path": p.relative_to(root).as_posix(), "status": status, "next_task": next_task}
    return None


def narrative_logs(root: Path) -> list:
    """사람·Claude가 쓴 서술 로그 (자동 로그 *_auto.md 제외), 최근 것부터."""
    return [f for f in _md_files(root / LOGS_DIR) if not f.name.endswith("_auto.md")]


def recent_decisions(root: Path, limit: int = 3) -> list:
    """가장 최근 서술 로그의 끝부분에서 '결정:' 줄만 뽑는다."""
    logs = narrative_logs(root)
    if not logs:
        return []
    found = []
    for line in read_text(logs[0]).splitlines()[-80:]:
        m = DECISION_RE.match(line)
        if m and len(m.group(1)) > 3:
            found.append(m.group(1)[:150])
    return found[-limit:]


def git(root: Path, *args: str) -> Optional[str]:
    """git 출력을 UTF-8로 읽는다. git이 없거나 저장소가 아니면 None."""
    try:
        out = subprocess.run(["git", "-C", str(root), *args], capture_output=True, timeout=5)
    except Exception:
        return None
    if out.returncode != 0:
        return None
    return out.stdout.decode("utf-8", "replace")


def emit(obj: dict) -> None:
    sys.stdout.buffer.write(json.dumps(obj, ensure_ascii=False).encode("utf-8"))
    sys.stdout.flush()
