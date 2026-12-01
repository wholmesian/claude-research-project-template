#!/usr/bin/env python3
"""Quarto 슬라이드를 렌더하고 발표 산출물을 site/로 모은다.

(참고 저장소 scripts/sync_to_docs.sh 이식, Python 표준 라이브러리, Windows에서 동작)

T의 docs/는 내부 문서라 절대 배포하지 않는다. 배포 폴더는 site/다.

하는 일:
  1. Quarto/*.qmd 렌더(`_backup`이 이름에 든 파일은 건너뜀). `quarto`가 PATH에 없으면
     렌더하지 않았다고 알리고, 이미 있는 HTML로 계속한다.
  2. Quarto/*.html과 짝 `<이름>_files/`를 site/slides/로 복사(_files는 지우고 다시 복사)
  3. Slides/*.pdf(Beamer)를 site/slides/로 복사
  4. Figures/를 site/Figures/로 미러(대상에만 있는 파일은 지움, rsync --delete와 같음)
  5. --with-code를 줄 때만: stages/ 아래 *.py를 site/files/code/<단계>/로 복사
     (원본은 R 스크립트를 늘 복사했다. 여기서는 사용자가 고를 때만 공개한다)

사용:
    python tools/sync_to_site.py                # 전부
    python tools/sync_to_site.py Lecture2       # Lecture2.qmd(없으면 Lecture2_*.qmd 첫 번째)만 렌더
    python tools/sync_to_site.py --with-code    # 분석 코드도 공개

종료 코드: 0 완료, 1 지정한 강의의 .qmd 없음 또는 그 렌더 실패.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def render(quarto: str | None, qmd: Path) -> bool:
    if quarto is None:
        return False
    print(f"  렌더: {qmd.name}")
    r = subprocess.run([quarto, "render", qmd.name], cwd=qmd.parent)
    return r.returncode == 0


def mirror(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def main() -> int:
    ap = argparse.ArgumentParser(description="Quarto 렌더 후 HTML·_files·Beamer PDF·Figures를 site/로 동기화")
    ap.add_argument("lecture", nargs="?", help="이 강의만 렌더(정확한 이름 우선, 다음 <이름>_*.qmd)")
    ap.add_argument("--with-code", action="store_true",
                    help="stages/ 아래 Python 스크립트도 site/files/code/로 공개(기본: 공개 안 함)")
    ap.add_argument("--root", type=Path, default=ROOT, help="저장소 루트(기본: tools/의 부모)")
    args = ap.parse_args()

    root = args.root.resolve()
    quarto_dir = root / "Quarto"
    site = root / "site"
    slides_out = site / "slides"
    print("=== Quarto 슬라이드를 site/로 동기화 ===")
    print(f"저장소 루트: {root}")

    quarto = shutil.which("quarto")
    if quarto is None:
        print("알림: quarto가 PATH에 없다. 렌더하지 않고, Quarto/에 이미 있는 HTML만 복사한다.")

    # 1. 렌더
    if quarto_dir.is_dir():
        if args.lecture:
            matched = None
            exact = quarto_dir / f"{args.lecture}.qmd"
            if exact.is_file():
                matched = exact
            else:
                cands = sorted(quarto_dir.glob(f"{args.lecture}_*.qmd"))
                matched = cands[0] if cands else None
            if matched is None:
                print(f"오류: '{args.lecture}'에 맞는 QMD 파일이 없다.", file=sys.stderr)
                return 1
            if quarto is not None and not render(quarto, matched):
                print(f"오류: {matched.name} 렌더 실패", file=sys.stderr)
                return 1
        elif quarto is not None:
            print("Quarto 파일 전부 렌더…")
            for qmd in sorted(quarto_dir.glob("*.qmd")):
                if "_backup" in qmd.name:
                    continue
                if not render(quarto, qmd):
                    print(f"  경고: {qmd.name} 렌더 실패")

    # 2. HTML과 _files
    print("HTML과 자산을 site/slides/로 복사…")
    slides_out.mkdir(parents=True, exist_ok=True)
    if quarto_dir.is_dir():
        for html in sorted(quarto_dir.glob("*.html")):
            print(f"  복사: {html.name}")
            shutil.copy2(html, slides_out / html.name)
            files_dir = quarto_dir / f"{html.stem}_files"
            if files_dir.is_dir():
                print(f"  복사: {files_dir.name}/")
                mirror(files_dir, slides_out / files_dir.name)

    # 3. Beamer PDF
    print("Beamer PDF 복사…")
    for pdf in sorted((root / "Slides").glob("*.pdf")):
        print(f"  복사: {pdf.name}")
        shutil.copy2(pdf, slides_out / pdf.name)

    # 4. 코드(선택)
    if args.with_code:
        print("Python 스크립트 복사(--with-code)…")
        code_out = site / "files" / "code"
        code_out.mkdir(parents=True, exist_ok=True)
        stages = root / "stages"
        for py in sorted(stages.rglob("*.py")) if stages.is_dir() else []:
            if "__pycache__" in py.parts:
                continue
            dst = code_out / py.relative_to(stages)
            dst.parent.mkdir(parents=True, exist_ok=True)
            print(f"  복사: {py.relative_to(root).as_posix()}")
            shutil.copy2(py, dst)

    # 5. Figures 미러
    figs = root / "Figures"
    if figs.is_dir():
        print("Figures/ 미러…")
        mirror(figs, site / "Figures")

    print("")
    print("=== 동기화 완료 ===")
    print(f"대상: {slides_out}")
    print("다음: python tools/stamp_render.py (렌더 도장)")
    return 0


if __name__ == "__main__":
    for _st in (sys.stdout, sys.stderr):
        try:
            _st.reconfigure(errors="replace")
        except Exception:
            pass
    sys.exit(main())
