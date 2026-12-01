#!/usr/bin/env python3
"""selftest.py - 검사 도구를 검사한다(가벼운 vaccinate).

오류를 일부러 심은 예제(tools/fixtures/*/seeded)는 **잡아야** 하고, 깨끗한 예제(*/clean)는 **통과**해야 한다.
검사 도구(tools/, .claude/hooks/)를 고친 뒤에 돌린다. pre-commit이 그런 커밋에서 자동으로 돌린다.

    python tools/selftest.py [-v]

점검: check_numbers(장부·보고서), quality_check, lint_docs(임시 저장소), hooks(발동·fail-open),
      precommit(임시 git 저장소), 이식성(공백·한글 경로, CRLF, BOM).
LLM 기반 검사(/verify-claims)는 여기서 시험하지 않는다. 스킬 문서의 "검사기 점검" 절차를 따른다.
종료코드: 0 전부 통과, 1 하나라도 실패.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable, List, Tuple

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
FIX = TOOLS / "fixtures"
HOOKS = ROOT / ".claude" / "hooks"
VERBOSE = "-v" in sys.argv
results: List[Tuple[str, bool, str]] = []


def py(*args: str, cwd: Path = ROOT, stdin: str = "", env: dict = None) -> "subprocess.CompletedProcess[str]":
    e = dict(os.environ)
    e.update(env or {})
    return subprocess.run([sys.executable, *args], cwd=str(cwd), input=stdin, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=e, timeout=120)


def check(name: str, fn: Callable[[], Tuple[bool, str]]) -> None:
    try:
        ok, detail = fn()
    except Exception as e:  # 시험 자체의 오류도 실패로 센다
        ok, detail = False, "%s: %s" % (type(e).__name__, e)
    results.append((name, ok, detail))


# ---------------------------------------------------------------- check_numbers

def cn_json(root: Path, *extra: str) -> Tuple[int, list]:
    r = py(str(TOOLS / "check_numbers.py"), "--root", str(root), "--json", *extra)
    return r.returncode, json.loads(r.stdout or "[]")


def t_cn_clean() -> Tuple[bool, str]:
    rc, res = cn_json(FIX / "check_numbers" / "clean")
    c = res[0]["counts"]
    return rc == 0 and c["FAIL"] == 0 and c["PASS"] == 7, "rc=%d %s" % (rc, c)


def t_cn_seeded() -> Tuple[bool, str]:
    rc, res = cn_json(FIX / "check_numbers" / "seeded")
    led = res[0]
    st = {c["id"]: c["status"] for c in led["claims"]}
    disp = {(d["id"], d["file"]): d["status"] for d in led["displays"]}
    want = {"C1": "STALE", "C2": "FAIL", "C3": "PASS", "C4": "EXPLAINED", "C5": "FAIL"}
    ok = rc == 1 and st == want and disp[("C1", "slides.tex")] == "FAIL" and disp[("C3", "paper.md")] == "FAIL" \
        and any(u["id"] == "C9" for u in led["unknown_marks"])
    return ok, "rc=%d claims=%s displays=%s" % (rc, st, disp)


def t_cn_stale_only() -> Tuple[bool, str]:
    r = py(str(TOOLS / "check_numbers.py"), "--root", str(FIX / "check_numbers" / "seeded"), "--stale-only")
    r2 = py(str(TOOLS / "check_numbers.py"), "--root", str(FIX / "check_numbers" / "clean"), "--stale-only")
    return r.returncode == 1 and r2.returncode == 0, "seeded rc=%d clean rc=%d" % (r.returncode, r2.returncode)


def t_cn_report() -> Tuple[bool, str]:
    rc, res = cn_json(FIX / "check_numbers" / "report")
    by = {Path(r["report"]).name: r for r in res}
    clean, seeded = by["2099-01-01_clean.md"], by["2099-01-02_seeded.md"]
    ok = (clean["counts"]["불일치"] == 0 and clean["counts"]["일치"] == 2 and seeded["counts"]["불일치"] == 1
          and seeded["counts"]["원천 오류"] == 1 and len(seeded["uncovered"]) == 1 and rc == 1)
    return ok, "clean=%s seeded=%s" % (clean["counts"], seeded["counts"])


# ---------------------------------------------------------------- quality_check

def t_qc() -> Tuple[bool, str]:
    def run(case: str) -> Tuple[int, set]:
        r = py(str(TOOLS / "quality_check.py"), "--root", str(FIX / "quality_check" / case), "--json")
        return r.returncode, {(i["code"], Path(i["path"]).name) for i in json.loads(r.stdout or "[]")}
    rc0, clean = run("clean")
    rc1, seeded = run("seeded")
    want = {("SYNTAX", "bad.py"), ("ABS-PATH", "run.py"), ("NO-SEED", "run.py"), ("NO-SAVE", "run.py"),
            ("HARDCODED", "run.py"), ("CITE", "paper.md"), ("CITE", "paper.tex"), ("MARK", "paper.md"),
            ("MARK", "paper.tex"), ("NB-ORDER", "explore.ipynb"), ("NB-ERROR", "explore.ipynb"),
            ("BIB-DUP", "refs.bib"), ("BIB-FIELD", "refs.bib"), ("BIB-UNUSED", "refs.bib")}
    missing = want - seeded
    return rc0 == 0 and not clean and rc1 == 1 and not missing, "clean=%s missing=%s" % (clean, missing)


def t_qc_explore(base: Path) -> Tuple[bool, str]:
    t = base / "qc explore 한글"
    (t / "explorations" / "2099-01-01_x").mkdir(parents=True)
    (t / "refs.bib").write_text("@article{known, title={x}}" + chr(10), encoding="utf-8")
    (t / "explorations" / "2099-01-01_x" / "note.md").write_text("see [@missingkey]" + chr(10), encoding="utf-8")
    (t / "explorations" / "2099-01-01_x" / "bad.py").write_text("def f(:" + chr(10), encoding="utf-8")
    r = py(str(TOOLS / "quality_check.py"), "--root", str(t), "--json",
           "explorations/2099-01-01_x/note.md", "explorations/2099-01-01_x/bad.py")
    got = {(i["code"], i["sev"]) for i in json.loads(r.stdout or "[]")}
    ok = ("CITE", "주요") in got and ("SYNTAX", "치명") in got and ("CITE", "치명") not in got and r.returncode == 1
    return ok, "got=%s rc=%d" % (got, r.returncode)


def t_prereg(base: Path) -> Tuple[bool, str]:
    """사전등록 고정 값 대조(일치·불일치·키 없음·YAML)와 시도 기록부 덧붙이기만 점검."""
    t = base / "prereg 한글"
    (t / "docs" / "decisions").mkdir(parents=True)
    (t / "config").mkdir()
    (t / "stages").mkdir()
    nl = chr(10)
    (t / "config" / "a.json").write_text('{"seed": 7, "alpha": 0.05, "win": [1, 2]}', encoding="utf-8")
    (t / "config" / "b.yaml").write_text("seed: 7" + nl, encoding="utf-8")
    adr = nl.join([
        "# 0001. x", "", "- 상태: **확정**", "", "## 고정 값", "",
        "| config 키 | 등록 값 | 메모 |", "|---|---|---|",
        "| `config/a.json#seed` | 7 | 일치 |",
        "| `config/a.json#alpha` | 5e-2 | 숫자 표기 달라도 일치 |",
        "| `config/a.json#win` | [1, 2] | 목록 일치 |",
        "| `config/a.json#seed` | 8 | 불일치 |",
        "| `config/a.json#nokey` | 1 | 키 없음 |",
        "| `config/b.yaml#seed` | 7 | YAML |", ""])
    (t / "docs" / "decisions" / "0001-x.md").write_text(adr, encoding="utf-8")
    (t / "docs" / "decisions" / "0002-y.md").write_text(
        adr.replace("0001", "0002").replace("**확정**", "**제안**"), encoding="utf-8")
    (t / "docs" / "decisions" / "README.md").write_text(
        "| 번호 | 결정 | 상태 | 날짜 |" + nl + "|---|---|---|---|" + nl
        + "| [0001](0001-x.md) | x | 확정 | 2099-01-01 |" + nl
        + "| [0002](0002-y.md) | y | 제안 | 2099-01-01 |" + nl, encoding="utf-8")
    head = "날짜,커밋,스크립트_줄,결과변수,명세,표본,상태,이유,추정치" + nl
    reg = t / "stages" / "trial_registry.csv"
    reg.write_text(head + "2099-01-01,abc,s.py:1,y,m1,all,kept,main,0.1" + nl, encoding="utf-8")
    g = ["git", "-C", str(t), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    subprocess.run(["git", "init", "-q", str(t)], capture_output=True)
    subprocess.run(g + ["add", "stages/trial_registry.csv"], capture_output=True)
    subprocess.run(g + ["commit", "-q", "-m", "t"], capture_output=True)
    reg.write_text(head + "2099-01-01,abc,s.py:1,y,m1,all,kept,EDITED,0.1" + nl
                   + "2099-01-02,abc,s.py:2,y,m2,all,maybe,x,0.2" + nl, encoding="utf-8")
    r = py(str(TOOLS / "lint_docs.py"), "--root", str(t), "--json")
    fs = [f for f in json.loads(r.stdout or "[]") if f["code"] in ("PREREG-CONFIG", "REGISTRY")]
    lines = {(f["code"], f["severity"], f.get("line")) for f in fs}
    try:
        import yaml  # type: ignore  # noqa: F401
        yaml_ok = True
    except ImportError:
        yaml_ok = False
    errs = sorted(f["line"] for f in fs if f["code"] == "PREREG-CONFIG" and f["severity"] == "ERROR")
    yaml_warn = any(f["code"] == "PREREG-CONFIG" and f["severity"] == "WARN" and f.get("line") == 14 for f in fs)
    want_err = [12, 13]  # 불일치(8), 키 없음
    ok = (errs == want_err
          and (yaml_ok or yaml_warn)                       # YAML: PyYAML 없으면 경고(통과로 치지 않음)
          and not any("0002" in f["path"] for f in fs)     # 제안 상태는 대조하지 않음
          and ("REGISTRY", "ERROR", 2) in lines            # 커밋된 줄 수정
          and ("REGISTRY", "WARN", 3) in lines)            # 상태 값 오류
    return ok, "errs=%s yaml_ok=%s found=%s" % (errs, yaml_ok, sorted(lines, key=str))


# ---------------------------------------------------------------- lint_docs (임시 저장소)

def seeded_repo(base: Path) -> Path:
    t = base / "lint repo 한글"
    (t / ".claude" / "rules").mkdir(parents=True)
    (t / ".claude" / "skills" / "foo").mkdir(parents=True)
    (t / "docs" / "specs").mkdir(parents=True)
    (t / "CLAUDE.md").write_text("# x\n- **`bar`** — x\n", encoding="utf-8")
    (t / ".claude" / "skills" / "foo" / "SKILL.md").write_text("---\n", encoding="utf-8")
    (t / ".claude" / "skills" / "bar_x").mkdir(parents=True)
    (t / ".claude" / "skills" / "bar_x" / "SKILL.md").write_text("---" + chr(10) + "name: other" + chr(10) + "description: d" + chr(10) + "---" + chr(10), encoding="utf-8")
    (t / ".claude" / "agents").mkdir(parents=True)
    (t / ".claude" / "agents" / "rev.md").write_text("---" + chr(10) + "name: wrong" + chr(10) + "---" + chr(10), encoding="utf-8")
    (t / ".claude" / "rules" / "bad.md").write_text("# r\n", encoding="utf-8")
    (t / ".claude" / "rules" / "README.md").write_text("---\npaths:\n  - x\n---\n| a |\n|---|\n| `gone.md` |\n", encoding="utf-8")
    (t / ".claude" / "settings.json").write_text(
        '{"hooks":{"Stop":[{"hooks":[{"command":"python \\"$CLAUDE_PROJECT_DIR/.claude/hooks/nope.py\\""}]}]}}', encoding="utf-8")
    (t / "docs" / "specs" / "2099-01-01_x.md").write_text(
        "**Status:** APPROVED\r\n\r\n| a | b |\r\n|---|---|\r\n| x | BLOCKED |\r\n", encoding="utf-8")
    (t / "docs" / "a.md").write_text("\ufeffsee [x](missing.md) and 1~3\n", encoding="utf-8")
    (t / ".gitignore").write_text(".env\n", encoding="utf-8")
    (t / "notes.tmp").write_text("x", encoding="utf-8")
    (t / "explorations" / "2099-01-01_orphan").mkdir(parents=True)
    (t / "explorations" / "README.md").write_text("| a |" + chr(10) + "|---|" + chr(10) + "| `2099-02-02_gone` |" + chr(10), encoding="utf-8")
    (t / "MEMORY.md").write_text("- [LEARN:misc] no date" + chr(10), encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(t)], capture_output=True)
    return t


def t_lint(base: Path) -> Tuple[bool, str]:
    t = seeded_repo(base)
    r = py(str(TOOLS / "lint_docs.py"), "--root", str(t), "--json")
    codes = {(f["code"], f["severity"]) for f in json.loads(r.stdout or "[]")}
    want = {("SKILL-INDEX", "WARN"), ("SKILL-INDEX", "ERROR"), ("RULE-PATHS", "ERROR"), ("RULE-REVIEW", "WARN"),
            ("RULE-INDEX", "ERROR"), ("HOOK-FILE", "ERROR"), ("LINK", "ERROR"), ("SPEC-BLOCKED", "ERROR"),
            ("TILDE", "ERROR"), ("HYGIENE", "WARN"), ("MEMORY-FORMAT", "WARN"), ("EXPLORE-INDEX", "WARN"),
            ("SKILL-SPEC", "ERROR"), ("AGENT-SPEC", "ERROR"), ("ROOT-FILES", "WARN")}
    missing = want - codes
    real = py(str(TOOLS / "lint_docs.py"))
    return not missing and r.returncode == 1 and real.returncode == 0, \
        "missing=%s / 실제 저장소 rc=%d" % (missing, real.returncode)


# ---------------------------------------------------------------- hooks (발동과 fail-open)

def t_hooks(base: Path) -> Tuple[bool, str]:
    bad = []
    for h in sorted(HOOKS.glob("*.py")):
        if h.name in ("hooklib.py",):
            continue
        for inp in ("garbage", "{}"):
            r = py(str(h), stdin=inp, env={"CLAUDE_NOTIFY": "off", "CLAUDE_HANDOFF": "off",
                                           "CLAUDE_PROJECT_DIR": str(base)})
            if r.returncode != 0:
                bad.append("%s(%s) rc=%d" % (h.name, inp, r.returncode))
    # claims_watch는 심은 장부에서 STALE을 알려야 한다
    seeded = FIX / "check_numbers" / "seeded"
    r = py(str(HOOKS / "claims_watch.py"), stdin=json.dumps({"tool_name": "Bash", "session_id": "selftest-%d" % os.getpid()}),
           env={"CLAUDE_PROJECT_DIR": str(seeded)})
    if "STALE" not in r.stdout:
        bad.append("claims_watch가 STALE을 알리지 않음")
    r = py(str(HOOKS / "statusline.py"), stdin=json.dumps({"model": {"display_name": "M"}, "permission_mode": "plan"}))
    if "[PLAN]" not in r.stdout:
        bad.append("statusline 출력 이상: %r" % r.stdout[:60])
    # settings.json에 등록된 hook 파일이 모두 있나
    st = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    cmds = [h["command"] for g in st.get("hooks", {}).values() for x in g for h in x["hooks"]]
    cmds.append(st.get("statusLine", {}).get("command", ""))
    for c in cmds:
        for part in c.split('"'):
            if "/.claude/hooks/" in part:
                f = ROOT / part.split("/", 1)[1]
                if not f.is_file():
                    bad.append("등록됐으나 없는 파일: %s" % f.name)
    return not bad, "; ".join(bad) or "hooks %d개 fail-open, 발동 확인" % len(list(HOOKS.glob("*.py")))


# ---------------------------------------------------------------- precommit (임시 git 저장소)

def t_precommit(base: Path) -> Tuple[bool, str]:
    t = base / "precommit repo"
    shutil.copytree(ROOT, t, ignore=shutil.ignore_patterns(".git", "fixtures", "__pycache__", ".changelog"))
    g = lambda *a: subprocess.run(["git", "-C", str(t), *a], capture_output=True)  # noqa: E731
    g("init", "-q")
    g("add", "-A")
    env = {"SELFTEST_RUNNING": "1"}  # 복사본 커밋이 다시 selftest를 부르지 않게
    r1 = py(str(t / "tools" / "precommit.py"), cwd=t, env=env)
    fake = "sk-" + "ant-" + "abcdefghijklmnopqrstuvwxyz123456"  # 이 파일 자체가 비밀 패턴에 걸리지 않게 조립
    (t / "leak.py").write_text('API_KEY = "%s"\n' % fake, encoding="utf-8")
    g("add", "leak.py")
    r2 = py(str(t / "tools" / "precommit.py"), cwd=t, env=env)
    ok = r2.returncode == 1 and "Anthropic" in r2.stdout and fake[:10] not in r2.stdout
    return ok and r1.returncode == 0, "깨끗한 커밋 rc=%d(%s) / 비밀 커밋 rc=%d" % (
        r1.returncode, (r1.stdout.strip().splitlines() or [""])[-1][:60], r2.returncode)


def main() -> int:
    base = Path(tempfile.mkdtemp(prefix="selftest 공백 "))
    try:
        check("check_numbers: 깨끗한 장부 통과", t_cn_clean)
        check("check_numbers: 심은 오류 장부(수직·수평·STALE·EXPLAINED·표지)", t_cn_seeded)
        check("check_numbers: --stale-only", t_cn_stale_only)
        check("check_numbers: 보고서 부록 A(불일치·원천 오류·COVERAGE)", t_cn_report)
        check("quality_check: 깨끗한 통과 / 심은 11종 탐지", t_qc)
        check("quality_check: 탐색 폴더는 치명을 경고로(문법 제외)", lambda: t_qc_explore(base))
        check("lint_docs: 사전등록 ↔ config 대조, 시도 기록부 덧붙이기만", lambda: t_prereg(base))
        check("lint_docs: 심은 오류 탐지(한글·공백 경로, CRLF, BOM) + 실제 저장소 통과", lambda: t_lint(base))
        check("hooks: fail-open, claims_watch·statusline 발동, 등록 파일 존재", lambda: t_hooks(base))
        check("precommit: 비밀 차단(값 미출력)", lambda: t_precommit(base))
    finally:
        shutil.rmtree(base, ignore_errors=True)
    failed = [r for r in results if not r[1]]
    for name, ok, detail in results:
        print("[%s] %s%s" % ("PASS" if ok else "FAIL", name, (" - " + detail) if (VERBOSE or not ok) else ""))
    print("selftest: %d/%d 통과" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
