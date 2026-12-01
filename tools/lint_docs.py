#!/usr/bin/env python3
"""lint_docs.py - 문서 일관성 린트 (ADR 목록, 보고서 목록, 물결표, 플레이스홀더, 낡음, 비밀 위생).

Python 3.9+ 표준 라이브러리만 사용한다. Windows/Linux에서 같게 동작한다.
기본 root는 이 파일이 있는 tools/ 의 부모 폴더이며 --root로 바꾼다.

    python tools/lint_docs.py [--root DIR] [--strict] [--stale-days N] [--only CODE[,CODE]] [--json]

출력: `[ERROR|WARN|INFO] CODE path:line 메시지`. ERROR가 있으면 종료코드 1
(--strict면 WARN도), 사용법 오류는 2.
"""
from __future__ import annotations

import argparse
import csv
import io
import subprocess
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path
from typing import Dict, Iterator, List, NamedTuple, Optional, Tuple
from urllib.parse import unquote

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass

SKIP_DIRS = {".git", ".changelog", "venv", ".venv", "node_modules", "__pycache__", ".ipynb_checkpoints"}
PLACEHOLDER_SKIP_TOP = {".claude", "dot-claude", ".changelog"}  # 템플릿 원본/모듈은 {{ }}가 정상
ALL_CODES = [
    "TILDE", "PLACEHOLDER", "ADR-INDEX", "ADR-DUP", "ADR-GAP", "ADR-STATUS", "ADR-SUPERSEDE", "ADR-LONG",
    "RPT-NAME", "RPT-INDEX", "STALE-STATUS", "STALE-CHANGELOG", "CLAUDE-LEN", "CLAUDE-DATE",
    "ENV-IGNORE", "ENV-EXAMPLE", "SKILL-INDEX", "RULE-PATHS", "RULE-REVIEW", "RULE-INDEX", "HOOK-FILE",
    "LINK", "HYGIENE", "SPEC-BLOCKED", "CLAIMS-STALE", "MEMORY-FORMAT", "EXPLORE-INDEX", "PREREG-CONFIG", "REGISTRY", "SKILL-SPEC", "AGENT-SPEC", "ROOT-FILES",
]
# 시험용 예제(오류를 일부러 심은 파일)와 원문 보관 문서는 링크·위생·물결표 점검에서 뺀다.
LINK_SKIP = ("tools/fixtures/", ".claude/references/")

ADR_FILE_RE = re.compile(r"^(\d{4})-.+\.md$")
STATUS_LINE_RE = re.compile(r"^- 상태: \*\*(.+?)\*\*")
RPT_NAME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_.+\.md$")
RUN_TS_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})T(\d{2})-(\d{2})-(\d{2})Z")
DATE_RE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
URL_RE = re.compile(r"https?://[^\s)>\]]+")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


class Finding(NamedTuple):
    sev: str
    code: str
    path: str
    line: Optional[int]
    msg: str

    def text(self) -> str:
        loc = self.path + (":%d" % self.line if self.line else "")
        return "[%s] %s %s %s" % (self.sev, self.code, loc, self.msg)

    def as_dict(self) -> Dict[str, object]:
        return {"severity": self.sev, "code": self.code, "path": self.path, "line": self.line, "message": self.msg}


# ---------------------------------------------------------------- 공통 도우미

def rel(root: Path, p: Path) -> str:
    return p.relative_to(root).as_posix()


def read_lines(p: Path) -> List[str]:
    return p.read_text(encoding="utf-8-sig", errors="replace").splitlines()


def walk_md(root: Path) -> Iterator[Path]:
    for dirpath, dirnames, filenames in os.walk(str(root)):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for f in sorted(filenames):
            if f.lower().endswith(".md"):
                yield Path(dirpath) / f


def split_row(line: str) -> Optional[List[str]]:
    """마크다운 표의 한 줄을 셀 목록으로. 표 줄이 아니면 None. 이스케이프된 \\| 는 셀 구분이 아니다."""
    s = line.strip()
    if not s.startswith("|"):
        return None
    cells = re.split(r"(?<!\\)\|", s)[1:]
    if s.endswith("|") and not s.endswith("\\|") and cells:
        cells = cells[:-1]
    return [c.strip().replace("\\|", "|") for c in cells]


def is_sep_row(cells: List[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-+:?", c) for c in cells if c) and any(cells)


def parse_date(s: str) -> Optional[dt.date]:
    m = DATE_RE.search(s)
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def iter_text_lines(lines: List[str]) -> Iterator[Tuple[int, str]]:
    """코드 펜스(``` 또는 ~~~) 밖의 (줄번호, 텍스트). 같은 문자의 펜스만 닫는다."""
    fence: Optional[str] = None
    for no, ln in enumerate(lines, 1):
        m = FENCE_RE.match(ln)
        if m:
            ch = m.group(1)[0]
            if fence is None:
                fence = ch
            elif fence == ch:
                fence = None
            continue
        if fence is None:
            yield no, ln


# ---------------------------------------------------------------- 1. TILDE

def mask_code(line: str) -> str:
    """인라인 코드 스팬, 백슬래시 이스케이프(\\~), URL을 같은 길이의 공백으로 가린 줄."""
    out = list(line)
    i, n = 0, len(line)
    while i < n:
        c = line[i]
        if c == "\\":
            out[i:i + 2] = " " * len(out[i:i + 2])
            i += 2
        elif c == "`":
            j = i
            while j < n and line[j] == "`":
                j += 1
            run, k, close = j - i, j, -1
            while k < n:
                if line[k] == "`":
                    m = k
                    while m < n and line[m] == "`":
                        m += 1
                    if m - k == run:
                        close = m
                        break
                    k = m
                else:
                    k += 1
            end = close if close >= 0 else j  # 짝 없는 백틱은 그 글자만 가린다
            out[i:end] = " " * (end - i)
            i = end
        elif c == "h" and URL_RE.match(line, i):
            end = URL_RE.match(line, i).end()  # type: ignore[union-attr]
            out[i:end] = " " * (end - i)
            i = end
        else:
            i += 1
    return "".join(out)


def bare_tilde_columns(line: str) -> List[int]:
    return [m.start() for m in re.finditer("~", mask_code(line))]


def check_tilde(root: Path) -> List[Finding]:
    res: List[Finding] = []
    for p in walk_md(root):
        for no, ln in iter_text_lines(read_lines(p)):
            if bare_tilde_columns(ln):
                res.append(Finding("ERROR", "TILDE", rel(root, p), no,
                                   "이스케이프 안 한 `~` (범위는 ' - ', 날짜 기간은 ' \\~ ')"))
    return res


# ---------------------------------------------------------------- 2. PLACEHOLDER

def check_placeholder(root: Path) -> List[Finding]:
    res: List[Finding] = []
    for p in walk_md(root):
        parts = p.relative_to(root).parts
        if parts[0] in PLACEHOLDER_SKIP_TOP or "TEMPLATE" in p.name:
            continue
        for no, ln in enumerate(read_lines(p), 1):
            # 코드 스팬 안과 설명용 `{{...}}` 표기는 미기입 자리가 아니다
            masked = mask_code(ln.replace("{{...}}", "       "))
            for m in re.finditer(r"\{\{.*?(?:\}\}|$)", masked):
                snippet = ln[m.start():m.end()]
                sev = "INFO" if snippet.startswith("{{미정") else "WARN"
                res.append(Finding(sev, "PLACEHOLDER", rel(root, p), no, snippet[:100]))
    return res


# ---------------------------------------------------------------- 3. ADR

def norm_status(text: str) -> Tuple[Optional[str], Optional[str], bool]:
    """상태 문자열 -> (토큰, 대체 대상 번호, 다른 저장소 참조 여부). 알 수 없으면 토큰 None."""
    t = re.sub(r"[*`]", "", text).strip()
    if t.startswith("대체됨"):
        m = re.match(r"대체됨\s*\(\s*→\s*((?:[^\s:)]+:)?)(\d{1,4})", t)
        if m:
            num = m.group(2).zfill(4)
            return "대체됨(→ %s)" % num, num, bool(m.group(1))
        return "대체됨", None, False
    if re.match(r"확정\s*\(임시\)", t):
        return "확정(임시)", None, False
    if t.startswith("확정"):
        return "확정", None, False
    if t.startswith("제안"):
        return "제안", None, False
    return None, None, False


def adr_files(d: Path) -> List[Path]:
    return sorted(f for f in d.iterdir()
                  if f.is_file() and ADR_FILE_RE.match(f.name) and not f.name.startswith("0000-"))


def adr_readme_rows(lines: List[str]) -> List[Tuple[int, str, str, str]]:
    """README 표에서 첫 셀에 링크가 있는 행 -> (줄, 링크 대상, 상태 셀, 원문)."""
    rows = []
    for no, ln in enumerate(lines, 1):
        cells = split_row(ln)
        if not cells or len(cells) < 3 or is_sep_row(cells):
            continue
        m = LINK_RE.search(cells[0])
        if not m:
            continue
        target = unquote(m.group(1).strip().split("#")[0]).replace("\\", "/")
        if target.startswith("./"):
            target = target[2:]
        if target.lower().endswith(".md"):
            rows.append((no, target, cells[2], ln))
    return rows


def check_adr(root: Path) -> List[Finding]:
    d = root / "docs" / "decisions"
    if not d.is_dir():
        return []
    res: List[Finding] = []
    base = "docs/decisions/"
    files = adr_files(d)
    by_num: Dict[str, List[Path]] = {}
    for f in files:
        by_num.setdefault(ADR_FILE_RE.match(f.name).group(1), []).append(f)  # type: ignore[union-attr]
    nums = sorted(by_num)

    # ADR-DUP / ADR-GAP
    for n in nums:
        if len(by_num[n]) > 1:
            res.append(Finding("ERROR", "ADR-DUP", base + by_num[n][1].name, None,
                               "번호 %s 중복: %s" % (n, ", ".join(f.name for f in by_num[n]))))
    if nums:
        have = set(int(n) for n in nums)
        missing = ["%04d" % k for k in range(1, max(have) + 1) if k not in have]
        if missing:
            res.append(Finding("WARN", "ADR-GAP", base.rstrip("/"), None, "번호 빠짐: " + ", ".join(missing)))

    # README 표
    readme = d / "README.md"
    rows: List[Tuple[int, str, str, str]] = []
    if readme.is_file():
        rows = adr_readme_rows(read_lines(readme))
    elif files:
        res.append(Finding("ERROR", "ADR-INDEX", base + "README.md", None, "README.md 없음(ADR 목록 없음)"))
    row_by_name: Dict[str, Tuple[int, str]] = {}
    for no, target, status, raw in rows:
        row_by_name.setdefault(target, (no, status))
        if not (d / target).is_file():
            res.append(Finding("ERROR", "ADR-INDEX", base + "README.md", no, "목록의 파일 없음: " + target))
        if len(raw.rstrip()) > 220:
            res.append(Finding("WARN", "ADR-LONG", base + "README.md", no,
                               "목록 한 줄이 %d자(220자 초과). 한 문장으로 줄이고 근거는 본문으로" % len(raw.rstrip())))
    if readme.is_file():
        for f in files:
            if f.name not in row_by_name:
                res.append(Finding("ERROR", "ADR-INDEX", base + f.name, None, "README.md 목록에 없음"))

    # ADR-STATUS / ADR-SUPERSEDE
    def supersede(path: str, line: Optional[int], target: Optional[str], foreign: bool) -> None:
        if target and not foreign and target not in by_num:
            res.append(Finding("ERROR", "ADR-SUPERSEDE", path, line, "대체 대상 ADR %s 파일이 없음" % target))

    for f in files:
        lines = read_lines(f)
        sl = next(((i, m.group(1)) for i, ln in enumerate(lines, 1) for m in [STATUS_LINE_RE.match(ln)] if m), None)
        row = row_by_name.get(f.name)
        if sl is None:
            res.append(Finding("WARN", "ADR-STATUS", base + f.name, None, "'- 상태: **...**' 줄이 없음"))
            continue
        ftok, ftarget, fforeign = norm_status(sl[1])
        if ftok is None:
            res.append(Finding("WARN", "ADR-STATUS", base + f.name, sl[0], "알 수 없는 상태 값: " + sl[1]))
        supersede(base + f.name, sl[0], ftarget, fforeign)
        if ftok == "대체됨":
            res.append(Finding("WARN", "ADR-SUPERSEDE", base + f.name, sl[0], "대체됨인데 '→ NNNN' 대상이 없음"))
        if row:
            rtok, rtarget, rforeign = norm_status(row[1])
            if rtok is None:
                res.append(Finding("WARN", "ADR-STATUS", base + "README.md", row[0], "알 수 없는 상태 값: " + row[1]))
            elif ftok is not None and rtok != ftok:
                res.append(Finding("ERROR", "ADR-STATUS", base + f.name, sl[0],
                                   "파일 상태 '%s' 와 README 상태 '%s' 가 다름(README:%d)" % (ftok, rtok, row[0])))
            if rtarget != ftarget:
                supersede(base + "README.md", row[0], rtarget, rforeign)
    return res


def adr_dates(root: Path) -> List[Tuple[dt.date, str]]:
    d = root / "docs" / "decisions"
    out: List[Tuple[dt.date, str]] = []
    if d.is_dir():
        for f in adr_files(d):
            for ln in read_lines(f):
                m = re.match(r"^- 날짜:\s*(.*)", ln)
                if m and parse_date(m.group(1)):
                    out.append((parse_date(m.group(1)), "ADR " + f.name))  # type: ignore[arg-type]
                    break
    return out


# ---------------------------------------------------------------- 4. RPT

def report_files(root: Path) -> List[Path]:
    d = root / "reports"
    if not d.is_dir():
        return []
    return sorted(f for f in d.iterdir()
                  if f.is_file() and f.suffix.lower() == ".md" and f.name not in ("README.md", "TEMPLATE.md"))


def cell_md_names(cell: str) -> List[str]:
    """표 셀에서 .md 파일명(링크 대상, 백틱, 맨 토큰 순) 추출."""
    found = [m.group(1) for m in re.finditer(r"\]\(([^)]+?\.md)\)", cell)]
    found += [m.group(1) for m in re.finditer(r"`([^`]+?\.md)`", cell)]
    if not found:
        found = re.findall(r"[^\s`\[\]()|<>]+\.md", cell)
    names = []
    for x in found:
        x = unquote(x).strip().replace("\\", "/")
        x = x[2:] if x.startswith("./") else x
        x = x[len("reports/"):] if x.startswith("reports/") else x
        names.append(x)
    return names


def check_reports(root: Path) -> List[Finding]:
    d = root / "reports"
    if not d.is_dir():
        return []
    res: List[Finding] = []
    files = report_files(root)
    for f in files:
        if not RPT_NAME_RE.match(f.name):
            res.append(Finding("WARN", "RPT-NAME", "reports/" + f.name, None, "파일명이 YYYY-MM-DD_<제목>.md 형식이 아님"))
    readme = d / "README.md"
    if not readme.is_file():
        if files:
            res.append(Finding("ERROR", "RPT-INDEX", "reports/README.md", None, "README.md 없음(보고서 목록 없음)"))
        return res
    mentioned: Dict[str, int] = {}
    for no, ln in enumerate(read_lines(readme), 1):
        cells = split_row(ln)
        if not cells or len(cells) < 3 or is_sep_row(cells) or "{{" in cells[2]:
            continue
        for name in cell_md_names(cells[2]):
            mentioned.setdefault(name, no)
            if not (d / name).is_file():
                res.append(Finding("ERROR", "RPT-INDEX", "reports/README.md", no, "목록의 파일 없음: " + name))
    for f in files:
        if f.name not in mentioned:
            res.append(Finding("ERROR", "RPT-INDEX", "reports/" + f.name, None, "reports/README.md 목록에 없음"))
    return res


# ---------------------------------------------------------------- 5. 낡음

def list_runs(root: Path) -> List[Tuple[dt.datetime, str, bool]]:
    """.changelog/runs 의 (UTC 시각, 파일명, claim 여부). 시각을 못 읽는 파일은 제외."""
    d = root / ".changelog" / "runs"
    out = []
    if d.is_dir():
        for f in sorted(d.iterdir()):
            m = RUN_TS_RE.match(f.name)
            if f.is_file() and m and f.name.endswith(".json"):
                try:
                    t = dt.datetime(*[int(x) for x in m.groups()])
                except ValueError:
                    continue
                out.append((t, f.name, f.name.endswith(".claim.json")))
    return out


def check_stale_status(root: Path, stale_days: int) -> List[Finding]:
    sp = root / "docs" / "STATUS.md"
    if not sp.is_file():
        return []
    path = "docs/STATUS.md"
    sline, stoken = None, ""
    for no, ln in enumerate(read_lines(sp), 1):
        m = re.search(r"최종 갱신\s*(\S+)", ln)
        if m:
            sline, stoken = no, m.group(1)
            break
    if sline is None:
        return [Finding("WARN", "STALE-STATUS", path, None, "'최종 갱신 YYYY-MM-DD' 줄이 없음")]
    sdate = parse_date(stoken)
    if sdate is None:
        if "{{" in stoken:
            return [Finding("INFO", "STALE-STATUS", path, sline, "최종 갱신 날짜가 아직 미기입(플레이스홀더)")]
        return [Finding("WARN", "STALE-STATUS", path, sline, "최종 갱신 날짜를 읽을 수 없음: " + stoken)]
    cands: List[Tuple[dt.date, str]] = []
    for f in report_files(root):
        m = RPT_NAME_RE.match(f.name)
        if m and parse_date(f.name[:10]):
            cands.append((parse_date(f.name[:10]), "보고서 " + f.name))  # type: ignore[arg-type]
    cands += adr_dates(root)
    cands += [(t.date(), "changelog " + n) for t, n, _ in list_runs(root)]
    if not cands:
        return []
    newest = max(cands, key=lambda x: x[0])
    gap = (newest[0] - sdate).days
    if gap > stale_days:
        return [Finding("WARN", "STALE-STATUS", path, sline,
                        "STATUS 최종 갱신 %s, 최신 활동 %s(%s)로 %d일 앞섬(허용 %d일)"
                        % (sdate, newest[0], newest[1], gap, stale_days))]
    return []


def check_stale_changelog(root: Path, stale_days: int) -> List[Finding]:
    if not (root / ".changelog" / "runs").is_dir():
        return []
    runs = list_runs(root)
    claims = [t for t, _, c in runs if c]
    verified = [t for t, _, c in runs if not c]
    path = ".changelog/runs"
    if not claims:
        return []
    if not verified:
        return [Finding("WARN", "STALE-CHANGELOG", path, None,
                        "claim %d건, 검증 기록 0건 - diff --commit 누락 의심" % len(claims))]
    gap = (max(claims).date() - max(verified).date()).days
    if gap > stale_days:
        return [Finding("WARN", "STALE-CHANGELOG", path, None,
                        "claim 최신 %s, 검증 기록 최신 %s로 %d일 앞섬 - diff --commit 누락 의심"
                        % (max(claims).date(), max(verified).date(), gap))]
    return []


# ---------------------------------------------------------------- 6. CLAUDE.md

def check_claude_md(root: Path) -> List[Finding]:
    p = root / "CLAUDE.md"
    if not p.is_file():
        return []
    lines = read_lines(p)
    res: List[Finding] = []
    if len(lines) > 150:
        res.append(Finding("WARN", "CLAUDE-LEN", "CLAUDE.md", None, "%d줄(150줄 초과). 길면 규칙이 묻힌다" % len(lines)))
    date_re = re.compile(r"(?<!\d)(?:20\d\d-\d\d-\d\d|20\d\d\.\d\d\.\d\d)(?!\d)")
    skip_level = 0
    hits: List[int] = []
    for no, ln in enumerate(lines, 1):
        m = re.match(r"^(#{1,6})\s+(.*)", ln)
        if m:
            if "Compact instructions" in m.group(2):
                skip_level = len(m.group(1))
                continue
            if skip_level and len(m.group(1)) <= skip_level:
                skip_level = 0
        if not skip_level and date_re.search(ln):
            hits.append(no)
    if hits:
        res.append(Finding("WARN", "CLAUDE-DATE", "CLAUDE.md", hits[0],
                           "날짜가 있는 줄 %d개(앞 3개: %s). 상태·날짜는 docs/STATUS.md로"
                           % (len(hits), ", ".join(str(h) for h in hits[:3]))))
    return res


# ---------------------------------------------------------------- 7. 비밀 위생

def check_secrets(root: Path) -> List[Finding]:
    res: List[Finding] = []
    gi = root / ".gitignore"
    if not gi.is_file():
        res.append(Finding("ERROR", "ENV-IGNORE", ".gitignore", None, ".gitignore 없음(.env가 커밋될 수 있음)"))
    elif not any(ln.strip() in (".env", "/.env") for ln in read_lines(gi)):
        res.append(Finding("ERROR", "ENV-IGNORE", ".gitignore", None, ".gitignore에 `.env` 줄이 없음"))
    ex = root / ".env.example"
    if ex.is_file():
        for no, ln in enumerate(read_lines(ex), 1):
            s = ln.strip()
            if not s or s.startswith("#"):
                continue
            m = re.match(r"^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", s)
            if m and m.group(2).strip().strip("'\"").strip():
                # 값은 출력하지 않는다(비밀 노출 방지). 키 이름만.
                res.append(Finding("WARN", "ENV-EXAMPLE", ".env.example", no,
                                   "%s 에 값이 들어 있음(키 이름만 남긴다)" % m.group(1)))
    return res


# ---------------------------------------------------------------- 실행

# ---------------------------------------------------------------- 8. 무결성(스킬·규칙·hooks 목록)

def check_integrity(root: Path) -> List[Finding]:
    res: List[Finding] = []
    claude = root / "CLAUDE.md"
    ctext = claude.read_text(encoding="utf-8-sig", errors="replace") if claude.is_file() else ""
    sk = root / ".claude" / "skills"
    if sk.is_dir() and ctext:
        names = sorted(d.name for d in sk.iterdir() if (d / "SKILL.md").is_file())
        for n in names:
            if "`%s`" % n not in ctext:
                res.append(Finding("WARN", "SKILL-INDEX", ".claude/skills/%s/SKILL.md" % n, None,
                                   "CLAUDE.md 워크플로 목록에 없음"))
        for m in re.finditer(r"^- \*\*`([\w:-]+)`\*\*", ctext, re.M):
            if m.group(1) not in names and ":" not in m.group(1):
                res.append(Finding("ERROR", "SKILL-INDEX", "CLAUDE.md", ctext[:m.start()].count("\n") + 1,
                                   "목록의 스킬 `%s` 폴더가 없음" % m.group(1)))
    rd = root / ".claude" / "rules"
    if rd.is_dir():
        readme = rd / "README.md"
        rtext = readme.read_text(encoding="utf-8-sig", errors="replace") if readme.is_file() else ""
        for f in sorted(rd.glob("*.md")):
            head = f.read_text(encoding="utf-8-sig", errors="replace")[:600]
            r = rel(root, f)
            if not re.match(r"^---\s*\n(?:.*\n)*?paths:", head):
                res.append(Finding("ERROR", "RULE-PATHS", r, 1,
                                   "`paths:` 머리가 없음(범위 없는 규칙은 매 세션 읽힌다. 항상 적용할 규칙은 CLAUDE.md로)"))
            if f.name != "README.md":
                if "검수:" not in head:
                    res.append(Finding("WARN", "RULE-REVIEW", r, None, "`검수:` 표시가 없음"))
                if rtext and "`%s`" % f.name not in rtext:
                    res.append(Finding("WARN", "RULE-INDEX", r, None, ".claude/rules/README.md 표에 없음"))
        for no, ln in enumerate(rtext.splitlines(), 1):
            if not ln.lstrip().startswith("|"):
                continue  # 표 행만 본다
            for m in re.finditer(r"`([\w-]+\.md)`", ln):
                if m.group(1) != "README.md" and not (rd / m.group(1)).is_file():
                    res.append(Finding("ERROR", "RULE-INDEX", rel(root, readme), no,
                                       "목록의 규칙 `%s` 파일이 없음" % m.group(1)))
    st = root / ".claude" / "settings.json"
    if st.is_file():
        try:
            data = json.loads(st.read_text(encoding="utf-8-sig"))
        except ValueError as e:
            return res + [Finding("ERROR", "HOOK-FILE", ".claude/settings.json", None, "JSON 오류: %s" % e)]
        cmds: List[str] = []
        for groups in (data.get("hooks") or {}).values():
            for g in groups or []:
                cmds += [h.get("command", "") for h in g.get("hooks", [])]
        if isinstance(data.get("statusLine"), dict):
            cmds.append(data["statusLine"].get("command", ""))
        for c in cmds:
            for m in re.finditer(r"\$\{?CLAUDE_PROJECT_DIR\}?\"?/([^\"'\s]+)", c):
                if not (root / m.group(1)).is_file():
                    res.append(Finding("ERROR", "HOOK-FILE", ".claude/settings.json", None,
                                       "등록된 파일이 없음: %s" % m.group(1)))
    return res


# ---------------------------------------------------------------- 9. 상대 링크

def check_links(root: Path) -> List[Finding]:
    res: List[Finding] = []
    for p in walk_md(root):
        r = rel(root, p)
        if r.startswith(LINK_SKIP):
            continue
        for no, ln in iter_text_lines(read_lines(p)):
            for m in LINK_RE.finditer(mask_code(ln)):
                target = m.group(1).strip().split()[0] if m.group(1).strip() else ""
                if not target or re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("#"):
                    continue
                path = unquote(target.split("#", 1)[0])
                if not path:
                    continue
                dest = (root / path.lstrip("/")) if path.startswith("/") else (p.parent / path)
                if not dest.exists():
                    res.append(Finding("ERROR", "LINK", r, no, "깨진 상대 링크: %s" % target))
    return res


# ---------------------------------------------------------------- 10. 저장소 위생

def _git_files(root: Path) -> Optional[List[str]]:
    import subprocess
    try:
        out = subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=off", "ls-files", "-z",
                              "--cached", "--others", "--exclude-standard"], capture_output=True, timeout=20)
    except Exception:
        return None
    if out.returncode != 0:
        return None
    return [f for f in out.stdout.decode("utf-8", "replace").split("\0") if f]


def check_hygiene(root: Path, max_mb: int = 50) -> List[Finding]:
    res: List[Finding] = []
    files = _git_files(root)
    if files is None:
        return res
    junk = re.compile(r"(^|/)(\.DS_Store|Thumbs\.db|desktop\.ini|~\$[^/]*|[^/]*\.(tmp|bak|swp|orig))$", re.I)
    for f in files:
        if f.startswith(LINK_SKIP):
            continue
        p = root / f
        if junk.search(f):
            res.append(Finding("WARN", "HYGIENE", f, None, "임시·시스템 파일(.gitignore에 넣거나 지운다)"))
        try:
            size = p.stat().st_size
        except OSError:
            continue
        if size > max_mb * 1024 * 1024:
            res.append(Finding("WARN", "HYGIENE", f, None, "%.0fMB(%dMB 초과). 데이터는 git 밖이나 .gitignore로"
                               % (size / 1048576, max_mb)))
    return res


# ---------------------------------------------------------------- 11. 명세 승인과 BLOCKED

def check_specs(root: Path) -> List[Finding]:
    res: List[Finding] = []
    d = root / "docs" / "specs"
    if not d.is_dir():
        return res
    for p in sorted(d.glob("*.md")):
        if p.name in ("README.md", "TEMPLATE_SPEC.md"):
            continue
        lines = read_lines(p)
        approved = any(re.search(r"\*\*Status:\*\*\s*APPROVED", ln, re.I) for ln in lines[:15])
        if not approved:
            continue
        for no, ln in iter_text_lines(lines):
            cells = split_row(ln)
            if cells and any(c.strip().strip("`*") == "BLOCKED" for c in cells):
                res.append(Finding("ERROR", "SPEC-BLOCKED", rel(root, p), no,
                                   "APPROVED 명세에 BLOCKED 항목이 남아 있음"))
    return res


# ---------------------------------------------------------------- 12. 주장 장부 STALE

def check_claims_stale(root: Path) -> List[Finding]:
    res: List[Finding] = []
    d = root / "docs" / "claims"
    if not d.is_dir():
        return res
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import check_numbers as cn  # type: ignore
    except Exception:
        return res
    loader = cn.Loader(root)
    for p in sorted(d.glob("*.md")):
        if p.name in cn.LEDGER_SKIP or not cn.is_ledger(cn.read_lines(p)):
            continue
        r = cn.check_ledger(p, root, loader, stale_only=True)
        for c in r["claims"]:
            if c["status"] == cn.STALE:
                res.append(Finding("WARN", "CLAIMS-STALE", rel(root, p), c["line"],
                                   "%s: %s. `check_numbers.py`로 다시 대조" % (c["id"], c["note"])))
    return res


# ---------------------------------------------------------------- 13. MEMORY.md 형식

LEARN_CATS = {"workflow", "tool", "data", "writing"}
LEARN_RE = re.compile(r"^\s*(?:[-*]\s+)?\[LEARN:([^\]]*)\](.*)$")


def check_memory(root: Path) -> List[Finding]:
    res: List[Finding] = []
    p = root / "MEMORY.md"
    if not p.is_file():
        return res
    n = 0
    for no, ln in enumerate(p.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
        m = LEARN_RE.match(ln)
        if not m:
            continue
        n += 1
        cat, body = m.group(1).strip(), m.group(2)
        if cat not in LEARN_CATS:
            res.append(Finding("WARN", "MEMORY-FORMAT", "MEMORY.md", no,
                               "분류 `%s`는 workflow/tool/data/writing 중 하나가 아님" % cat))
        if "→" not in body:
            res.append(Finding("WARN", "MEMORY-FORMAT", "MEMORY.md", no, "`틀린 것 → 맞는 것` 형식이 아님"))
        if not re.search(r"\(\d{4}-\d{2}-\d{2}\)\s*$", body):
            res.append(Finding("WARN", "MEMORY-FORMAT", "MEMORY.md", no, "끝에 `(YYYY-MM-DD)` 날짜가 없음"))
    if n > 30:
        res.append(Finding("INFO", "MEMORY-FORMAT", "MEMORY.md", None,
                           "[LEARN] 항목 %d개(30개 초과): 정리 제안(낡은 것 삭제, 규칙 승격, /learn)" % n))
    return res


# ---------------------------------------------------------------- 14. 탐색 목록

EXPLORE_NAME_RE = re.compile(r"(?:(?:graduated|abandoned)_)?\d{4}-\d{2}-\d{2}_[^\s`|/)\]]+")


def check_explorations(root: Path) -> List[Finding]:
    res: List[Finding] = []
    d = root / "explorations"
    readme = d / "README.md"
    if not d.is_dir() or not readme.is_file():
        return res
    listed: Dict[str, int] = {}
    for no, ln in enumerate(readme.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
        if ln.lstrip().startswith("|"):
            for m in EXPLORE_NAME_RE.finditer(ln):
                listed.setdefault(m.group(0), no)
    actual = {p.name for p in d.iterdir() if p.is_dir() and p.name != "ARCHIVE" and not p.name.startswith(".")}
    arc = d / "ARCHIVE"
    if arc.is_dir():
        actual |= {p.name for p in arc.iterdir() if p.is_dir() and not p.name.startswith(".")}
    for n in sorted(actual - set(listed)):
        res.append(Finding("WARN", "EXPLORE-INDEX", "explorations/README.md", None,
                           "폴더 `%s`가 진행 중·보관 표에 없음" % n))
    for n in sorted(set(listed) - actual):
        res.append(Finding("WARN", "EXPLORE-INDEX", "explorations/README.md", listed[n],
                           "표의 `%s` 폴더가 없음" % n))
    for p in sorted(d.iterdir()):
        if p.is_dir() and p.name != "ARCHIVE" and p.name.startswith(("graduated_", "abandoned_")):
            res.append(Finding("WARN", "EXPLORE-INDEX", rel(root, p), None, "보관 이름인데 ARCHIVE/ 밖에 있음"))
    return res


# ---------------------------------------------------------------- 15. 사전등록 ↔ config/

FIXED_ROW_RE = re.compile(r"^\|\s*`?(config/[^`|#]+)#([^`|]+?)`?\s*\|\s*(.*?)\s*\|")


def load_config(path: Path) -> Tuple[Optional[object], Optional[str]]:
    """config 파일 -> (데이터, 읽지 못한 이유). YAML은 PyYAML이 있을 때만."""
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    suf = path.suffix.lower()
    try:
        if suf == ".json":
            return json.loads(text), None
        if suf == ".toml":
            try:
                import tomllib  # type: ignore
            except ImportError:
                return None, "Python 3.11 미만이라 TOML을 읽지 못함"
            return tomllib.loads(text), None
        if suf in (".yaml", ".yml"):
            try:
                import yaml  # type: ignore
            except ImportError:
                return None, "PyYAML이 없어 YAML을 읽지 못함(pip install pyyaml). 대조하지 못했으므로 통과가 아님"
            return yaml.safe_load(text), None
    except Exception as e:  # 형식 오류
        return None, "읽기 오류: %s" % e
    return None, "지원하지 않는 형식(%s)" % suf


def parse_registered(cell: str) -> object:
    v = cell.strip().strip("`").strip()
    if v.startswith(("[", "{")) or v in ("true", "false", "null"):
        try:
            return json.loads(v)
        except ValueError:
            pass
    try:
        return int(v)
    except ValueError:
        pass
    try:
        return float(v)
    except ValueError:
        pass
    return v.strip('"').strip("'")


def same_value(a: object, b: object) -> Optional[bool]:
    """같으면 True, 다르면 False, 비교 불가(dict 등)면 None."""
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return float(a) == float(b)
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return False
        rs = [same_value(x, y) for x, y in zip(a, b)]
        return None if None in rs else all(rs)
    if isinstance(a, dict) or isinstance(b, dict):
        return None
    return str(a) == str(b)


def check_prereg(root: Path) -> List[Finding]:
    res: List[Finding] = []
    d = root / "docs" / "decisions"
    if not d.is_dir():
        return res
    cache: Dict[str, Tuple[Optional[object], Optional[str]]] = {}
    for f in adr_files(d):
        lines = read_lines(f)
        st = next((m.group(1) for ln in lines for m in [STATUS_LINE_RE.match(ln)] if m), "")
        if norm_status(st)[0] not in ("확정", "확정(임시)"):
            continue
        r = rel(root, f)
        in_sec = False
        for no, ln in enumerate(lines, 1):
            if ln.startswith("## "):
                in_sec = ln.strip() == "## 고정 값"
                continue
            if not in_sec:
                continue
            m = FIXED_ROW_RE.match(ln)
            if not m:
                continue
            cfile, key, cell = m.group(1).strip(), m.group(2).strip(), m.group(3)
            cp = root / cfile
            if not cp.is_file():
                res.append(Finding("ERROR", "PREREG-CONFIG", r, no, "%s 파일이 없음" % cfile))
                continue
            if cfile not in cache:
                cache[cfile] = load_config(cp)
            data, why = cache[cfile]
            if why:
                res.append(Finding("WARN", "PREREG-CONFIG", r, no, "%s: %s" % (cfile, why)))
                continue
            cur: object = data
            ok = True
            for part in key.split("."):
                if isinstance(cur, dict) and part in cur:
                    cur = cur[part]
                elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
                    cur = cur[int(part)]
                else:
                    ok = False
                    break
            if not ok:
                res.append(Finding("ERROR", "PREREG-CONFIG", r, no, "%s에 키 `%s`가 없음" % (cfile, key)))
                continue
            reg = parse_registered(cell)
            s = same_value(reg, cur)
            if s is None:
                res.append(Finding("WARN", "PREREG-CONFIG", r, no, "%s#%s: 비교할 수 없는 형식(중첩 구조)" % (cfile, key)))
            elif not s:
                res.append(Finding("ERROR", "PREREG-CONFIG", r, no,
                                   "%s#%s = %r, 사전등록 값 %r. 사전등록과 다른 값으로 돌게 됨(정정은 새 ADR)" % (cfile, key, cur, reg)))
    return res


# ---------------------------------------------------------------- 16. 시도 기록부(덧붙이기만)

REGISTRY_HEADER = ["날짜", "커밋", "스크립트_줄", "결과변수", "명세", "표본", "상태", "이유", "추정치"]
REGISTRY_STATUS = {"kept", "dropped", "failed"}


def check_registry(root: Path) -> List[Finding]:
    res: List[Finding] = []
    for p in sorted(root.rglob("trial_registry.csv")):
        r = rel(root, p)
        if r.startswith(("tools/fixtures/", ".git/")):
            continue
        text = p.read_text(encoding="utf-8-sig", errors="replace")
        rows = list(csv.reader(io.StringIO(text)))
        if not rows or [c.strip() for c in rows[0]] != REGISTRY_HEADER:
            res.append(Finding("WARN", "REGISTRY", r, 1, "머리 행이 표준과 다름: " + ",".join(REGISTRY_HEADER)))
        else:
            for no, row in enumerate(rows[1:], 2):
                if not any(c.strip() for c in row):
                    continue
                if len(row) != len(REGISTRY_HEADER):
                    res.append(Finding("WARN", "REGISTRY", r, no, "열 %d개(표준 %d개)" % (len(row), len(REGISTRY_HEADER))))
                elif row[6].strip() not in REGISTRY_STATUS:
                    res.append(Finding("WARN", "REGISTRY", r, no, "상태 `%s`는 kept/dropped/failed가 아님" % row[6].strip()))
        try:
            g = subprocess.run(["git", "-C", str(root), "show", "HEAD:" + r], capture_output=True, timeout=20)
        except Exception:
            continue
        if g.returncode != 0:
            continue  # git 저장소가 아니거나 아직 커밋되지 않음
        old = g.stdout.decode("utf-8-sig", "replace").replace("\r\n", "\n")
        new = text.replace("\r\n", "\n")
        old_lines = [x for x in old.split("\n") if x != ""]
        new_lines = [x for x in new.split("\n") if x != ""]
        if new_lines[:len(old_lines)] != old_lines:
            bad = next((i + 1 for i, (a, b) in enumerate(zip(old_lines, new_lines)) if a != b),
                       min(len(old_lines), len(new_lines)) + 1)
            res.append(Finding("ERROR", "REGISTRY", r, bad,
                               "커밋된 줄이 바뀌었거나 지워짐(덧붙이기만 허용. 정정은 새 줄로)"))
    return res


# ---------------------------------------------------------------- 17. 스킬·에이전트 머리말 (Agent Skills 명세)

SPEC_NAME_RE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
SKILL_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools",
                "when_to_use", "argument-hint", "arguments", "disable-model-invocation", "user-invocable",
                "disallowed-tools", "model", "effort", "context", "agent", "background", "hooks", "paths", "shell"}


def split_frontmatter(text: str) -> Tuple[Optional[str], str]:
    t = text.replace("\r\n", "\n")
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", t, re.S)
    return (m.group(1), m.group(2)) if m else (None, t)


def fm_field(fm: str, key: str) -> Optional[str]:
    """그 줄의 값 + 들여쓴 이어지는 줄. 빈 값이 다음 키를 삼키지 않게 한다."""
    m = re.search(r"^%s:[ \t]*(.*(?:\n[ \t]+\S.*)*)" % re.escape(key), fm, re.M)
    if not m:
        return None
    v = m.group(1).strip()
    if v in ("|", ">", "|-", ">-"):
        v = ""
        rest = fm[m.end():]
        lines = []
        for ln in rest.split("\n")[1:]:
            if ln.startswith((" ", "\t")):
                lines.append(ln.strip())
            else:
                break
        v = " ".join(lines)
    return v.strip().strip('"').strip("'")


def check_spec(root: Path) -> List[Finding]:
    res: List[Finding] = []
    sk = root / ".claude" / "skills"
    if sk.is_dir():
        for f in sorted(sk.glob("*/SKILL.md")):
            r = rel(root, f)
            fm, body = split_frontmatter(f.read_text(encoding="utf-8-sig", errors="replace"))
            if fm is None:
                res.append(Finding("ERROR", "SKILL-SPEC", r, 1, "YAML 머리말이 없음"))
                continue
            name = fm_field(fm, "name") or ""
            desc = fm_field(fm, "description") or ""
            d = f.parent.name
            if not name:
                res.append(Finding("ERROR", "SKILL-SPEC", r, None, "`name`이 없음"))
            elif not SPEC_NAME_RE.fullmatch(name):
                res.append(Finding("ERROR", "SKILL-SPEC", r, None, "`name: %s`가 명세 형식(소문자·숫자·하이픈)이 아님" % name))
            elif name != d:
                res.append(Finding("ERROR", "SKILL-SPEC", r, None, "`name: %s`가 폴더 이름 `%s`와 다름" % (name, d)))
            if not desc:
                res.append(Finding("ERROR", "SKILL-SPEC", r, None, "`description`이 없음"))
            elif len(desc) > 1024:
                res.append(Finding("ERROR", "SKILL-SPEC", r, None, "`description` %d자(1024자 초과)" % len(desc)))
            n = body.count("\n")
            if n > 500:
                res.append(Finding("WARN", "SKILL-SPEC", r, None, "본문 %d줄(500줄 초과): 참고 파일로 나누기 권장" % n))
            keys = set(re.findall(r"^([A-Za-z_-]+):", fm, re.M))
            unknown = sorted(keys - SKILL_FIELDS)
            if unknown:
                res.append(Finding("WARN", "SKILL-SPEC", r, None, "명세·Claude Code가 읽지 않는 필드 %s (metadata: 아래로)" % unknown))
    ag = root / ".claude" / "agents"
    if ag.is_dir():
        for f in sorted(ag.glob("*.md")):
            r = rel(root, f)
            fm, _ = split_frontmatter(f.read_text(encoding="utf-8-sig", errors="replace"))
            if fm is None:
                res.append(Finding("ERROR", "AGENT-SPEC", r, 1, "YAML 머리말이 없음"))
                continue
            name = fm_field(fm, "name") or ""
            if name != f.stem:
                res.append(Finding("ERROR", "AGENT-SPEC", r, None, "`name: %s`가 파일 이름 `%s`와 다름" % (name, f.stem)))
            if not fm_field(fm, "description"):
                res.append(Finding("ERROR", "AGENT-SPEC", r, None, "`description`이 없음"))
            if fm_field(fm, "tools") is None:
                res.append(Finding("WARN", "AGENT-SPEC", r, None, "`tools`가 없음(모든 도구를 받는다. 검토 에이전트면 읽기 전용으로)"))
    return res


# ---------------------------------------------------------------- 18. 루트 허용 목록 (repo-hygiene)

ROOT_ALLOWED = {"CLAUDE.md", "README.md", "MEMORY.md", "LICENSE", "CHANGELOG.md", "AGENTS.md",
                ".gitignore", ".gitattributes", ".env.example", ".env", "Bibliography_base.bib",
                "requirements.txt", "requirements.lock", "pyproject.toml", "uv.lock", "poetry.lock",
                "environment.yml", "Dockerfile", ".dockerignore", "_quarto.yml", ".python-version"}


def check_root_files(root: Path) -> List[Finding]:
    res: List[Finding] = []
    listed = None
    try:
        r = subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=off", "ls-files", "-z",
                            "--cached", "--others", "--exclude-standard"], capture_output=True, timeout=20)
        if r.returncode == 0:
            listed = {f for f in r.stdout.decode("utf-8", "replace").split("\0") if f and "/" not in f}
    except Exception:
        listed = None
    if listed is None:  # git 저장소가 아니면 디스크에서 (무시 규칙은 모름)
        listed = {p.name for p in root.iterdir() if p.is_file()}
    for name in sorted(listed):
        if name not in ROOT_ALLOWED:
            res.append(Finding("WARN", "ROOT-FILES", name, None,
                               "루트 허용 목록 밖의 파일. 폴더 안으로 옮기거나 지운다(.claude/rules/repo-hygiene.md)"))
    return res


def run_all(root: Path, stale_days: int) -> List[Finding]:
    return (check_tilde(root) + check_placeholder(root) + check_adr(root) + check_reports(root)
            + check_stale_status(root, stale_days) + check_stale_changelog(root, stale_days)
            + check_claude_md(root) + check_secrets(root) + check_integrity(root) + check_links(root)
            + check_hygiene(root) + check_specs(root) + check_claims_stale(root) + check_memory(root) + check_explorations(root)
            + check_prereg(root) + check_registry(root) + check_spec(root)
            + check_root_files(root))


def main(argv: Optional[List[str]] = None) -> int:
    default_root = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser(description="문서 일관성 린트")
    ap.add_argument("--root", default=str(default_root), help="저장소 루트(기본: tools/ 의 부모)")
    ap.add_argument("--strict", action="store_true", help="WARN도 실패로 본다")
    ap.add_argument("--stale-days", type=int, default=3, help="낡음 허용 일수(기본 3)")
    ap.add_argument("--only", default="", help="검사할 코드만(쉼표 구분). 예: TILDE,ADR-INDEX")
    ap.add_argument("--json", action="store_true", help="JSON 목록으로 출력")
    args = ap.parse_args(argv)

    root = Path(args.root).resolve()
    if not root.is_dir():
        ap.error("root 폴더가 없음: %s" % root)
    only = [c.strip().upper() for c in args.only.split(",") if c.strip()]
    bad = [c for c in only if c not in ALL_CODES]
    if bad:
        ap.error("알 수 없는 코드: %s (가능: %s)" % (", ".join(bad), ", ".join(ALL_CODES)))

    findings = run_all(root, args.stale_days)
    if only:
        findings = [f for f in findings if f.code in only]
    counts = {s: sum(1 for f in findings if f.sev == s) for s in ("ERROR", "WARN", "INFO")}
    if args.json:
        print(json.dumps([f.as_dict() for f in findings], ensure_ascii=False, indent=2))
    else:
        for f in findings:
            print(f.text())
        print("요약: ERROR %d, WARN %d, INFO %d" % (counts["ERROR"], counts["WARN"], counts["INFO"]))
    return 1 if counts["ERROR"] or (args.strict and counts["WARN"]) else 0


if __name__ == "__main__":
    sys.exit(main())
