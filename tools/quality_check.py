#!/usr/bin/env python3
"""quality_check.py - 파일 하나하나의 만듦새를 점검한다(코드·노트북·원고).

Python 3.9+ 표준 라이브러리만 사용한다. 점수·문턱은 없다. 문제 목록과 심각도만 내고,
치명 항목이 하나라도 있으면 종료 코드 1이다.

    python tools/quality_check.py [FILE ...] [--staged] [--root DIR] [--json]

대상(파일을 주지 않으면 저장소의 추적·미추적 파일 중 아래 확장자, --staged면 스테이징된 것만):
  .py     SYNTAX(치명) 문법 오류 / ABS-PATH(주요) 절대·홈 경로 / NO-SEED(주요) 난수를 쓰는데 시드 흔적 없음
          / NO-SAVE(경미, stages/ 아래만) 결과를 파일로 저장하는 호출이 없음 / HARDCODED(경미) 연구 값처럼 보이는 숫자 인자
  .ipynb  NB-ORDER(주요) 실행 순서가 뒤섞임 / NB-ERROR(주요) 오류 출력이 남아 있음
  .md .qmd .tex  CITE(치명) .bib에 없는 인용 키 / MARK(치명) 주장 장부(docs/claims/)에 없는 표지
  .bib    BIB-DUP(주요) 중복 키 / BIB-FIELD(경미) 필수 필드 빠짐 / BIB-UNUSED(경미) 어느 원고도 인용하지 않음
규칙 근거: .claude/rules/analysis-code.md(R1), notebooks.md(R8), explorations.md(R12), docs/claims/README.md.
explorations/ 아래 파일은 치명을 주요로 낮춘다(SYNTAX 제외).
종료코드: 0 치명 없음, 1 치명 있음, 2 사용법 오류.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Set

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass

CRIT, MAJOR, MINOR = "치명", "주요", "경미"
EXTS = {".py", ".ipynb", ".md", ".qmd", ".tex", ".bib"}
SKIP_PREFIX = ("tools/fixtures/", ".claude/", "docs/claims/", ".changelog/")
ABS_RE = re.compile(r"""^(?:[A-Za-z]:[\\/]|/home/|/Users/|~[\\/])""")
RANDOM_RE = re.compile(r"\b(?:random\.(?:random|randint|choice|choices|shuffle|sample|uniform|gauss)|np\.random\.|numpy\.random\.|"
                       r"default_rng\(|torch\.(?:rand|randn|randint|manual_seed)|train_test_split\(|KMeans\(|LatentDirichletAllocation\(|"
                       r"\.sample\(|shuffle\s*=\s*True|RandomForest\w*\(|TSNE\(|UMAP\(|louvain|leiden|community_louvain)")
SEED_RE = re.compile(r"seed|random_state|SeedSequence|manual_seed|default_rng\(\s*[^)\s]", re.I)
SAVE_RE = re.compile(r"\.to_(?:csv|json|parquet|pickle|excel)\(|json\.dump|\.savefig\(|np\.save|\.write_text\(|"
                     r"open\([^)]*['\"][wa]b?['\"]|pickle\.dump|\.save\(|write_gexf|write_graphml|\.dump\(")
RESEARCH_KW = re.compile(r"^(?:threshold|thresh|cutoff|window|window_size|min_count|min_df|max_df|max_features|alpha|beta|"
                         r"n_topics|num_topics|n_components|n_clusters|bandwidth|lag|lags|top_n|min_freq|resolution)$")
MD_CITE_RE = re.compile(r"(?<![\w@])@([A-Za-z][\w:.#$%&\-+?<>~/]*[\w])")
TEX_CITE_RE = re.compile(r"\\(?:cite|citep|citet|parencite|textcite|autocite|citeauthor|citeyear)\*?(?:\[[^\]]*\])*\{([^}]*)\}")
BIB_KEY_RE = re.compile(r"@\w+\s*\{\s*([^,\s]+)\s*,")
BIB_ENTRY_RE = re.compile(r"@(\w+)\s*\{\s*([^,\s]+)\s*,")
BIB_FIELD_RE = re.compile(r"(?<![\w-])([A-Za-z][\w-]*)\s*=")
# 항목 종류별 필수 필드. "a|b"는 둘 중 하나. 목록에 없는 종류는 title만 본다.
BIB_REQUIRED = {
    "article": ["author", "title", "journal|journaltitle", "year|date"],
    "book": ["author|editor", "title", "publisher", "year|date"],
    "incollection": ["author", "title", "booktitle", "year|date"],
    "inproceedings": ["author", "title", "booktitle", "year|date"],
    "phdthesis": ["author", "title", "school|institution", "year|date"],
    "techreport": ["author", "title", "institution", "year|date"],
}
MD_MARK_RE = re.compile(r"<!--\s*([A-Za-z][\w.-]*)\s*-->")
TEX_MARK_RE = re.compile(r"\\claim\{([A-Za-z][\w.-]*)\}")


class Issue(NamedTuple):
    sev: str
    code: str
    path: str
    line: Optional[int]
    msg: str

    def text(self) -> str:
        return "[%s] %s %s%s %s" % (self.sev, self.code, self.path, ":%d" % self.line if self.line else "", self.msg)


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig", errors="replace")


# ---------------------------------------------------------------- Python

def check_py(rel: str, text: str) -> List[Issue]:
    out: List[Issue] = []
    try:
        tree = ast.parse(text)
    except SyntaxError as e:
        return [Issue(CRIT, "SYNTAX", rel, e.lineno, "문법 오류: %s" % e.msg)]
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and ABS_RE.match(node.value):
            out.append(Issue(MAJOR, "ABS-PATH", rel, getattr(node, "lineno", None),
                             "절대·홈 경로 %r. 프로젝트 루트 기준 상대 경로로(R1)" % node.value[:40]))
        if isinstance(node, ast.keyword) and node.arg and RESEARCH_KW.match(node.arg) \
                and isinstance(node.value, ast.Constant) and isinstance(node.value.value, (int, float)) \
                and not isinstance(node.value.value, bool):
            out.append(Issue(MINOR, "HARDCODED", rel, getattr(node.value, "lineno", None),
                             "%s=%r 연구 값처럼 보임. config/에서 읽는지 확인(R1)" % (node.arg, node.value.value)))
    code_only = "\n".join(ln.split("#", 1)[0] for ln in text.splitlines())
    m = RANDOM_RE.search(code_only)
    if m and not SEED_RE.search(code_only):
        line = code_only[:m.start()].count("\n") + 1
        out.append(Issue(MAJOR, "NO-SEED", rel, line, "난수를 쓰는데(%s) 시드 흔적이 없음(R1)" % m.group(0).strip("(")))
    if rel.startswith("stages/") and "print(" in code_only and not SAVE_RE.search(code_only):
        out.append(Issue(MINOR, "NO-SAVE", rel, None, "출력은 있으나 결과를 파일로 저장하는 호출이 없음(R1, 법칙 18)"))
    return out


# ---------------------------------------------------------------- 노트북

def check_ipynb(rel: str, text: str) -> List[Issue]:
    try:
        nb = json.loads(text)
    except ValueError as e:
        return [Issue(CRIT, "SYNTAX", rel, None, "노트북 JSON 오류: %s" % str(e)[:60])]
    out: List[Issue] = []
    counts = [c.get("execution_count") for c in nb.get("cells", []) if c.get("cell_type") == "code"]
    seen = [c for c in counts if isinstance(c, int)]
    if seen and seen != sorted(seen):
        out.append(Issue(MAJOR, "NB-ORDER", rel, None, "실행 순서가 위에서 아래가 아님(R8). 처음부터 다시 실행"))
    for i, c in enumerate(nb.get("cells", [])):
        for o in c.get("outputs", []) or []:
            if o.get("output_type") == "error":
                out.append(Issue(MAJOR, "NB-ERROR", rel, None, "셀 %d에 오류 출력(%s)" % (i + 1, o.get("ename", "?"))))
    return out


# ---------------------------------------------------------------- 원고

def strip_code(text: str, tex: bool) -> str:
    if tex:
        return "\n".join(re.sub(r"(?<!\\)%.*$", "", ln) for ln in text.splitlines())  # 주석 속 표지·인용은 출력되지 않으므로 세지 않는다
    text = re.sub(r"(?ms)^\s*(```|~~~).*?^\s*\1", lambda m: "\n" * m.group(0).count("\n"), text)
    return re.sub(r"`[^`\n]*`", "", text)


def check_manuscript(rel: str, text: str, bib: Optional[Set[str]], ids: Optional[Set[str]]) -> List[Issue]:
    out: List[Issue] = []
    tex = rel.endswith(".tex")
    body = strip_code(text, tex)
    keys: List[tuple] = []
    if tex:
        for m in TEX_CITE_RE.finditer(body):
            for k in m.group(1).split(","):
                if k.strip():
                    keys.append((k.strip(), body[:m.start()].count("\n") + 1))
    else:
        for m in re.finditer(r"\[[^\]]*@[^\]]*\]", body):  # [@key; @key2] 형태만 인용으로 본다
            for k in MD_CITE_RE.findall(m.group(0)):
                keys.append((k, body[:m.start()].count("\n") + 1))
    if keys:
        if bib is None:
            out.append(Issue(MAJOR, "CITE", rel, keys[0][1], "인용 %d개가 있으나 저장소에 .bib 파일이 없음" % len(keys)))
        else:
            for k, ln in keys:
                if k not in bib:
                    out.append(Issue(CRIT, "CITE", rel, ln, ".bib에 없는 인용 키: %s" % k))
    rx = TEX_MARK_RE if tex else MD_MARK_RE
    for m in rx.finditer(body):  # 코드 블록·인라인 코드 안의 표지(문법 설명)는 세지 않는다
        cid = m.group(1)
        if not tex and not re.match(r"^[A-Z]{1,3}\d+[\w.-]*$", cid):
            continue  # 일반 HTML 주석은 표지가 아니다(표지는 C1, H2a 같은 꼴)
        if ids is None or cid not in ids:
            out.append(Issue(CRIT, "MARK", rel, body[:m.start()].count("\n") + 1,
                             "주장 장부(docs/claims/)에 없는 표지: %s" % cid))
    return out


# ---------------------------------------------------------------- .bib

_CITED: Dict[str, Set[str]] = {}


def cited_keys(root: Path) -> Set[str]:
    """저장소의 원고(.md .qmd .tex)가 인용한 키 전체. 한 번만 계산한다."""
    k = str(root)
    if k not in _CITED:
        keys: Set[str] = set()
        for p in root.rglob("*"):
            if p.suffix.lower() not in (".md", ".qmd", ".tex") or not p.is_file():
                continue
            rel = p.relative_to(root).as_posix()
            if rel.startswith(SKIP_PREFIX) or "/.git/" in "/" + rel:
                continue
            tex = rel.endswith(".tex")
            body = strip_code(read(p), tex)
            if tex:
                for m in TEX_CITE_RE.finditer(body):
                    keys |= {x.strip() for x in m.group(1).split(",") if x.strip()}
            else:
                for m in re.finditer(r"\[[^\]]*@[^\]]*\]", body):
                    keys |= set(MD_CITE_RE.findall(m.group(0)))
        _CITED[k] = keys
    return _CITED[k]


def check_bib(root: Path, rel: str, text: str) -> List[Issue]:
    out: List[Issue] = []
    starts = list(BIB_ENTRY_RE.finditer(text))
    seen: Dict[str, int] = {}
    cited = cited_keys(root)
    for i, m in enumerate(starts):
        typ, key = m.group(1).lower(), m.group(2)
        if typ in ("comment", "string", "preamble"):
            continue
        line = text[:m.start()].count("\n") + 1
        body = text[m.end(): starts[i + 1].start() if i + 1 < len(starts) else len(text)]
        fields = {f.lower() for f in BIB_FIELD_RE.findall(body)}
        if key in seen:
            out.append(Issue(MAJOR, "BIB-DUP", rel, line, "중복 키 %s (처음: %d줄)" % (key, seen[key])))
        else:
            seen[key] = line
        need = BIB_REQUIRED.get(typ, ["title"])
        miss = [n for n in need if not any(a in fields for a in n.split("|"))]
        if miss:
            out.append(Issue(MINOR, "BIB-FIELD", rel, line, "%s(@%s): 필수 필드 없음 %s" % (key, typ, ", ".join(miss))))
        if key not in cited:
            out.append(Issue(MINOR, "BIB-UNUSED", rel, line, "%s: 어느 원고도 인용하지 않음" % key))
    return out


# ---------------------------------------------------------------- 수집

def git_list(root: Path, staged: bool) -> Optional[List[str]]:
    args = (["diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR"] if staged
            else ["ls-files", "-z", "--cached", "--others", "--exclude-standard"])
    try:
        r = subprocess.run(["git", "-C", str(root), "-c", "core.quotepath=off", *args], capture_output=True, timeout=20)
    except Exception:
        return None
    if r.returncode != 0:
        return None
    return [f for f in r.stdout.decode("utf-8", "replace").split("\0") if f]


def load_bib(root: Path) -> Optional[Set[str]]:
    files = [p for p in root.rglob("*.bib") if not p.relative_to(root).as_posix().startswith(SKIP_PREFIX)]
    if not files:
        return None
    keys: Set[str] = set()
    for p in files:
        keys |= set(BIB_KEY_RE.findall(read(p)))
    return keys


def load_claim_ids(root: Path) -> Optional[Set[str]]:
    d = root / "docs" / "claims"
    if not d.is_dir():
        return None
    ids: Set[str] = set()
    for p in d.glob("*.md"):
        if p.name in ("README.md", "TEMPLATE.md", "replication-log.md"):
            continue
        for ln in read(p).splitlines():
            m = re.match(r"^\|\s*`?([A-Za-z][\w.-]*)`?\s*\|", ln)
            if m and m.group(1) != "ID":
                ids.add(m.group(1))
    return ids


def relax_exploration(rel: str, issues: List[Issue]) -> List[Issue]:
    """explorations/ 아래는 치명을 주요로 낮춘다. 문법 오류는 그대로(R12)."""
    if not rel.replace("\\", "/").startswith("explorations/"):
        return issues
    return [i._replace(sev=MAJOR, msg=i.msg + " (탐색 폴더: 경고로 낮춤)")
            if i.sev == CRIT and i.code != "SYNTAX" else i for i in issues]


def check_file(root: Path, rel: str, bib: Optional[Set[str]], ids: Optional[Set[str]]) -> List[Issue]:
    return relax_exploration(rel, _check_file(root, rel, bib, ids))


def _check_file(root: Path, rel: str, bib: Optional[Set[str]], ids: Optional[Set[str]]) -> List[Issue]:
    p = root / rel
    if not p.is_file():
        return []
    text = read(p)
    ext = p.suffix.lower()
    if ext == ".py":
        return check_py(rel, text)
    if ext == ".ipynb":
        return check_ipynb(rel, text)
    if ext in (".md", ".qmd", ".tex"):
        return check_manuscript(rel, text, bib, ids)
    if ext == ".bib":
        return check_bib(root, rel, text)
    return []


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="파일별 만듦새 점검(코드·노트북·원고)")
    ap.add_argument("files", nargs="*", help="점검할 파일(없으면 저장소 전체)")
    ap.add_argument("--staged", action="store_true", help="git에 스테이징된 파일만")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    if not root.is_dir():
        ap.error("root 폴더가 없음: %s" % root)

    if args.files:
        rels = []
        for f in args.files:
            p = Path(f) if Path(f).is_absolute() else (Path.cwd() / f)
            if not p.is_file() and (root / f).is_file():
                p = root / f
            try:
                rels.append(p.resolve().relative_to(root).as_posix())
            except ValueError:
                ap.error("root 밖의 파일: %s" % f)
    else:
        listed = git_list(root, args.staged)
        if listed is None:
            listed = [] if args.staged else [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
        rels = [r for r in listed if Path(r).suffix.lower() in EXTS and not r.startswith(SKIP_PREFIX)
                and "TEMPLATE" not in Path(r).name and not r.startswith("templates/")]  # 양식의 예시 표지·인용은 제외

    bib, ids = load_bib(root), load_claim_ids(root)
    issues: List[Issue] = []
    for r in sorted(set(rels)):
        issues += check_file(root, r, bib, ids)
    counts: Dict[str, int] = {s: sum(1 for i in issues if i.sev == s) for s in (CRIT, MAJOR, MINOR)}
    if args.json:
        print(json.dumps([i._asdict() for i in issues], ensure_ascii=False, indent=2))
    else:
        for i in issues:
            print(i.text())
        print("요약: 파일 %d개, 치명 %d, 주요 %d, 경미 %d" % (len(set(rels)), counts[CRIT], counts[MAJOR], counts[MINOR]))
    return 1 if counts[CRIT] else 0


if __name__ == "__main__":
    sys.exit(main())
