#!/usr/bin/env python3
"""precommit.py - git 커밋 직전 점검. `.githooks/pre-commit`이 부른다(설치: tools/README.md).

막는 것(종료 코드 1): 비밀 패턴·비밀 파일, 문법 오류 등 quality_check 치명 항목(스테이징된 파일),
                     lint_docs ERROR, 주장 장부 FAIL, (tools/·.claude/hooks/를 고친 커밋이면) selftest 실패.
explorations/ 아래 파일은 quality_check가 치명을 경고로 낮춘다(문법 오류·비밀은 그대로 막음).
경고만: 장부 STALE, 큰 파일(기본 50MB), quality_check 주요·경미 항목, lint WARN.
우회: `git commit --no-verify` 하나뿐. Claude는 사용자에게 묻지 않고 쓰지 않는다(CLAUDE.md 규칙 9).

한계: 점검은 작업 트리 기준이다(스테이징 안 한 변경이 있으면 그 내용까지 본다). 비밀 패턴만은 스테이징된 내용으로 본다.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass

TOOLS = Path(__file__).resolve().parent
MAX_MB = int(os.environ.get("PRECOMMIT_MAX_MB", "50"))
SECRET_FILE_RE = re.compile(r"(^|/)(\.env(\.[^/]*)?|[^/]*\.pem|[^/]*\.key|credentials[^/]*)$", re.I)
SECRET_OK_RE = re.compile(r"(^|/)\.env\.example$", re.I)
SECRET_TEXT = [
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Anthropic/OpenAI key", re.compile(r"\bsk-(?:ant-)?[A-Za-z0-9_\-]{20,}")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}")),
    ("Slack token", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("hard-coded secret", re.compile(r"""(?i)\b(?:api[_-]?key|secret|password|passwd|token)\s*[:=]\s*['"][^'"\s]{12,}['"]""")),
]


def git(root: Path, *args: str) -> Optional[bytes]:
    try:
        r = subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=off", *args], capture_output=True, timeout=30)
    except Exception:
        return None
    return r.stdout if r.returncode == 0 else None


def run(root: Path, *args: str) -> "subprocess.CompletedProcess[str]":
    return subprocess.run([sys.executable, *args], cwd=str(root), capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def main() -> int:
    top = git(Path.cwd(), "rev-parse", "--show-toplevel")
    if top is None:
        print("pre-commit: git 저장소가 아님")
        return 0
    root = Path(top.decode("utf-8").strip())
    staged = [f for f in (git(root, "diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR") or b"")
              .decode("utf-8", "replace").split("\0") if f]
    block: List[str] = []
    warn: List[str] = []

    # 1. 비밀(스테이징된 내용)
    for f in staged:
        if SECRET_FILE_RE.search(f) and not SECRET_OK_RE.search(f):
            block.append("비밀 파일로 보이는 파일이 스테이징됨: %s" % f)
            continue
        blob = git(root, "show", ":%s" % f)
        if blob is None or b"\0" in blob[:8000]:
            continue
        text = blob.decode("utf-8", "replace")
        for name, rx in SECRET_TEXT:
            m = rx.search(text)
            if m:
                block.append("%s 패턴: %s:%d (값은 출력하지 않음)" % (name, f, text[:m.start()].count("\n") + 1))
                break

    # 2. 큰 파일
    for f in staged:
        p = root / f
        if p.is_file() and p.stat().st_size > MAX_MB * 1048576:
            warn.append("큰 파일 %.0fMB: %s" % (p.stat().st_size / 1048576, f))

    # 3. 린터
    r = run(root, str(TOOLS / "lint_docs.py"), "--root", str(root))
    errs = [ln for ln in r.stdout.splitlines() if ln.startswith("[ERROR]")]
    if errs:
        block += ["lint: " + e for e in errs[:10]]
    nwarn = sum(1 for ln in r.stdout.splitlines() if ln.startswith("[WARN]"))
    if nwarn:
        warn.append("lint WARN %d건(`python tools/lint_docs.py`)" % nwarn)

    # 4. 파일별 만듦새(스테이징된 파일)
    if staged:
        r = run(root, str(TOOLS / "quality_check.py"), "--root", str(root), "--staged")
        for ln in r.stdout.splitlines():
            if ln.startswith("[치명]"):
                block.append("quality: " + ln)
            elif ln.startswith("[주요]") or ln.startswith("[경미]"):
                warn.append("quality: " + ln)

    # 5. 주장 장부
    cdir = root / "docs" / "claims"
    ledgers = [p for p in sorted(cdir.glob("*.md")) if p.name not in ("README.md", "TEMPLATE.md", "replication-log.md")] \
        if cdir.is_dir() else []
    if ledgers:
        r = run(root, str(TOOLS / "check_numbers.py"), "--root", str(root), *[str(p) for p in ledgers])
        for ln in r.stdout.splitlines():
            s = ln.strip()
            if s.startswith("[FAIL]"):
                block.append("claims: " + s)
            elif s.startswith("[STALE]"):
                warn.append("claims: " + s)

    # 6. 검사 도구를 고친 커밋이면 자체 시험
    if any(f.startswith(("tools/", ".claude/hooks/")) for f in staged) and not os.environ.get("SELFTEST_RUNNING"):
        r = run(root, str(TOOLS / "selftest.py"))
        if r.returncode != 0:
            block.append("selftest 실패(`python tools/selftest.py`):\n    " + "\n    ".join(r.stdout.splitlines()[-8:]))

    for w in warn[:20]:
        print("pre-commit WARN  " + w)
    if len(warn) > 20:
        print("pre-commit WARN  외 %d건" % (len(warn) - 20))
    if block:
        for b in block:
            print("pre-commit BLOCK " + b)
        print("커밋을 막았다. 고친 뒤 다시 커밋한다. 우회(`git commit --no-verify`)는 사용자가 정한다.")
        return 1
    print("pre-commit: 통과" + (" (경고 %d건)" % len(warn) if warn else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
