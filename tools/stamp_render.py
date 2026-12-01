#!/usr/bin/env python3
"""렌더 산출물이 어느 원본에서 나왔는지, 그리고 그때 산출물이 바이트 단위로 무엇이었는지 기록한다.

(참고 저장소 scripts/stamp-render.sh 이식, Python 표준 라이브러리)

git은 수정 시각을 보존하지 않으므로 "최신인가"를 시각으로 답할 수 없다. 원본 해시만
적는 도장도 부족하다. 렌더하고 site/ 동기화를 잊거나 HTML을 손으로 고치면 원본 해시는
여전히 맞기 때문이다. 그래서 각 줄은 산출물 경로를 원본 지문과 **그 산출물 자신의 지문**
둘 다에 묶는다.

대응:
    site/slides/<deck>.html  <- 렌더 사본 Quarto/<deck>.html, 원본 Quarto/<deck>.qmd
    site/slides/<deck>.pdf   <- 컴파일 사본 Slides/<deck>.pdf, 원본 Slides/<deck>.tex

불변식: site/ 사본은 방금 렌더한 파일의 복사본이다. 둘이 다르면 도장을 거부한다
(도장이 잡으려는 바로 그 실패). 먼저 `python tools/sync_to_site.py`.

지문: CRLF 쌍만 LF로 바꾼 뒤(외따로 있는 CR은 그대로) SHA-256 앞 16자. 그래서 autocrlf
체크아웃(Windows 기본)과 LF 클론이 같은 도장을 만든다.

도장 파일: site/.render-stamps, 한 줄에 `<경로>:<원본 지문>:<산출물 지문>`.

사용:
    python tools/stamp_render.py              # site/slides/의 html·pdf 전부
    python tools/stamp_render.py Lecture1     # 이 이름의 산출물만(도장 파일의 다른 줄은 유지)

종료 코드: 0 기록함, 1 거부(사본 불일치), 2 파일 없음·실행 불가.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAMP_NAME = ".render-stamps"

# 확장자 -> (렌더 사본 폴더, 원본 폴더, 원본 확장자)
KINDS = {
    ".html": ("Quarto", "Quarto", ".qmd"),
    ".pdf": ("Slides", "Slides", ".tex"),
}


def fp(path: Path) -> str:
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()[:16]


def rel(p: Path, root: Path) -> str:
    return p.relative_to(root).as_posix()


def main() -> int:
    ap = argparse.ArgumentParser(
        description="site/ 렌더 산출물을 원본 지문과 자기 지문에 묶어 site/.render-stamps에 기록")
    ap.add_argument("decks", nargs="*", help="산출물 이름(확장자 없이). 없으면 site/slides/ 전부")
    ap.add_argument("--root", type=Path, default=ROOT, help="저장소 루트(기본: tools/의 부모)")
    args = ap.parse_args()
    root = args.root.resolve()
    site = root / "site"
    slides = site / "slides"

    if not slides.is_dir():
        print(f"stamp_render: {rel(slides, root)}/ 가 없다. 먼저 python tools/sync_to_site.py", file=sys.stderr)
        return 2

    outputs = sorted(p for p in slides.iterdir() if p.suffix in KINDS and p.is_file())
    if args.decks:
        outputs = [p for p in outputs if p.stem in set(args.decks)]
        missing = set(args.decks) - {p.stem for p in outputs}
        if missing:
            print(f"stamp_render: site/slides/에 없음: {', '.join(sorted(missing))}", file=sys.stderr)
            return 2
    if not outputs:
        print("stamp_render: 도장 찍을 html·pdf가 site/slides/에 없다.", file=sys.stderr)
        return 2

    lines: dict[str, str] = {}
    refused = False
    for site_copy in outputs:
        rendered_dir, src_dir, src_ext = KINDS[site_copy.suffix]
        rendered = root / rendered_dir / site_copy.name
        src = root / src_dir / (site_copy.stem + src_ext)
        bad = [f for f in (src, rendered) if not f.is_file()]
        if bad:
            for f in bad:
                print(f"stamp_render: 없음 {rel(f, root)}", file=sys.stderr)
            return 2
        if rendered.read_bytes() != site_copy.read_bytes():
            print(f"stamp_render: 거부 - {rel(rendered, root)}와 {rel(site_copy, root)}가 다르다.", file=sys.stderr)
            print("  먼저 동기화:  python tools/sync_to_site.py", file=sys.stderr)
            refused = True
            continue
        sh, rh, dh = fp(src), fp(rendered), fp(site_copy)
        lines[rel(rendered, root)] = f"{rel(rendered, root)}:{sh}:{rh}"
        lines[rel(site_copy, root)] = f"{rel(site_copy, root)}:{sh}:{dh}"
        print(f"stamp_render: {site_copy.name} 원본={sh} 산출물={dh} (렌더 사본·site 사본 같음, 둘 다 기록)")

    if refused:
        return 1

    stamp = site / STAMP_NAME
    kept: dict[str, str] = {}
    if args.decks and stamp.is_file():
        for ln in stamp.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                kept[ln.split(":", 1)[0]] = ln
    kept.update(lines)
    stamp.write_text("\n".join(kept[k] for k in sorted(kept)) + "\n", encoding="utf-8", newline="\n")
    print(f"stamp_render: {rel(stamp, root)}에 {len(lines)}줄 기록")
    return 0


if __name__ == "__main__":
    for _st in (sys.stdout, sys.stderr):
        try:
            _st.reconfigure(errors="replace")
        except Exception:
            pass
    sys.exit(main())
