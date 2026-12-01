#!/usr/bin/env python3
"""sync_agent_skills.py - 다른 하네스(Codex, Antigravity 등)가 `.claude/skills/`의 스킬을 쓰게 하는 다리를 만든다.

Codex와 Google Antigravity는 열린 Agent Skills 형식(SKILL.md가 든 폴더)을 저장소 루트의
`.agents/skills/`에서 읽는다. Claude Code는 `.claude/skills/`를 읽는다. 두 벌을 두면 어긋나므로,
다리를 놓는 스킬마다 작은 래퍼를 생성한다: 같은 `name`, 같은 `description` 줄(다른 에이전트가
같은 요청에 이 스킬을 고르게), 그리고 진짜 지시가 있는 `.claude/skills/`로 보내는 본문.
복사나 심볼릭 링크는 쓰지 않는다(복사는 어긋나고, Windows는 심볼릭 링크를 못 만들 수 있다).
`AGENTS.md`(다른 에이전트가 먼저 읽는 안내, CLAUDE.md를 가리킴)도 생성한다.

에이전트 하나가 처음부터 끝까지 돌릴 수 있는 스킬만 다리를 놓는다(INCLUDE). 여러 독립 검토자가
핵심인 스킬이나 Claude Code 자체를 다루는 스킬은 EXCLUDE에 이유와 함께 둔다. 어느 쪽에도 없는
스킬은 Claude 전용으로 남고 경고만 한다.

`disable-model-invocation: true`인 스킬과 commit은 `agents/openai.yaml`도 받는다(Codex가 스스로
시작하지 않게. 이름으로 부르면 돈다).

사용자가 원할 때만 실행한다. 표준 라이브러리만 쓴다.

사용:
  python tools/sync_agent_skills.py                 # 래퍼를 쓰거나 갱신
  python tools/sync_agent_skills.py --check         # 아무것도 바꾸지 않음. 낡았으면 종료 코드 1 (--dry-run도 같음)
  python tools/sync_agent_skills.py --out DIR       # 저장소 대신 DIR 아래에 .agents/, AGENTS.md를 씀(시험용)
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Dict, List

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass

REPO = Path(__file__).resolve().parent.parent

INCLUDE = [
    # 연구·글쓰기
    "interview-me", "lit-review", "research-ideation", "preregister", "submission-disclosures",
    "respond-to-referees", "respond-to-eval", "adjudicate-review", "check-writing",
    # 데이터·코드·재현
    "simulation-study", "power-analysis", "audit-claims", "replication-package",
    "capture-environment", "disclosure-check", "diagnose", "differential-audit", "blast-radius",
    # 강의·발표
    "teach-from-paper", "syllabus", "scaffold-exercises",
    # 기록·커밋
    "write-adr", "write-report", "commit", "verify",
]
EXCLUDE = {
    # 독립·병렬 검토자가 핵심이라 에이전트 하나가 정직하게 대신할 수 없다.
    "review-paper": "편집자와 독립 심사자 여럿",
    "verify-claims": "원고를 보지 않은 새 맥락 검증자",
    "challenge": "다른 분석 경로로 펼치기",
    "voice-profile": "문서마다 하위 에이전트 하나로 말뭉치 읽기",
    "deep-audit": "독립 탐색자와 판정자를 펼침",
    # Claude Code 자체(세션, 기억, 권한, 스킬 작성)나 이 템플릿의 세션 장치에 묶임.
    "checkpoint": "Claude Code 세션 인수인계",
    "context-status": "Claude Code 맥락 상태",
    "permission-check": "Claude Code 권한 설정",
    "learn": "Claude Code 자동 메모리",
    "promote-memory": "Claude Code 자동 메모리와 위원 에이전트",
    "new-skill": ".claude/skills 스킬 작성",
    "oracle-review": "Claude Code가 다른 회사 모델을 부름",
    "init-project": "Claude Code 설정 초기화",
    "run-stage-instructions": "실행 세션 절차와 hooks",
    "fileaudit": "설계·실행 세션 분담",
    # 발표(Beamer·Quarto): 검토 에이전트 여럿, 비평/수정 반복, 렌더 도구에 묶임.
    "create-lecture": "지식 기반 규칙과 검토 에이전트",
    "translate-to-quarto": "beamer-translator 에이전트와 비평/수정 반복",
    "qa-quarto": "비평/수정 에이전트 반복",
    "slide-excellence": "검토 에이전트 여럿을 펼침",
    "visual-audit": "slide-auditor 에이전트",
    "pedagogy-review": "pedagogy-reviewer 에이전트",
    "new-diagram": "tikz-reviewer 에이전트 반복",
    "extract-tikz": "XeLaTeX·변환 도구와 발표 폴더 규칙",
    "compile-latex": "XeLaTeX 빌드 절차(다른 하네스는 직접 빌드)",
    "deploy": "site/ 배포 절차",
    "verify-artifact": "인계 직전 확인, 사용자 대화 필요",
}
NO_IMPLICIT = {"commit"}  # disable-model-invocation: true 외에 추가로

HEADER = ("<!-- tools/sync_agent_skills.py가 .claude/skills/{name}/SKILL.md에서 생성. "
          "직접 고치지 말 것: 원본을 고치고 스크립트를 다시 돌린다. -->")
BODY = """
# {name}

이 스킬의 지시는 [`.claude/skills/{name}/SKILL.md`](../../../.claude/skills/{name}/SKILL.md)에 있다.
지금 그 파일을 읽고, 그 파일이 가리키는 파일과 함께 따른다. 아직 읽지 않았으면
[`AGENTS.md`](../../../AGENTS.md)를 먼저 읽는다.

Claude Code용으로 쓴 것이다. Codex, Antigravity, 다른 에이전트에서 돌릴 때:

- **인자.** `$ARGUMENTS`라고 된 곳에는 사용자가 요청한 것을 쓴다.
- **Claude Code 에이전트.** 어떤 단계가 `.claude/agents/`의 에이전트에게 일을 넘기면(`Agent`나 `Task`
  도구), 절차의 그 자리에서 그 단계를 한다. 나중으로 미루거나 건너뛰지 않는다. 뒤를 막는 단계는
  여전히 막는다. 그 단계가 무엇을 보는지는 에이전트 파일을 읽는다.
- **새 맥락.** 작업을 보지 않은 맥락이 필요한 단계(예: 원고를 봐서는 안 되는 주장 검증자)는 도구가
  허락하면 원고를 보지 않은 별도 세션·작업자에서 돌리고 그 단계가 말한 것만 넘긴다. 못 하면 직접
  하되 그 결과마다 *독립 검증 안 됨*을 표시하고, 기대기 전에 Claude Code에서 다시 확인하라고
  사용자에게 말한다(인용은 `/verify-claims`).
- **Claude Code 설정.** 원본 frontmatter의 `allowed-tools`, `model`, `effort`, `argument-hint`,
  `disable-model-invocation`은 Claude Code 설정이다. 무시한다.
- **안전장치.** Claude Code의 hooks는 돌지 않는다. `AGENTS.md`의 규칙을 직접 지킨다. git
  pre-commit 점검(`python tools/precommit.py`)은 커밋에 그대로 적용된다.
"""
OPENAI_YAML = """# tools/sync_agent_skills.py가 생성. Codex는 요청받을 때만 이 스킬을 돌린다.
policy:
  allow_implicit_invocation: false
"""
AGENTS_MD = """<!-- tools/sync_agent_skills.py가 생성. 직접 고치지 말 것. -->
# AGENTS.md

Claude Code가 아닌 에이전트(Codex, Antigravity 등)를 위한 안내다.

1. **먼저 [`CLAUDE.md`](CLAUDE.md)를 읽고 그 규칙을 그대로 따른다.** 절대 규칙(비밀을 남기지 않음,
   원천은 읽기만, 연구 결정은 사용자, `git push`와 `--no-verify` 금지, `git add -A` 금지)은 여기서도
   같다. Claude Code의 권한 설정과 hooks가 너에게는 돌지 않으니 직접 지킨다.
2. `.claude/rules/`의 규칙은 머리의 `paths:`에 맞는 파일을 다룰 때 읽는다.
3. 스킬은 `.agents/skills/`에 있고, 각각 `.claude/skills/<이름>/SKILL.md`의 진짜 지시로 보낸다.
   다리를 놓은 스킬: {skills}.
4. 커밋 전에는 `python tools/precommit.py`(또는 `/verify` 절차)를 돌린다.
"""


def _frontmatter(text: str) -> str:
    if not text.startswith("---"):
        raise ValueError("frontmatter 없음")
    return text.split("---", 2)[1]


def expected(src: Path, out_root: Path) -> Dict[Path, str]:
    """다리에 있어야 할 모든 파일(절대 경로 → 내용)."""
    dst = out_root / ".agents" / "skills"
    out: Dict[Path, str] = {}
    for name in INCLUDE:
        fm = _frontmatter((src / name / "SKILL.md").read_text(encoding="utf-8-sig"))
        desc = next(l for l in fm.splitlines() if l.startswith("description:"))
        out[dst / name / "SKILL.md"] = ("---\nname: %s\n%s\n---\n" % (name, desc)
                                        + HEADER.format(name=name) + "\n" + BODY.format(name=name))
        if name in NO_IMPLICIT or re.search(r"^disable-model-invocation:\s*true\s*$", fm, re.M):
            out[dst / name / "agents" / "openai.yaml"] = OPENAI_YAML
    out[out_root / "AGENTS.md"] = AGENTS_MD.format(skills=", ".join("`%s`" % n for n in INCLUDE))
    return out


def unclassified(src: Path) -> List[str]:
    skills = {p.parent.name for p in src.glob("*/SKILL.md")}
    return [".claude/skills/%s: 분류 안 됨 — Claude 전용으로 남는다. 다리를 놓으려면 "
            "tools/sync_agent_skills.py의 INCLUDE에 넣고 실행(아니면 EXCLUDE에 이유와 함께)" % n
            for n in sorted(skills - set(INCLUDE) - set(EXCLUDE))]


def list_errors(src: Path) -> List[str]:
    skills = {p.parent.name for p in src.glob("*/SKILL.md")}
    errs = ["%s: INCLUDE와 EXCLUDE 둘 다에 있음" % n for n in sorted(set(INCLUDE) & set(EXCLUDE))]
    errs += ["%s: 목록에 있지만 .claude/skills/%s/SKILL.md가 없음" % (n, n)
             for n in sorted((set(INCLUDE) | set(EXCLUDE)) - skills)]
    return errs


def problems(src: Path, out_root: Path) -> List[str]:
    errs = list_errors(src)
    if errs:
        return errs
    want = expected(src, out_root)
    for path, text in sorted(want.items()):
        rel = path.relative_to(out_root).as_posix()
        if not path.exists():
            errs.append("%s: 없음 — python tools/sync_agent_skills.py 실행" % rel)
        elif path.read_text(encoding="utf-8") != text:
            errs.append("%s: 원본과 어긋남 — python tools/sync_agent_skills.py 실행" % rel)
    dst = out_root / ".agents" / "skills"
    if dst.exists():
        for path in sorted(p for p in dst.rglob("*") if p.is_file()):
            if path not in want:
                errs.append("%s: 다리를 놓은 스킬에서 생성된 것이 아님 — 지우거나 INCLUDE에 넣는다"
                            % path.relative_to(out_root).as_posix())
    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description="Codex 등 다른 하네스용 .agents/skills/ 래퍼와 AGENTS.md 생성")
    ap.add_argument("--check", action="store_true", help="바꾸지 않고 확인만. 낡았으면 종료 코드 1")
    ap.add_argument("--dry-run", action="store_true", help="--check와 같음")
    ap.add_argument("--root", default=str(REPO), help="원본 스킬을 읽을 저장소 루트(기본: tools/의 부모)")
    ap.add_argument("--out", default=None, help="출력 루트(기본: --root). 시험할 때 임시 폴더를 준다")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    src = root / ".claude" / "skills"
    out_root = Path(a.out).resolve() if a.out else root
    if not src.is_dir():
        print("sync_agent_skills: %s 없음" % src, file=sys.stderr)
        return 1

    if a.check or a.dry_run:
        errs = problems(src, out_root)
        for e in errs:
            print("sync_agent_skills: " + e)
        for w in unclassified(src):
            print("sync_agent_skills: 경고: " + w)
        if not errs:
            print("sync_agent_skills: 최신 상태(%d개 다리, %d개 제외)" % (len(INCLUDE), len(EXCLUDE)))
        return 1 if errs else 0

    for w in unclassified(src):
        print("sync_agent_skills: 경고: " + w, file=sys.stderr)
    errs = list_errors(src)
    if errs:
        for e in errs:
            print("sync_agent_skills: " + e, file=sys.stderr)
        return 1
    want = expected(src, out_root)
    dst = out_root / ".agents" / "skills"
    if dst.exists():
        for path in sorted(p for p in dst.rglob("*") if p.is_file()):
            if path not in want:
                path.unlink()
    for path, text in want.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    print("sync_agent_skills: %d개 파일을 썼다(%d개 스킬 → %s, AGENTS.md)" % (len(want), len(INCLUDE), dst))
    return 0


if __name__ == "__main__":
    sys.exit(main())
